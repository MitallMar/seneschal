"""Production GLB pass through isolated Godot 4.8, real imported vertices and 120 Hz local poses."""
from pathlib import Path
import hashlib,sys,os,json,shutil,time,struct
for var in ("OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"):
    os.environ[var]="1"
import numpy as np
from scipy.spatial.transform import Rotation
from scipy.spatial import cKDTree
HERE=Path(__file__).parent.resolve()
SHOP=HERE.parent/"workshop"
sys.path.insert(0,str(SHOP))
from engine import engine

C=np.array([[1.,0,0],[0,0,1.],[0,-1.,0]])
def read(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"))
def write(f,obj):
    Path(f).write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False,default=lambda v:v.tolist()),encoding="utf-8")
def digest(f):
    return hashlib.sha256(Path(f).read_bytes()).hexdigest()
def exe(work):
    return work/"godot/Godot_v4.8-stable_win64_console.exe"
def glb(f):
    b=f.read_bytes()
    sig,ver,n,size,kind=struct.unpack_from("<4sIII4s",b)
    assert (sig,ver,n,kind)==(b"glTF",2,len(b),b"JSON")
    return json.loads(b[20:20+size]),b[28+size:]
def norm(x):
    return np.linalg.norm(x,axis=-1)
def tr(a):
    return np.swapaxes(a,-2,-1)
def mv(a,b):
    return (a@b[...,None])[...,0]
def angles(r,s):
    return np.rad2deg(norm(Rotation.from_matrix((r@tr(s)).reshape(-1,3,3)).as_rotvec())).reshape(r.shape[:-2])
def godot(work,folder,key,model):
    src=folder/(key+".glb")
    meta=read(folder/"motion.json")
    out=folder/"engine"
    dest=out/"stage"
    if not dest.exists():
        dest.mkdir(parents=True)
        (out/"tmp").mkdir()
        shutil.copyfile(SHOP/"project.godot",dest/"project.godot")
        shutil.copyfile(src,dest/src.name)
        engine(exe(work),out,"first",["--headless","--import"])
        preset=dest/(src.name+".import")
        txt=preset.read_text()
        assert txt.count("_subresources={}")==1 and 'animation/fps=30' in txt
        txt=txt.replace("_subresources={}",'_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
        txt=txt.replace("meshes/generate_lods=true","meshes/generate_lods=false")
        txt=txt.replace("animation/remove_immutable_tracks=true","animation/remove_immutable_tracks=false")
        preset.write_text(txt,encoding="utf-8")
        old=int(time.time())-70
        for path in (preset,dest/src.name):
            os.utime(path,(old,old))
        engine(exe(work),out,"exact",["--headless","--import"])
    assert digest(src)==digest(dest/src.name)
    # Reuse the read-back implementation with the new motion path. No hardcoded reference poses.
    code=(SHOP/"mocap04/probe.gd").read_text(encoding="utf-8")
    a=code.index("            var u=k/float(count*4)")
    b=code.index("            pl.seek",a)
    code=code[:a]+"""            var u=k/float(count*4)
            var x=route.path[k]
            actor.transform=Transform3D(Basis(Vector3.UP,float(x[3])),Vector3(x[0],x[1],x[2]))
"""+code[b:]
    code=code.replace("MOCAP04 OK","SHELL OK")
    (dest/"motion_probe.gd").write_text(code,encoding="utf-8")
    write(dest/"plan.json",dict(names=meta["names"],parent=model["par"],models={key:dict(scale=1.,clips=meta["clips"])}))
    engine(exe(work),out,"read",["--headless","--script","res://motion_probe.gd","--",out.as_posix()],"SHELL OK 1")
    return read(out/"measured.json")[key],np.fromfile(out/(key+".bin"),dtype="<f4").astype(float)

def contact_runs(pos,mask):
    drift=[]
    for j in range(8):
        for lo,hi in np.flatnonzero(np.diff(np.r_[False,mask[:,j],False])).reshape(-1,2):
            values=pos[lo:hi,j]
            h=abs(values[:,2])*1000
            e=norm(values[:,:2]-values[0,:2])*1000
            drift.append(dict(leg=int(j),first=int(lo),last=int(hi-1),slip=e.max(),at=int(lo+e.argmax()),lift=h.max()))
    return drift

def apply_path(pts,path):
    # Input native Godot route x,y,z,yaw. Points stored in Blender world axes.
    return pts@tr(Rotation.from_euler("z",path[:,3,None]).as_matrix())+(path[:,:3]@C)[:,None]

def check(work,folder,key):
    info=read(folder/"motion.json")
    data=dict(np.load(folder/"shape.npz"))
    shape=read(folder/"shape.json")
    assert not shape["self_folds"]
    record,buf=godot(work,folder,key,data)
    N=len(info["names"])
    assert N==34 and record["triangles"]==shape["triangles"]
    inv=buf[:N*12].reshape(N,4,3)
    start=N*12+4*record["vertices"]
    points=buf[N*12:start].reshape(-1,4)
    owner=points[:,3].astype(int)
    local=mv(tr(inv[owner,:3]),points[:,:3])+inv[owner,3]
    assert set(owner.tolist())==set(range(1,N))
    rest=data["base"]
    assert norm(mv(rest[owner,:3,:3],local)+rest[owner,:3,3]-points[:,:3]@C).max()<.00001
    cloud=np.column_stack([data["verts"],data["owner"]])
    received=np.column_stack([points[:,:3]@C,owner])
    dist=max(cKDTree(cloud).query(received)[0].max(),cKDTree(received).query(cloud)[0].max())
    assert dist<.00001
    folder2=folder/"trace"
    folder2.mkdir(exist_ok=True)
    names=info["names"]
    feet=[names.index(n) for n in info["feet"]]
    anchors=np.array([v["local"] for v in info["feet"].values()])
    curves={}
    summary={}
    phases={}
    for label,anim in record["clips"].items():
        spec=info["clips"][label]
        n=anim["n"]
        assert n==len(spec["path"]) and n==4*spec["keys"]-3 and abs(anim["duration"]-(n-1)/120)<1.e-5
        lengths=set()
        for name,times in anim["tracks"].items():
            lengths.add(len(times))
            assert len(times) in (1,2,spec["keys"]),(name,len(times))
            if len(times)>1:
                assert np.max(abs(np.asarray(times)-np.linspace(0,spec["duration"],len(times))))<1e-5
        assert spec["keys"] in lengths
        raw=buf[start:start+n*(N+1)*12].reshape(n,N+1,4,3)
        start+=raw.size
        G=C.T@tr(raw[:,1:,:3])
        P=raw[:,1:,3]@C
        assert np.max(abs(G@tr(G)-np.eye(3)))<1.e-5
        rot=Rotation.from_matrix(G.reshape(-1,3,3)).as_matrix().reshape(G.shape)
        path=np.array(spec["path"])
        assert norm(raw[:,0,3]-path[:,:3]).max()<1.e-6
        assert abs(tr(raw[:,0,:3])-Rotation.from_euler("y",path[:,3,None]).as_matrix()).max()<1.e-6
        D=rot@tr(rest[:,:3,:3])
        mat=np.broadcast_to(np.eye(4),(n,N,4,4)).copy()
        mat[:,:,:3,:3]=D
        mat[:,:,:3,3]=P-mv(D,rest[:,:3,3])
        goal=np.load(folder/(label+".npz"))["mat"]
        keymm=norm(P[::4]-mv(goal[:,:,:3,:],np.c_[rest[:,:3,3],np.ones(N)])).max()*1000
        keydeg=angles(D[::4],goal[:,:,:3,:3]).max()
        lengths=norm(P[:,1:]-P[:,data["par"][1:]])
        bone_error=np.ptp(lengths[:,1:],axis=0).max()*1000
        assert keymm<.05 and keydeg<.01 and bone_error<.05,(label,keymm,keydeg,bone_error)
        foot=P[:,feet]+mv(G[:,feet],anchors)
        mask=np.asarray(spec["stance"])
        world=apply_path(foot,path)
        assert np.max(abs(world-((foot@C.T)@raw[:,0,None,:3][:,0]+raw[:,0,None,3])@C))<1.e-5
        low=np.full((n,N),1.e3)
        high=np.full((n,N),-1.e3)
        extent=np.array([np.inf,-np.inf])
        for j in range(1,N):
            xyz=P[:,j,None]+local[owner==j]@tr(G[:,j])
            low[:,j]=xyz[:,:,2].min(1)
            high[:,j]=xyz[:,:,2].max(1)
            extent=[min(extent[0],xyz[0,:,0].min()),max(extent[1],xyz[0,:,0].max())]
        roll=angles(D[1:],D[:-1])
        idx,j=np.unravel_index(roll.argmax(),roll.shape)
        runs=contact_runs(world,mask)
        phases[label]=runs
        summary[label]=dict(n=n,key_mm=keymm,key_deg=keydeg,bone_mm=bone_error,
                stance=int(mask.sum(1).min()),slip_mm=max(r["slip"] for r in runs),
                height_mm=max(r["lift"] for r in runs),floor_mm=low.min()*1000,
                max_angle=roll.max(),turn=[idx/4,names[j]],width=extent[1]-extent[0],
                height=high[0,1],top=high.max(),tracks=len(anim["tracks"]))
        curves[label]=(P,rot,world,mask,path)
        np.savez_compressed(folder2/(label+".npz"),mat=mat,P=P,G=rot,path=path,foot=world,mask=mask,low=low,high=high)
        v=summary[label]
        print(label,"path",np.round(path[-1],3).tolist(),"n",n,"contact/height/floor",np.round([v["slip_mm"],v["height_mm"],v["floor_mm"]],3),"top",round(v["top"],4),"peak",round(v["max_angle"],2),v["turn"])
    assert start==len(buf) and set(summary)==set(info["clips"])
    seams=[]
    for x,y in info["seams"]:
        a,b=curves[x],curves[y]
        p=norm(a[0][-1]-b[0][0]).max()*1000
        g=angles(a[1][-1],b[1][0]).max()
        # Compose the second local route in the terminal frame of the first.
        foot=apply_path(b[2],np.tile(a[4][-1],(len(b[2]),1)))
        drift=contact_runs(np.concatenate([a[2],foot]),np.concatenate([a[3],b[3]]))
        seams.append(dict(src=x,dst=y,mm=p,deg=g,slip_mm=max(r["slip"] for r in drift)))
    assert max(r["mm"] for r in seams)<1 and max(r["deg"] for r in seams)<.5
    write(folder/"measure.json",dict(sha=digest(folder/(key+".glb")),bind_mm=dist*1000,
          clips=summary,seams=seams,samples=sum(q["n"] for q in summary.values())))
    write(folder/"phases.json",phases)
    print("GODOT_PASS",key,len(seams),max(r["slip_mm"] for r in seams))

if __name__=="__main__":
    work=Path(sys.argv[1])
    check(work,work/sys.argv[2]/sys.argv[3],sys.argv[2])

"""Create a disposable independent Godot project. Keep actual samples and process evidence."""
import sys
import os
import shutil
import time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gltf import *
sys.path.insert(0,str(HERE.parent))
from engine import engine

def route(label,n):
    kind=label.split("_")[-1]
    dx={"Sidestep":-.32,"Brake":-.32*.4*2/3}.get(kind,0.)
    return dict(keys=n,curve="cubic" if kind=="Brake" else "linear",dx=dx)

def movement(spec,u):
    f=1.5*u-.5*u**3 if spec["curve"]=="cubic" else u
    return np.outer(f,[spec["dx"],0.,0.])

def plan(base,sources):
    models={}
    for id,(key,f) in sources.items():
        g,_=decode(f)
        clips={}
        for anim in g["animations"]:
            length={round(g["accessors"][s["input"]]["max"][0]*30) for s in anim["samplers"]}
            assert len(length)==1
            clips[anim["name"]]=route(anim["name"],length.pop()+1)
        models[id]=dict(key=key,scale=SCALE[key],sha=digest(f),clips=clips)
    return dict(names=NAMES,parent=Rig(base,"F01").parent,models=models)

def exe(base):
    return base/"godot/Godot_v4.8-stable_win64_console.exe"

def stage(base,out,sources):
    work=out/"stage"
    work.mkdir(parents=True,exist_ok=False)
    (out/"tmp").mkdir()
    cfg=plan(base,sources)
    write(work/"plan.json",cfg)
    shutil.copyfile(HERE.parent/"project.godot",work/"project.godot")
    for id,(_,f) in sources.items():
        shutil.copyfile(f,work/(id+".glb"))
        assert digest(work/(id+".glb"))==cfg["models"][id]["sha"]
    version=engine(exe(base),out,"import",["--headless","--import"])
    for id in sources:
        profile=work/(id+".glb.import")
        text=profile.read_text(encoding="utf-8")
        assert text.count("_subresources={}")==1 and 'animation/fps=30' in text
        text=text.replace("_subresources={}",'_subresources={\n"nodes": {\n"PATH:AnimationPlayer": {\n"optimizer/enabled": false\n}\n}\n}')
        profile.write_text(text,encoding="utf-8")
        old=int(time.time())-60
        os.utime(profile,(old,old))
        os.utime(work/(id+".glb"),(old,old))
    engine(exe(base),out,"preserve",["--headless","--import"])
    print("GODOT",version,flush=True)

def measure(base,out):
    shutil.copyfile(HERE/"probe.gd",out/"stage/probe.gd")
    spec=read(out/"stage/plan.json")
    for k,item in spec["models"].items():
        assert digest(out/"stage"/(k+".glb"))==item["sha"]
        profile=(out/"stage"/(k+".glb.import")).read_text(encoding="utf-8")
        assert '"optimizer/enabled": false' in profile and 'animation/fps=30' in profile
    engine(exe(base),out,"measure",["--headless","--script","res://probe.gd","--",out.as_posix()],
           "MOCAP04 OK "+str(len(spec["models"])))
    print("MEASURED",out.name,len(spec["models"]),flush=True)

def decode_engine(base,out,id):
    item=read(out/"stage/plan.json")["models"][id]
    info=read(out/"measured.json")[id]
    key=item["key"]
    r=Rig(base,key)
    assert info["triangles"]==len(r.tri)
    data=np.fromfile(out/(id+".bin"),dtype="<f4").astype(float)
    inv=data[:N*12].reshape(N,4,3)
    assert np.max(abs(tr(inv[:,:3])@inv[:,:3]-np.eye(3)))<1.e-5
    i=N*12
    j=i+info["vertices"]*4
    geo=data[i:j].reshape(-1,4)
    owner=geo[:,3].astype(int)
    local=mv(tr(inv[owner,:3]),geo[:,:3])+inv[owner,3]
    assert set(owner.tolist())==set(range(1,N))
    # Inverse binds and vertex buffers are imported independently of the rig profile.
    recon=mv(r.G[owner],local)+r.P[owner]
    assert norm(recon-geo[:,:3]@C).max()<.00001
    skin=dict(owner=owner,local=local,rest=geo[:,:3]@C)
    result={}
    for label,rec in info["clips"].items():
        spec=item["clips"][label]
        n=rec["n"]
        assert n==4*spec["keys"]-3 and abs((n-1)/120-rec["duration"])<1.e-5
        raw=data[j:j+n*(N+1)*12].reshape(n,N+1,4,3)
        j+=raw.size
        s=item["scale"]
        path=movement(spec,np.linspace(0,1,n))
        assert np.max(abs(raw[:,0,:3]-np.eye(3)*s))<2.e-6
        assert norm(raw[:,0,3]@C-path*s).max()<1.e-6
        G=C.T@tr(raw[:,1:,:3])
        P=raw[:,1:,3]@C
        assert np.max(abs(G@tr(G)-np.eye(3)))<1.e-5
        D=Rotation.from_matrix(G.reshape(-1,3,3)).as_matrix().reshape(G.shape)@tr(r.G)
        assert np.isfinite(P).all()
        counts=[len(times) for times in rec["tracks"].values()]
        assert len(counts)>0
        for times in rec["tracks"].values():
            assert np.all(np.diff(times)>0)
            if len(times)==spec["keys"]:
                assert max(abs(np.asarray(times)-np.arange(len(times))/30))<1e-5
        result[label]=dict(P=P,D=D,rawG=G,path=path,route=spec,tracks=[len(counts),min(counts),max(counts)])
    assert j==len(data) and set(result)==set(item["clips"])
    return r,skin,result

def test(base):
    out=base/"probe/godot"
    if not (out/"stage").exists():
        stage(base,out,{"F01":("F01",base/"probe/probe.glb")})
    measure(base,out)
    r,skin,curves=decode_engine(base,out,"F01")
    a=load(base/"corpus/smoke/poses.npz")
    probe=curves["Probe"]
    p=norm(probe["P"][::4]-a["P"][:3]).max()*1000
    rot=angle(probe["D"][::4],a["D"][:3]).max()
    print("TEST",p,rot,probe["tracks"],len(skin["owner"]))
    assert p<.05 and rot<.01

if __name__=="__main__":
    test(Path(sys.argv[1]))

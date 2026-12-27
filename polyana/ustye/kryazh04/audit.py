"""Read back all engine poses. Accommodate tangent seam splits without losing one face."""
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from body import *
from forge import score,engine,readback
from numba import njit,prange,set_num_threads
from scipy.spatial import cKDTree
set_num_threads(7)


def probe(d):
    # Reuse the archived reader. Its old one-to-one condition rejected tangent splits.
    # Require exact surjection plus equality of mapped triangle multisets and all per-corner weights.
    text=Path(readback.__file__).read_text("utf8")
    old="len(p)==len(geo) and len(faces)"
    require(text.count(old)==1,"reader changed")
    source=text.replace(old,"len(p)<=len(geo) and len(faces)")
    # Three lost UNORM16 units are possible with four nonzero weights. Check each
    # lane against its source as well, instead of using a blanket sum tolerance.
    source=source.replace("np.max(abs(weights.sum(1)-1))<3.2e-5",
        "np.all(abs(weights.sum(1)-1)<=np.maximum(0,(weights>0).sum(1)-1)/65535.+2.0e-7)")
    source=source.replace('werr<3.2e-5','werr<1./65535.+2.e-7')
    scope=dict(vars(readback))
    exec(compile(source,"<split-aware readback>","exec"),scope)
    return scope["inspect"](d,d/"body.glb",d/"godot")


@njit(parallel=True)
def metrics(vertices,faces,w,ids,feet,plate,mats):
    bounds=np.zeros((len(mats),9))
    mids=np.zeros((len(mats),3))
    norms=np.empty((len(faces),2))
    edge=np.empty((len(faces),3))
    for j in range(len(faces)):
        for k in range(3):
            a,b=faces[j,k],faces[j,(k+1)%3]
            edge[j,k]=1/np.sum((vertices[a]-vertices[b])**2)
        a,b,c=faces[j]
        u=vertices[b]-vertices[a];v=vertices[c]-vertices[a]
        norms[j,0]=1/(np.sum(u*u)*np.sum(v*v)-np.sum(u*v)**2)
    for i in prange(len(mats)):
        pos=np.zeros((len(vertices),3))
        bounds[i,:6]=100.
        for j in range(len(pos)):
            for k in range(4):
                if w[j,k]>0:
                    m=mats[i,ids[j,k]]
                    for y in range(3):
                        pos[j,y]+=w[j,k]*(vertices[j,0]*m[y,0]+vertices[j,1]*m[y,1]+vertices[j,2]*m[y,2]+m[y,3])
            h=pos[j,2]
            if h<bounds[i,0]:
                bounds[i,0]=h
                mids[i,0]=j
            if feet[j]>0:
                bounds[i,feet[j]]=min(bounds[i,feet[j]],h)
            if plate[j]:
                bounds[i,5]=min(bounds[i,5],h)
        amin=100.
        stretch=0.
        for j in range(len(faces)):
            a,b,c=faces[j]
            X=pos[b,0]-pos[a,0]
            Y=pos[b,1]-pos[a,1]
            Z=pos[b,2]-pos[a,2]
            x=pos[c,0]-pos[a,0]
            y=pos[c,1]-pos[a,1]
            z=pos[c,2]-pos[a,2]
            area=((Y*z-Z*y)**2+(Z*x-X*z)**2+(X*y-Y*x)**2)*norms[j,0]
            if area<amin:
                amin=area;mids[i,1]=j
            ab=(X*X+Y*Y+Z*Z)*edge[j,0]
            ac=(x*x+y*y+z*z)*edge[j,2]
            bc=((X-x)**2+(Y-y)**2+(Z-z)**2)*edge[j,1]
            s=max(1-np.sqrt(min(ab,ac,bc)),np.sqrt(max(ab,ac,bc))-1)
            if s>stretch:
                stretch=s;mids[i,2]=j
        bounds[i,6]=stretch
        bounds[i,7]=1-np.sqrt(amin)
    return bounds,mids


def audit(d):
    folder=d/"checks"
    folder.mkdir(exist_ok=True)
    meta,r,p,w,tri,orig,poses=probe(d)
    gate=score.Gate()
    main=dict(np.load(d/"surface.npz"))
    tags=main["tags"][orig]
    names=list(meta["bones"])
    foot=np.zeros(len(p),dtype=np.int32)
    grouped={}
    pads=[k for k in names if k.startswith("foot.")]
    for i,k in enumerate(pads):
        sel=(w[:,names.index(k)]>.9999)&(p[:,2]<.21)
        foot[sel]=i+1
        grouped["pad."+k.split(".")[1]]=np.flatnonzero(sel & (tags==0))
        require(len(grouped["pad."+k.split(".")[1]])>12,"sole vertices")
    ribs=p[tags==1]
    require(np.ptp(ribs[:,0])>2. and np.ptp(ribs[:,2])>1.1,"plate dimensions")
    left=p[(tags==0)&(p[:,0]>.24)&(p[:,1]<0),2].max()
    right=p[(tags==0)&(p[:,0]<-.24)&(p[:,1]<0),2].max()
    centre=p[(tags==0)&(abs(p[:,0])<.08)&(p[:,1]<0),2].max()
    require(min(left,right)-centre>.18,"missing paired crests")
    r["tool"]=dict(plate_m=np.ptp(ribs,axis=0).tolist(),cleft_m=float(min(left,right)-centre))
    for i,label in [(1,"length"),(2,"height")]:
        gate.record("shape_pct",100*abs(np.ptp(p[:,i])/meta["spec"]["size"][label]-1),3.,"Idle",0,label)
    r["bounds"]=np.ptp(p,axis=0).tolist()
    ids=np.argsort(-w,1)[:,:4]
    compact=np.take_along_axis(w,ids,axis=1)
    contacts={}
    count=0
    j=names.index("wedge")
    point=meta["points"]["edge"]
    require(np.linalg.norm(ribs-point,axis=1).min()<.0001,"missing working edge")
    for clip,(t,mats,route) in poses.items():
        score.trajectory(gate,meta,clip,t,mats,route)
        data,idx=metrics(p,tri,compact,ids,foot,tags==1,mats)
        for label,seq,bound in [("strain",data[:,6],.32),("area_loss",data[:,7],.45),
                                ("mesh_sink_mm",np.maximum(0,-1000*data[:,0]),4.)]:
            gate.series(label,seq,bound,clip)
        low={k:data[:,i+1] for i,k in enumerate(pads)}
        spans,rows,n=score.support(gate,meta,clip,t,mats,route,p,grouped,low)
        contacts[clip]=rows
        count+=sum(len(x) for k,x in spans.items() if k.startswith("contact."))
        tip=apply(route@mats[:,j],point)
        if clip=="Push":
            require(tip[0,1]-tip[-1,1]>.93 and np.min(np.diff(-route[:,1,3]))>-1.e-5,"push progress")
        if clip=="Drive" or clip=="Push":
            gate.series("working_lip_m",data[:,5],.26,clip)
        write(folder/(clip+".json"),spans)
        np.savez_compressed(folder/(clip+".npz"),stats=data,ids=idx,mat=mats,root=route,edge=tip)
    score.transitions(gate,meta,poses,contacts)
    r.update(clips=len(poses),joins=len(meta["joins"]),phases=count,checks=len(gate.rows),worst=gate.peaks,errors=gate.errors)
    write(folder/"report.json",r)
    write(folder/"checks.json",gate.rows)
    np.savez(folder/"observed.npz",p=p,f=tri,w=w,tags=tags,orig=orig)
    print("SCORE",r["samples"],r["phases"],r["joins"],[(k,round(v["value"],4),v["clip"]) for k,v in gate.peaks.items() if k in
            ["strain","area_loss","pad_mm","mesh_sink_mm","join_mm"] or v["value"]>v["limit"]])
    require(not gate.errors,"failed "+str(len(gate.errors))+" checks")


if __name__=="__main__":
    audit(Path(sys.argv[1]))

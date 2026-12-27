"""Compile the master cage, fit the rig to it, unfold and inspect on the game surface."""
import os
for k in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS"):os.environ[k]="1"
from pathlib import Path
import sys,time
sys.path.insert(0,str(Path(__file__).resolve().parent))
from body import *
import trimesh
import xatlas
from armor import shells
from chisel import toes,sculpt
from cage import build
from bind import solve
from polish import apply_limits


def bake_hide(a,out):
    p,f,w,q,z=build(list(a.bones))
    p=sculpt(p,f)
    motions={name:a.sample(name,1)[0] for name in a.spec['clips']}
    s=solve(p,f,w,list(motions.values()),strength=.13,outer=4)
    w=apply_limits(p,f,s,motions,43)
    np.savez(out/'flex_final.npz',p=p,f=f,w=w,q=q,z=z)


def assemble(a,src):
    g=dict(np.load(src))
    vs,ws,faces=[g["p"]],[g["w"]],[g["f"]]
    extra=[np.zeros_like(g["p"])]
    tag=[np.zeros(len(g["p"]),int)]
    parts=[dict(name="hide",start=0,count=len(g["p"]))]
    count=len(g["p"])
    for k,(label,owner,p,f,attr) in enumerate(shells()+toes(a.spec),start=1):
        parent=list(a.bones).index(owner)
        ws.append(np.broadcast_to(np.eye(len(a.bones))[parent],(len(p),len(a.bones))))
        vs.append(p);faces.append(f+count)
        extra.append(attr);tag.append(np.full(len(p),k))
        parts.append(dict(name=label,start=count,count=len(p)))
        count+=len(p)
    p,f,w,attr,tags=[np.concatenate(g) for g in (vs,faces,ws,extra,tag)]
    mesh=trimesh.Trimesh(p,f,process=False)
    require(mesh.is_watertight and mesh.is_winding_consistent and mesh.euler_number==2*len(parts),"open skin")
    require(np.max((w>0).sum(1))<=4 and np.max(np.abs(w.sum(1)-1))<1e-6 and np.min(w)>=0,"bad skin")
    normals=np.array(mesh.vertex_normals)
    return dict(p=p,f=f,w=w,tags=tags,attr=attr,normals=normals),parts


def unfold(data):
    p,f,tags=[data[n] for n in ("p","f","tags")]
    # Use higher texel density on the worn frontal face.
    factor=np.where(tags==1,1.52,np.where(tags>3,.775,1.))
    atlas=xatlas.Atlas()
    atlas.add_mesh((p*factor[:,None]).astype("f"),f.astype("uint32"))
    co=xatlas.ChartOptions()
    co.max_iterations=2
    co.fix_winding=True

    po=xatlas.PackOptions()
    po.resolution=2048
    po.padding=10
    po.bilinear=True
    atlas.generate(chart_options=co,pack_options=po)
    mapping,indices,uv=atlas[0]
    require(np.array_equal(mapping[indices],f),"atlas face mismatch")
    print("uv",atlas.width,atlas.height,atlas.chart_count,round(atlas.utilization,3),flush=True)
    from seams import fix
    data["uv"]=fix(uv[indices].copy())
    require(np.isfinite(uv).all() and uv.min()>=0 and uv.max()<=1,"UV range")


def ambient(data,n=144):
    from trimesh.ray.ray_pyembree import RayMeshIntersector
    p,f,N=[data[k] for k in ('p','f','normals')]
    inter=RayMeshIntersector(trimesh.Trimesh(p,f,process=False))
    strength=np.zeros(len(p))
    count=np.zeros(len(p))
    v0=p+N*.002
    for j in range(n):
        y=1.-2*(j+.5)/n
        t=j*2.39996323
        arm=np.sqrt(1.-y*y)
        d=np.array([arm*np.cos(t),y,arm*np.sin(t)])
        light=N@d
        ids=np.flatnonzero(light>.035)
        count[ids]+=light[ids]
        v=v0[ids]
        pos,ray,face=inter.intersects_location(v,np.broadcast_to(d,v.shape).copy(),multiple_hits=False)
        if len(ray):
            dst=np.linalg.norm(pos-v[ray],axis=1)
            strength[ids[ray]]+=light[ids[ray]]*np.exp(-1.35*dst)
    data["ao"]=1-np.clip(strength/np.maximum(count,1.),0.,1.)


def generate(out,source=None):
    out.mkdir(parents=True)
    a,(plan,poses)=posekit()
    if not source:
        bake_hide(a,out)
        source=out/"flex_final.npz"
    data,parts=assemble(a,source)
    np.savez(out/"body.npz",**data)
    p,f,w,tags=data["p"],data["f"],data["w"],data["tags"]
    plate=p[tags==1]
    leading=plate[np.lexsort((np.abs(plate[:,0]),plate[:,1]))[0]]
    plan["points"]={"edge":leading.tolist()}
    plan["spec"]["tool"]["width"]=float(np.ptp(plate[:,0]))
    plan["spec"]["tool"]["height"]=float(np.ptp(plate[:,2]))
    plan["spec"]["tool"]["edge"]=(leading/a.scale).tolist()
    plan["patches"]=parts
    plan["measure"]=dict(bounds=np.ptp(p,axis=0).tolist(),vertices=len(p),triangles=len(f))
    print("geometry",plan["measure"],"edge",leading.round(3),flush=True)
    write(out/"plan.json",plan)
    np.savez(out/"poses.npz",**poses)
    unfold(data)
    np.savez(out/"mesh.npz",vertices=p,weights=w,indices=f.flatten(),sizes=np.full(len(f),3),uv=data["uv"].reshape(-1,2))
    ambient(data)
    np.savez(out/"surface.npz",**data)
    print("cavity",np.percentile(data["ao"],(0,5,50,90)).round(2))


if __name__=="__main__":
    generate(*[Path(x).resolve() for x in sys.argv[1:]])

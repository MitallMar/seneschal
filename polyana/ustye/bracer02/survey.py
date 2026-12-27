"""Build a moving arm envelope and check local signed distances on the actual skin.
Blender 5.2, not a closed-volume assumption for the whole character.
"""
import numpy as np,sys,time,json
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree as Tree
sys.path.insert(0,str(Path(__file__).parent))
from arm import Body,TAGS,polar,save
def survey(src,out,stride=1,moving=False):
    b=Body(src)
    t0=time.perf_counter()
    a=np.arange(-180,180,4)
    u=np.linspace(.05,.91,70)
    z=u*b.length
    dirs=polar(a,1.,0.)
    directions=[Vector(v) for v in dirs]
    origins=[Vector((0,0,t)) for t in z]
    topology={s:b.limb(s) for s in TAGS}
    surfaces={s:topology[s][1].tolist() for s in TAGS}
    def tree(s,p):return Tree.FromPolygons(p.tolist(),surfaces[s],all_triangles=True)
    def rays(t):
        result=[[t.ray_cast(o,d,160.)[3] for d in directions] for o in origins]
        return np.asarray(result,dtype=float)
    rest=[]
    for s in TAGS:
        neutral=b.local(s,b.v[topology[s][0]])
        raw=rays(tree(s,neutral))
        assert np.isfinite(raw).mean()>.995
        for row in raw:
            good=np.where(np.isfinite(row))[0]
            assert len(good)>.9*len(a)
            row[:]=np.interp(np.arange(len(a)),good,row[good],period=len(a))
        rest.append(raw)
    rest=np.array(rest)
    target=rest.max(0)+3.0
    grid=polar(a[None,:],target,z[:,None])
    tests=[Vector(q) for q in grid.reshape(-1,3)]
    def sdf(t):
        near=[t.find_nearest(x) for x in tests]
        signed=np.array([dist if (x-q).dot(n)>=0 else -dist for x,(q,n,i,dist) in zip(tests,near)])
        proj=np.einsum('ij,ij->i',np.array([q[1] for q in near]),np.tile(dirs,(len(z),1)))
        return signed.reshape(target.shape),proj.reshape(target.shape)
    labels=[];sweep=[];angles=[];signed=[]
    if moving or b.name=='orc_m':
        for clip,frame,m in b.poses(skip=stride):
            world=b.skin(m)
            for s in TAGS:
                p=b.local(s,world[topology[s][0]],m)
                t=tree(s,p)
                r=rays(t)
                d,g=sdf(t)
                labels.append((clip,frame,s))
                sweep.append(r.astype('f'));angles.append(g.astype('f'));signed.append(d.astype('f'))
    elapsed=round(time.perf_counter()-t0,3)
    print('BR_SURVEY',b.name,round(b.length,2),[len(topology[s][0]) for s in TAGS],len(labels),elapsed,flush=True)
    np.savez(out/(b.name+'.npz'),u=u,z=z,a=a,rest=rest,grid=grid,target=target,
          sweep=np.asarray(sweep),angles=np.asarray(angles),signed=np.asarray(signed))
    save(out/(b.name+'.json'),dict(source=b.g.sha,labels=labels,seconds=elapsed,arm=b.length))
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    dest=Path(args[1]);dest.mkdir(exist_ok=False,parents=True)
    for k in ['human_f','orc_m']:survey(Path(args[0])/k,dest,int(args[2]))

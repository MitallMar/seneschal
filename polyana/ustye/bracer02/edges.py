"""Measure the angular extent of the swept hand and flexor on both arms.
Narrow bands extend through the cuff rim and raised plates. Use distance as
a guard even in places where the nearest normal is almost tangent.
"""
import numpy as np,sys,time
from pathlib import Path
from mathutils import Vector
from mathutils.bvhtree import BVHTree as Tree
sys.path.insert(0,str(Path(__file__).parent))
from arm import Body,TAGS,polar,save
def survey(w,d):
    b=Body(w/'base/orc_m')
    geometry={s:b.limb(s) for s in TAGS}
    start=time.perf_counter()
    curve=np.load(d/'surface.npz')
    a=curve['a']
    ia=np.where(abs(a)<=100)[0]
    z=np.r_[np.arange(22.,69.,2),np.arange(166.,267.,3)]
    rs=np.array([np.interp(z,curve['z'],v) for v in curve['form'][:,ia].T]).T
    depth=np.array([.4,3.8,7.2,12.,17.])
    pts=polar(a[None,ia,None],rs[:,:,None]+depth,z[:,None,None])
    test=[Vector(v) for v in pts.reshape(-1,3)]
    masks=[];labels=[];face={tag:geometry[tag][1].tolist() for tag in TAGS}
    for clip,frame,m in b.poses():
        p=b.skin(m)
        for tag in TAGS:
            arm=b.local(tag,p[geometry[tag][0]],m)
            tree=Tree.FromPolygons(arm.tolist(),face[tag],all_triangles=True)
            signed=np.fromiter((dist if (x-q).dot(normal)>=0 else -dist for x in test
                       for q,normal,idx,dist in [tree.find_nearest(x)]),np.float32,count=len(test))
            masks.append(signed.reshape(pts.shape[:3]))
            labels.append((clip,frame,tag))
    values=np.asarray(masks)
    print("BR_BANDS",values.shape,round(time.perf_counter()-start,2),flush=True)
    save(d/'band-frames.json',labels)
    np.savez(d/'bands.npz',a=a[ia],z=z,rs=rs,depth=depth,signed=values)
if __name__=='__main__':survey(*map(Path,sys.argv[-2:]))

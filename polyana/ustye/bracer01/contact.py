"""Numerical GLB skin vs both fitted bracers on sampled frames. Blender BVH."""
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree as Tree
import sys,json,time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'rig01'))
from glb import Glb
def check(folder,gear,dest,step):
    start=time.perf_counter()
    g=Glb(folder/'body.glb')
    data=json.loads((folder/'bind.json').read_text('utf8'))
    v,f,ids,w,ibm=g.skin()
    volumes=[]
    for k in ('steel','steel_lod'):
        obj=Glb(gear/(k+'.glb'))
        p,h=obj.mesh()
        volumes.append((k,Tree.FromPolygons(p.tolist(),h.tolist(),all_triangles=True),p.min(0)-15,p.max(0)+15))
    select=np.flatnonzero(w.ravel()>0)
    vid=select//4
    order=np.argsort(ids.ravel()[select])
    groups=[]
    for batch in np.split(order,np.where(np.diff(ids.ravel()[select][order]))[0]+1):
        ind=vid[batch];u=w.ravel()[select[batch]]
        groups.append((ids.ravel()[select[batch[0]]],ind,np.c_[v[ind],np.ones(len(ind))]*u[:,None]))
    report=[];challenge=[]
    for clip in g.clips:
        end=round(g.duration(clip)*60)
        times=np.unique(np.r_[np.arange(0,end+1,1 if clip=='Climb' else step),end])
        states=g.pose(clip,times/60)@ibm
        for frame,pose in zip(times,states):
            p=np.zeros_like(v)
            for i,ind,weighted in groups:p[ind]+=weighted@pose[i,:3].T
            for tag in ('.R','.L'):
                attach=np.array(data['mounts_m'][tag]);attach[:3,3]*=1000
                T=pose[g.names['Sleeve'+tag]]@attach
                pts=(p-T[:3,3])@T[:3,:3]
                zone=(pts[:,2]>0)&(pts[:,2]<260)&(abs(pts[:,0])<170)&(abs(pts[:,1])<170)
                faces=f[zone[f].any(1)]
                ix,tris=np.unique(faces.ravel(),return_inverse=True)
                tris=tris.reshape(-1,3)
                assert len(tris)>50
                tx=Tree.FromPolygons(pts[ix].tolist(),tris.tolist(),all_triangles=True)
                for k,br,lo,hi in volumes:
                    hits=tx.overlap(br)
                    if clip=='Bend' and frame==0:
                        moved=Tree.FromPolygons((pts[ix]+[0,-13,0]).tolist(),tris.tolist(),all_triangles=True)
                        challenge.append(len(moved.overlap(br)))
                    example=[]
                    if hits:
                        face=faces[hits[0][0]]
                        example.extend([np.rint(a[face].mean(0)).astype(int).tolist() for a in [v,pts]])
                    report.append([clip,int(frame),tag,k,len(hits),example])
    assert min(challenge)>0
    bad=[t for t in report if t[4]]
    from collections import Counter
    elapsed=round(time.perf_counter()-start,2)
    print('BR_QA',folder.name,len(report),len(bad),Counter(x[0] for x in bad),max(bad,key=lambda r:r[4],default=[]),min(challenge),elapsed,flush=True)
    (dest/(folder.name+'.json')).write_text(json.dumps(dict(samples=report,challenge=challenge,seconds=elapsed)),encoding='utf8')
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    out=Path(args[2]);out.mkdir(exist_ok=True,parents=True)
    for k in args[4:]:check(Path(args[0])/k,Path(args[1])/k/'coat',out,int(args[3]))

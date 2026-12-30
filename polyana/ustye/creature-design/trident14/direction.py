"""Anatomical and motion directions in the lateral projection. +Z points toward the head."""
import numpy as np,sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'trident10'))
from motion import A,GLB,dump,sha

def angles(file):
    g=GLB(file)
    xyz,j,w,f=g.geometry()
    x=xyz*1000.
    idx=25099
    assert g.names[j[idx,0]]=='Sting' and w[idx,0]==1
    tip=x[idx]
    edges=np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),1),axis=0)
    a,b=x[edges].transpose(1,0,2)
    centers=[]
    for d in [5,8,11]:
        y=tip[1]+d
        sel=((a[:,1]-y)*(b[:,1]-y)<0)&(a[:,2]>240)&(abs(a[:,0])<12)
        vert=edges[sel].ravel()
        assert np.all(j[vert,0]==7) and np.all(w[vert,0]==1.)
        t=(y-a[sel,1])/(b[sel,1]-a[sel,1])
        q=a[sel]+t[:,None]*(b[sel]-a[sel])
        centers.append((q.max(0)+q.min(0))/2.)
    def angle(v):return float(np.rad2deg(np.arctan2(v[2],-v[1])))
    result={'sha':sha(file)}
    for clip,frame in [('Takeoff',0),('Hover',0),('Dive',56)]:
        m=A.frames(g,clip,[frame/60.])[0]
        rot=m[7,:3,:3]
        pos=rot@tip+m[7,:3,3]
        axis=rot@(tip-[0.,-108.,202.])
        offsets=[rot@(tip-c) for c in centers]
        item=result[clip]=dict(frame=frame,axis=angle(axis),tipAngles=list(map(angle,offsets)),tipMM=pos.tolist())
        if clip=='Dive':
            prev=A.frames(g,clip,[55/60.])[0,7]
            v=pos-(prev[:3,:3]@tip+prev[:3,3])
            item.update(deltaMM=v.tolist(),motion=angle(v),separation=angle(v)-angle(offsets[1]))
    return result
if __name__=='__main__':
    out=Path(sys.argv[1])
    report=[angles(out/f) for f in ['Trident14.glb','Sting/Sting.glb']]
    dump(Path(sys.argv[2]),report)
    for r in report:print(r['Dive'])

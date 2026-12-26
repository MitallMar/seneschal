"""Evaluate the exported skin, not just the bone heights."""
import sys
from pathlib import Path
import numpy as np
from glb import Glb
def frames(g,key,index=None):
    v,f,ids,w,ibm=g.skin()
    if index is not None:v,ids,w=v[index],ids[index],w[index]
    mats=g.pose(key,np.arange(round(g.duration(key)*60)+1)/60)
    aug=np.c_[v,np.ones(len(v))]
    # Each nonzero influence contributes only once.
    i,j=np.where(w>0);bones=ids[i,j]
    for pose in mats:
        p=np.zeros_like(v)
        m=(pose@ibm)[:,:3]
        np.add.at(p,i,np.einsum('ijk,ik->ij',m[bones],aug[i]*w[i,j,None]))
        yield p,pose
def floor(g,name,verbose=False):
    v,f,ids,w,ibm=g.skin()
    height=v[:,2].max()
    foot=(v[:,2]<.089*height)
    hand=(np.abs(v[:,0])>.158*height)&(v[:,2]<.54*height)&(v[:,2]>.34*height)
    parts=[foot&(v[:,0]*s>0) for s in (-1,1)]+[hand&(v[:,0]*s>0) for s in (-1,1)]
    for k in ('Climb','Block','Walk'):
        data=[]
        for i,(p,G) in enumerate(frames(g,k)):
            h=[q.min() for q in [p[m,2] for m in parts]]
            if k=='Climb':
                penetration=np.minimum(-760-p[:,1],1000-p[:,2])
                mid=penetration.argmax()
                h.extend([max(0,penetration.max()),p[:,2].min()])
                if verbose and i%3==0:
                    print(i,*np.round(h[:5]).astype(int),np.round(v[mid]).astype(int) if penetration.max()>0 else '')
            data.append(h)
        q=np.array(data)
        print(name,k,'foot',np.round([q[:,:2].min(),q[:,:2].min(1).max()]),'worst',np.round(q.min(0)),np.round(q.max(0)))
if __name__=='__main__':
    for p in sys.argv[1:]:floor(Glb(Path(p)/'body.glb'),Path(p).name,Path(p).name=='human_m')

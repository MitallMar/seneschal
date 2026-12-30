"""One side only. Measure before reflecting and before committing to a complete skeleton."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import vanes as v
from vanes import Tree,case
import igl

def shell(src):
    dd=np.load(src/'Case.npz')
    out=[]
    for field,t in [('v','f'),('w','g')]:
        p,i=np.unique(dd[field][:,:3],axis=0,return_inverse=True)
        tri=i[dd[t]]
        if field=='v':
            tri=tri[(p[tri][:,:,0].max(1)>-1.e-3)&(p[tri][:,:,1].max(1)>-2.)&
                    (p[tri][:,:,2].min(1)<196.)]
        ids,inv=np.unique(tri,return_inverse=True)
        out.append((p[ids],inv.reshape(-1,3)))
    return out

def fit(root,fan,step=3):
    (deck,d),(lid,l)=shell(root/'source')
    p0=len(deck);p1=p0+len(lid)
    tri=np.vstack([d,l+p0,fan.f+p1])
    B=v.lid_motion(fan.motion[0,:,0])
    def pos(i,close=False):
        cap=(lid-v.PIVOT)@B[i,:3,:3].T+B[i,:3,3] if not close else lid
        return np.vstack([deck,cap,fan.points(i)])
    tree=Tree(root,pos(65),tri)
    def test(i,close=False):
        x=pos(i,close)
        h=tree.hits(x)
        p=np.sort(tri[h[:,:2].astype(int),0],axis=1)
        hits={}
        for k,r in [('deck-lid',(p[:,0]<p0)&(p[:,1]>=p0)&(p[:,1]<p1)),
                    ('deck-wing',(p[:,0]<p0)&(p[:,1]>=p1)),('lid-wing',(p[:,0]>=p0)&(p[:,0]<p1)&(p[:,1]>=p1)),
                    ('wing-wing',p[:,0]>=p1)]:
            if np.any(r):hits[k]=[int(r.sum()),h[r,4:].mean(0).round(2).tolist()]
        return hits
    print('injected',test(94,True),flush=True)
    results={}
    for i in range(0,217,step):
        for key,z in test(i).items():results.setdefault(key,[]).append([i,*z])
    tree.close()
    print('cross',[(k,len(a),a[0],max(a,key=lambda r:r[1]),a[-1]) for k,a in results.items()],flush=True)
    # Closest sampled vertices to the actual case triangles, in their rest frames.
    for field,p,f in [('deck',deck,d),('lid',lid,l)]:
        points=np.vstack([fan.points(i) if field=='deck' else (fan.points(i)-B[i,:3,3])@B[i,:3,:3]+v.PIVOT
                          for i in range(0,217,step)])
        near=cKDTree(p).query(points)[0]
        ids=np.where(near<near.min()+6.)[0]
        ds,ix,q=igl.point_mesh_squared_distance(points[ids],p,f)
        j=ids[ds.argmin()]
        print('near',field,np.sqrt(ds.min()),'frame',j//len(fan.x)*step,points[j].round(2),'axis',p[:,0].min(),flush=True)
    return results

if __name__=='__main__':
    root=Path(sys.argv[1])
    fan=v.Fan(root/'source')
    fit(root,fan,int(sys.argv[2]))

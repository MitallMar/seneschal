"""Offline filter. Never import this in training or inference."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from scipy.spatial.distance import cdist

def signature(r,D,P):
    x=r.markers(D,P)[:,:45]-P[:,1,None]
    x=x@D[:,1]
    order=np.r_[r.mirror[1:]-1,33+np.r_[4:8,0:4,10:12,8:10]]
    assert np.array_equal(order[order],np.arange(45))
    return np.stack([x,x[:,order]*[-1,1,1]]).reshape(2,len(x),-1)/np.sqrt(45)

def nearest(a,b):
    # Euclidean via blocked dot products, then clamp numerical zeros.
    q=np.sum(b*b,axis=1)
    return np.concatenate([np.sqrt(np.maximum(0,(np.sum(c*c,axis=1)[:,None]+q-2*c@b.T).min(1)))
                           for c in np.array_split(a,1+len(a)//256)])

def guard(base,parts):
    ref=[]
    err=[]
    for key in FORMS:
        r=Rig(base,key)
        paths=sorted((base/"vault"/key).glob("*.npz"))
        assert len(paths)==(4 if key=="K01" else 3)
        for f in paths:
            a=load(f)
            D=Rotation.from_matrix(a["G"].reshape(-1,3,3)).as_matrix().reshape(a["G"].shape)@tr(r.G)
            P=a["P"]
            assert norm(D[:,0]-np.eye(3)).max()<1e-5 and norm(P[:,0]).max()<1e-5
            ref.append(signature(r,D,P))
            err.append([norm(P-r.fk(D,P[:,1])).max()*1000,
                        norm(r.skin(D[::4],P[::4])-a["vertices"]).max()*1000])
    ref=np.concatenate(ref,axis=1)
    print("GUARD",ref.shape,"FK/SKIN max mm",np.max(err,axis=0),flush=True)
    assert ref.shape==(2,1318,135) and np.max(err)<.05
    reference=ref.reshape(-1,135)
    r=Rig(base,"F01")
    earlier=[]
    out={}
    for part in parts:
        folder=base/"corpus"/part
        sha=digest(folder/"poses.npz")
        assert sha==read(folder/"input.json")["poses"]
        a=load(folder/"poses.npz")
        x=signature(r,a["D"],a["P"])
        dist=nearest(x[0],reference)
        assert np.allclose(dist[:8],cdist(x[0,:8],reference).min(1))
        keep=dist>.035
        d=None
        if earlier:
            cross=nearest(x[0],np.vstack(earlier))
            keep&=cross>.025
            d=float(cross[keep].min())
        assert keep.mean()>.60
        earlier.append(x[:,keep].reshape(-1,135))
        write(folder/"selection.json",dict(poses=sha,selected=np.flatnonzero(keep)))
        out[part]=dict(n=int(keep.sum()),total=len(keep),nearest_m=float(dist[keep].min()),
                       separate_m=d,selection=digest(folder/"selection.json"))
        print(part,out[part],flush=True)
    write(base/"logs"/("guard-smoke.json" if parts==["smoke"] else "guard.json"),
          dict(records=ref.shape[1],max_mm=np.max(err,axis=0),splits=out))

if __name__=="__main__":
    guard(Path(sys.argv[1]),sys.argv[2:])

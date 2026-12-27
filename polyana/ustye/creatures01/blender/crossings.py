"""Check selected non-adjacent surfaces on the actual imported triangles.
The fast pass only rejects disjoint boxes. Keep every suspect for a BVH check.
"""
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
import json
import sys
import time
from itertools import combinations

src,engine,audit,out=map(Path,sys.argv[-4:])
cfg=json.loads((src/"plan.json").read_text("utf8"))
geo=dict(np.load(audit/"imported.npz"))
p=geo["points"]
w=geo["weights"]
tri=geo["faces"]
patch=geo["patch"]
names=[c["name"] for c in cfg["patches"]]
assert np.all(patch[tri]==patch[tri[:,0],None])


def group(label):
    slot=label.split(".")
    if slot[0] in ("scoop","keel","horn","mouth","mandible"):
        return "face"
    if slot[0] in ("pad","digit","nail","heel"):
        return "foot."+slot[1]
    return label


collections={}
for i,name in enumerate(names):
    collections.setdefault(group(name),[]).append(i)
indices={k:np.flatnonzero(np.isin(patch,x)) for k,x in collections.items()}
faces={k:np.searchsorted(idx,tri[np.isin(tri[:,0],idx)]).tolist() for k,idx in indices.items()}
pairs=[]
for a,b in combinations(indices,2):
    seg1,_,leg1=a.partition(".")
    seg2,_,leg2=b.partition(".")
    if leg1 and leg2:
        if leg1!=leg2 or {seg1,seg2}=={"foot","shoulder"}:
            pairs.append((a,b))
    elif leg1 or leg2:
        if "shoulder" not in (seg1,seg2):
            pairs.append((a,b))

def local_overlap():
    failures=[]
    for i,name in enumerate(names):
        ids=np.flatnonzero(patch==i)
        tris=np.searchsorted(ids,tri[np.isin(tri[:,0],ids)])
        # Weld the position duplicate at the UV seam before filtering shared faces.
        _,ix,remap=np.unique(p[ids],axis=0,return_index=True,return_inverse=True)
        remap=remap.ravel()
        t=remap[tris]
        b=BVHTree.FromPolygons(p[ids[ix]].tolist(),t.tolist(),all_triangles=True,epsilon=0.)
        bad=[(j,k) for j,k in b.overlap(b) if j<k and not set(t[j]).intersection(t[k])]
        if bad:
            print("self",name,p[ids[ix]][t[bad[0][0]]].round(4),p[ids[ix]][t[bad[0][1]]].round(4))
            failures.append((name,len(bad)))
    return failures


def evaluate(clip, stride):
    mat=np.load(audit/(clip+".npz"))["skin"][::stride,:,:3,:]
    rows={}
    count=0
    for start in range(0,len(mat),48):
        m=mat[start:start+48]
        pos=np.empty((len(m),len(p),3))
        for j in range(len(cfg["bones"])):
            mask=w[:,j]>.99999
            if mask.any():
                pos[:,mask]=p[mask]@m[:,j,:3,:3].transpose(0,2,1)+m[:,j,None,:3,3]
        mask=w.max(axis=1)<=.99999
        if mask.any():
            tr=(w[mask]@m.reshape(len(m),-1,12)).reshape(len(m),-1,3,4)
            pos[:,mask]=np.einsum("tvab,vb->tva",tr,np.c_[p[mask],np.ones(mask.sum())])
        boxes={k:(pos[:,idx].min(1),pos[:,idx].max(1)) for k,idx in indices.items()}
        cache={}
        def get(j,k):
            if (j,k) not in cache:
                cache[j,k]=BVHTree.FromPolygons(pos[j,indices[k]].tolist(),faces[k],all_triangles=True)
            return cache[j,k]
        for a,b in pairs:
            lo,hi=boxes[a]
            low,high=boxes[b]
            candidates=np.flatnonzero(np.all(np.maximum(lo,low)<=np.minimum(hi,high),axis=1))
            for j in candidates:
                count+=1
                hits=get(j,a).overlap(get(j,b))
                if hits:
                    rows.setdefault(a+"/"+b,[]).append([int((j+start)*stride),len(hits)])
    return dict(samples=len(mat),bvh=count,crossings=rows)


stride=int(sys.argv[-5])
t=time.monotonic()
result={"step":stride,"pairs":len(pairs),"self_rest":local_overlap(),
        "clips":{k:evaluate(k,stride) for k in cfg["clips"]}}
result["seconds"]=time.monotonic()-t
(out/"crossings.json").write_text(json.dumps(result,indent=2),encoding="utf-8")
print("CREATURE_CROSSINGS_OK",result["seconds"],result["self_rest"],
      {k:{p:len(h) for p,h in x["crossings"].items()} for k,x in result["clips"].items()})

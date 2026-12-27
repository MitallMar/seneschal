"""Blender background. Triangle contacts on rigid pieces at the imported Godot poses."""
import sys
import json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree
from time import perf_counter

def pieces(root,key):
    a=np.load(root/"neutral"/f"{key}.npz")
    names=a["names"].tolist()
    owner=a["W"].argmax(1)
    tris=a["tri"]
    part=owner[tris[:,0]]
    sets=[]
    for j in range(len(names)):
        ix=np.flatnonzero(owner==j)
        f=np.searchsorted(ix,tris[part==j])
        assert (ix[f]==tris[part==j]).all()
        sets.append((a["v"][ix]-a["rest"][j,:3,3],f.tolist()))
    return names,a["parent"],sets

def pairs(profile,D,P,only=None):
    names,parents,sets=profile
    rows={}
    tested=0
    for frame,(d,p) in enumerate(zip(D,P)):
        xyz=[v@q.T+t for (v,f),q,t in zip(sets,d,p)]
        lo=np.stack([v.min(0) if len(v) else np.ones(3)*np.inf for v in xyz])
        hi=np.stack([v.max(0) if len(v) else np.ones(3)*(-np.inf) for v in xyz])
        mask=(lo[:,None]<=hi[None]).all(-1)
        ix,jx=np.where(np.triu(mask&mask.T,k=1))
        trees={}
        for i,j in zip(ix,jx):
            if parents[j]==i or (only is not None and i not in only and j not in only):
                continue
            tested+=1
            for k in (i,j):
                if k not in trees:
                    trees[k]=BVHTree.FromPolygons(xyz[k].tolist(),sets[k][1],all_triangles=True,epsilon=0.)
            contacts=trees[i].overlap(trees[j])
            if contacts:
                label=names[i]+" / "+names[j]
                rows.setdefault(label,[]).append([frame,len(contacts)])
    return dict(pairs=rows,frames=len(D),tested=tested)

def main(root,mode):
    if mode in ("guide","five"):
        a=pieces(root,"F01")
        result={}
        for label in ("in","out"):
            f=label+".npz" if mode=="guide" else "Five_"+label+"_120.npz"
            seq=np.load(root/"wan"/mode/f)
            result[label]=pairs(a,seq["D"],seq["P"],set(range(14,18)))
        text=json.dumps(result)
        (root/"wan"/mode/"contact.json").write_text(text)
        print("CONTACT",[(k,[(p,len(v),v[0][0],v[-1][0]) for p,v in rec["pairs"].items()]) for k,rec in result.items()])
        return
    assert mode in ("series","final")
    dst=root/"metrics"/("final" if mode=="final" else "")
    data={}
    started=perf_counter()
    for path in sorted((dst/"traces").glob("*.npz")):
        method,key,clip=path.stem.split("_",2)
        profile=pieces(root,key)
        seq=np.load(path)
        data[path.stem]=pairs(profile,seq["D"],seq["P"])
        if len(data)%10==0:
            print("CONTACT",len(data),round(perf_counter()-started,1),flush=True)
    assert len(data)==(13 if mode=="final" else 74)
    (dst/"overlap.json").write_text(json.dumps(data))
    print("CONTACT_OK",len(data),round(perf_counter()-started,1))

if __name__=="__main__":
    main(Path(sys.argv[-2]),sys.argv[-1])

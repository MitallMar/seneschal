"""Broad-phase AABB + triangle overlaps on real rigid skin pieces, skipping own/parent attachments."""
from pathlib import Path
import json,sys
from mathutils.bvhtree import BVHTree
import numpy as np

def probe(shape,poses,skip=1):
    names=shape["names"].tolist()
    owner=shape["owner"]
    faces=shape["tri"]
    pieces=[]
    for j in range(len(names)):
        ix=np.flatnonzero(owner==j)
        f=faces[owner[faces[:,0]]==j]
        local=np.searchsorted(ix,f)
        assert np.array_equal(ix[local],f)
        pieces.append((shape["verts"][ix],local.tolist()))
    par=shape["par"]
    pairs={}
    count=0
    z=np.full((len(poses),len(names)),np.inf)
    for i,mat in enumerate(poses):
        vs=[v@m[:3,:3].T+m[:3,3] for (v,f),m in zip(pieces,mat)]
        low=np.stack([a.min(0) if len(a) else np.ones(3)*np.inf for a in vs])
        z[i]=low[:,2]
        if i%skip:
            continue
        high=np.stack([a.max(0) if len(a) else np.ones(3)*(-np.inf) for a in vs])
        hit=(low[:,None]<=high[None]).all(-1)
        trees={}
        for j,k in zip(*np.where(np.triu(hit&hit.T,1))):
            if par[j]==k or par[k]==j:
                continue
            for b in (j,k):
                if b not in trees:
                    trees[b]=BVHTree.FromPolygons(vs[b].tolist(),pieces[b][1],all_triangles=True,epsilon=0.)
            cross=trees[j].overlap(trees[k])
            count+=1
            if cross:
                pair=names[j]+"/"+names[k]
                pairs.setdefault(pair,[]).append([i,len(cross)])
    issues={name:[rows[0][0],rows[-1][0],len(rows),max(n for i,n in rows)] for name,rows in pairs.items()}
    mins={names[j]:[int(z[:,j].argmin()),round(float(z[:,j].min()*1000),3)] for j in range(1,len(names)) if z[:,j].min()<-.00015}
    return dict(n=len(poses),pair_tests=count,issues=issues,below=mins,raw=pairs)

if __name__=="__main__":
    work,key,rev,kind=sys.argv[-4:]
    folder=Path(work)/key/rev
    shape=dict(np.load(folder/"shape.npz"))
    clips=json.loads((folder/"motion.json").read_text())["clips"]
    results={}
    for name in clips:
        src=folder/(name+".npz") if kind=="draft" else folder/"trace"/(name+".npz")
        poses=np.load(src)["mat"]
        rec=probe(shape,poses,3 if kind=="draft" else 1)
        results[name]=rec
        print(name,rec["issues"],rec["below"],flush=True)
    (folder/(kind+"-contacts.json")).write_text(json.dumps(results))
    print("CONTACT_OK",len(results),sum(r["n"] for r in results.values()))

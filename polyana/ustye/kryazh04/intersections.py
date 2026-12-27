"""Check actual triangles for folds. Ignore only shared vertex pairs, including the UV seam."""
import bpy
import sys
import json
from pathlib import Path
import numpy as np
from mathutils.bvhtree import BVHTree


def hits(p,f):
    tree=BVHTree.FromPolygons(p.tolist(),f.tolist(),all_triangles=True,epsilon=0.)
    pairs=np.asarray([(i,j) for i,j in tree.overlap(tree) if i<j],int).reshape(-1,2)
    if not len(pairs):return pairs
    shared=(f[pairs[:,0],:,None]==f[pairs[:,1],None,:]).any(axis=(1,2))
    return pairs[~shared]


if __name__=="__main__":
    path=Path(sys.argv[-1])
    g=dict(np.load(path))
    v,f=g['p'],g['f']
    ix=hits(v,f)
    print("CROSS",len(ix))
    if len(ix):
        print(np.unique(np.round(v[f[ix[:,0]]].mean(1),1),axis=0)[:12])
        np.save(path.with_suffix(".cross.npy"),ix)

"""Shared automatic local search on an existing shoulder seam.

Minimize the additional twist within a finite grid. No per-clip authoring.
The scapula rotates about its link; the arm counterrotates to keep the chain.
"""
import numpy as np
from rigdata import skin_points
from contacts import Tree


def finish(work, clip, side, values):
    b = clip.body
    result = np.zeros(clip.n)
    if not b.dog or not np.any(values):
        return result, dict(status="unused")
    leg = "F"+side
    vertices, faces = b.vid[leg], b.faces[leg]
    tree = Tree(work, b.x[vertices],faces)
    # Detect only a non-local fold near the shoulder here. The final body audit
    # covers the complete forelimb separately, including the wrist.
    joint = b.index("Scap"+side)
    upper = np.any(b.weight[vertices[faces],joint] > .01,axis=1)
    def folds(poses):
        def count(x):
            h = tree.hits(x)
            region = upper[h[:,:2].astype(int)].any(axis=1)
            return int((region & (h[:,3]>.050)).sum())
        return np.array([count(x) for x in skin_points(poses @ b.inv,b.local[leg])])

    current = clip.sample(side, values)
    changed = np.flatnonzero(np.any(current!=clip.original,axis=(1,2,3)))
    ref = folds(clip.original[changed])
    before = folds(current[changed])
    bad = before>ref
    if not bad.any():
        tree.close()
        return result, dict(status="clean", worse=0)
    ids = changed[bad]
    # Keep both the entry and the exit outside the protected motion seam.
    distance = abs(np.arange(clip.n)[:,None]-ids[None,:]/4.).min(1)
    w = np.clip((7-distance)/6,0,1)
    w = w**3*(10+w*(-15+6*w))
    w[:2],w[-2:] = 0,0
    handed = 1. if side=="L" else -1.
    clip.scapula = {}
    scores = []
    # Check all bad frames; confirm the first satisfying amplitude over the
    # whole window. The opposite sign is a fallback for reversed shapes.
    for sign in [1,-1]:
        for magnitude in range(1,19):
            angle=sign*magnitude
            x = w*angle*handed
            clip.scapula[side]=x
            trial = clip.sample(side,values)
            err = folds(trial[ids])
            count = int((err>ref[bad]).sum())
            scores.append([angle,count])
            if count:
                continue
            broad = np.flatnonzero(np.any(clip.original!=trial,axis=(1,2,3)))
            a = folds(clip.original[broad])
            z = folds(trial[broad])
            if np.any((z>0)&(a==0)) or (z>a).sum()>=bad.sum():
                continue
            result = x
            break
        if result.any():
            break
    tree.close()
    clip.scapula = {}
    return result,dict(status="corrected" if result.any() else "unresolved",worse=len(ids),
                       ticks=ids,profile=scores,peak=float(abs(result).max()))

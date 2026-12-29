"""Independent exact-predicate face-pair detection incl. point contacts."""
import json
from pathlib import Path
import sys
import time
import numpy as np
from igl.copyleft.cgal import remesh_self_intersections
from surface import Surface, test
from model import zones, ZONES


def ids(a,n):
    return a.min(1)*n+a.max(1)


def audit(work,s,run):
    t = time.perf_counter()
    a = np.load(work/(run+'.npz'))
    d = a['d']
    n = len(s.f)
    rows = []
    for i,delta in enumerate(d):
        x = s.pose(delta)
        h = s.tree.hits(x)
        pairs = remesh_self_intersections(x,s.f,detect_only=True,cutoff=20000)[2]
        assert len(pairs)<20000
        shared = (s.f[pairs[:,0],:,None]==s.f[pairs[:,1],None,:]).any((1,2))
        pairs = pairs[~shared]
        key = ids(pairs,n)
        actual = ids(h[:,:2].astype(int),n)
        extras = pairs[~np.isin(key,actual)]
        j,k = extras.T
        z = zones(s.fp[j],s.fp[k],s.far[j],s.far[k])
        found = s.label(h)[0]
        more = np.bincount(z,minlength=19)
        unique = (more>0) & (np.bincount(found,minlength=19)==0)
        rows.append([len(actual),len(key),int((~np.isin(actual,key)).sum()),len(extras),*more,*unique])
        if i%500==0:
            print(run,i,round(time.perf_counter()-t,1),flush=True)
    data = np.array(rows)
    np.savez(work/(run+'_exact.npz'),data=data,sec=time.perf_counter()-t)
    print('pairs / additional areas',data[:,:4].sum(0),data[:,23:].sum(0),flush=True)


if __name__=='__main__':
    work = Path(sys.argv[1])
    test(work)
    s = Surface(work)
    for name in sys.argv[2:]:
        audit(work,s,name)
    s.tree.close()

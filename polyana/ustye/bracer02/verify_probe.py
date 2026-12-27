"""Compare a real baked mesh returned by Godot with the stored morph targets, mm."""
from pathlib import Path
import numpy as np
from scipy.spatial import cKDTree
import sys
from arm import Glb
from glb import YUP
item,probe=map(Path,sys.argv[1:3])
with probe.open('rb') as f:
    for name in ('steel','steel_lod'):
        g=Glb(item/(name+'.glb'));v,_=g.mesh()
        deltas=np.asarray([g.arr(q['POSITION'])@YUP.T*1000 for q in g.j['meshes'][0]['primitives'][0]['targets']])
        for i,k in enumerate([[0]*8,[0,.6,0,0,0,0,0,0],[.4,.33,.2,.1,.15,.32,.05,.79]]):
            n=int.from_bytes(f.read(4),'little')
            points=np.frombuffer(f.read(n*12),dtype='<f4').reshape(n,3)@YUP.T*1000
            if i==0:
                _,idx=cKDTree(v).query(points)
                assert n>0 and len(cKDTree(points).query(v)[0])==len(v)
                assert np.max(cKDTree(points).query(v)[0])<.001
            expected=(v+np.einsum('k,kij->ij',k,deltas))[idx]
            errors=np.linalg.norm(expected-points,axis=1)
            print('BR_BAKE',name,i,n,np.percentile(errors,[50,95,100]).round(6).tolist())
            assert errors.max()<.001
    assert not f.read(1)

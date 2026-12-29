"""Second measurement, computed on the skinned mesh without proxy centres or radii."""
import ctypes as ct
import json
from pathlib import Path
import sys
import time
import igl
import numpy as np
from scipy.sparse import csr_matrix
from model import Model, zones, ZONES, PARTS
from extract import verified


class Tree:
    def __init__(self,work,x,faces):
        self.lib = lib = ct.CDLL(str((work/'cross.dll').resolve()))
        lib.make_tree.restype = ct.c_void_p
        lib.make_tree.argtypes = [ct.c_void_p,ct.c_int,ct.c_void_p,ct.c_int]
        lib.free_tree.argtypes = [ct.c_void_p]
        lib.free_tree.restype = None
        lib.intersect.argtypes = [ct.c_void_p,ct.c_void_p,ct.c_void_p,ct.c_int]
        x = np.ascontiguousarray(x,dtype='d')
        f = np.ascontiguousarray(faces,dtype='i4')
        assert x.shape[1:]==f.shape[1:]==(3,) and 0<=f.min()<=f.max()<len(x) and len(f)>0
        self.n = len(x)
        self.tree = lib.make_tree(x.ctypes.data,len(x),f.ctypes.data,len(f))
        self.rows = np.empty((len(f)*2,7))

    def hits(self,x):
        p = np.ascontiguousarray(x,dtype='d')
        assert p.shape==(self.n,3) and np.isfinite(p).all()
        n = self.lib.intersect(self.tree,p.ctypes.data,self.rows.ctypes.data,len(self.rows))
        assert 0<=n<=len(self.rows)
        return self.rows[:n].copy()

    def close(self):
        self.lib.free_tree(self.tree)


def test(work):
    x = np.array([[-1,-1,0],[1,-1,0],[0,1,0],[0,0,-1],[0,0,1],[0,.75,.5]],dtype=float)
    t = Tree(work,x,[[0,1,2],[3,4,5]])
    h = t.hits(x)
    assert h.shape==(1,7) and np.allclose(h[0,2:],[.5,0,0,.25,0])
    x[3:,0]+=3
    assert len(t.hits(x))==0
    t.close()


class Surface:
    def __init__(self,work):
        m = Model(work)
        d = np.load(work/'pieces.npz')
        self.x,self.part = x,part = d['x'],d['part']
        self.skin = d['skin']
        self.f = f = d['f'][part[d['f'][:,0]]>=0]
        self.fp = fp = part[f[:,0]]
        self.far = x[f].mean(1)[:,1] < m.cut[fp]
        self.tree = Tree(work,x,f)
        self.near = np.zeros((len(f),5),dtype=bool)
        for p in range(5):
            ix = np.where(part==p)[0]
            other = np.where(part!=p)[0]
            distance = np.full(len(x),1.)
            distance[other] = igl.signed_distance(x[other],x[ix],np.searchsorted(ix,f[fp==p]),
                                        igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
            self.near[:,p] = distance[f].min(1)<=.020
        book = json.loads(verified(work,'motion').read_text(encoding='utf-8-sig'))
        self.sole = []
        for leg in PARTS[1:]:
            a = np.array(book['paw_rest'][leg])
            sel = (np.linalg.norm(x-a,axis=1)<.215)&(x[:,1]<.107*abs(a[2]/.438))
            assert sel.sum()>50
            self.sole.append(np.where(sel)[0])
        basis = self.skin[:,:,None]*np.column_stack([x,np.ones(len(x))])[:,None,:]
        self.basis = csr_matrix(basis.reshape(len(x),-1))

    def pose(self,delta):
        return self.basis@delta[:,:3].transpose(0,2,1).reshape(-1,3)

    def label(self,h):
        i,j = h[:,:2].astype(int).T
        a,b = self.fp[i],self.fp[j]
        z = zones(a,b,self.far[i],self.far[j])
        exempt = (z<5)&(h[:,3]<=.050) | (z>=5)&(z<9)&self.near[i,b]&self.near[j,a]
        return z,exempt

    def audit(self,delta):
        x = self.pose(delta)
        h = self.tree.hits(x)
        z,exempt = self.label(h)
        key = z+len(ZONES)*exempt
        n = len(ZONES)*2
        count = np.bincount(key,minlength=n)
        length = np.bincount(key,weights=h[:,2],minlength=n)
        span = np.zeros(n)
        np.maximum.at(span,key,h[:,3])
        low = [x[:,1].min()]+[x[ix,1].min() for ix in self.sole]
        return count,length,span,low


def evaluate(work,run):
    test(work)
    s = Surface(work)
    data = np.load(work/(run+'.npz'))
    poses = data['d']
    assert run in ('forecast','play')
    start = time.perf_counter()
    results = [s.audit(d) for d in poses]
    took = time.perf_counter()-start
    count,length,span,low = [np.array(a) for a in zip(*results)]
    np.savez(work/(run+'_truth.npz'),count=count,length=length,span=span,low=low,sec=took)
    print(run,len(poses),'sec',round(took,3),'triangles',len(s.f),'sole',list(map(len,s.sole)),flush=True)
    print('positive ticks', (count[:,:19]>0).sum(0),'excluded', (count[:,19:]>0).sum(0),flush=True)
    s.tree.close()


if __name__=='__main__':
    for run in sys.argv[2:]:
        evaluate(Path(sys.argv[1]),run)

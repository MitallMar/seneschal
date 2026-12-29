"""Only bind.npz is consumed here. All spatial calculations are in metres."""
import sys
import time
from pathlib import Path
import igl
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.spatial import cKDTree
from scipy.spatial.distance import cdist

PARTS = ('body','FR','FL','HR','HL')


def split(data):
    x,first,remap = np.unique(data['xyz'], axis=0, return_index=True, return_inverse=True)
    f = remap[data['faces']]
    edges = f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,counts = np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert np.all(counts == 2)
    adj = coo_matrix((np.ones(len(edges)),edges.T),shape=(len(x),len(x)))
    count,labels = connected_components(adj,directed=False)
    assert count == 110
    groups = []
    for i in np.argsort(-np.bincount(labels))[:5]:
        p = x[labels==i]
        key = 'body' if np.ptp(p[:,2])>2 else ('F' if p[:,2].mean()<0 else 'H')+('R' if p[:,0].mean()>0 else 'L')
        groups.append((PARTS.index(key),i))
    assert sorted(j for j,_ in groups) == list(range(5))
    label = np.full(count,-1)
    for j,i in groups:
        label[i] = j
    part = label[labels]
    assert (part[f] == part[f[:,0],None]).all()
    skin = np.zeros((len(remap),len(data['names'])))
    np.add.at(skin,(np.arange(len(remap))[:,None],data['ids']),data['weights'])
    assert abs(skin-skin[first][remap]).max()<1e-5
    return x,f,part,skin[first],first


def pack(x,faces,skin,dense=False):
    # Candidate centres on the 1 cm grid in bind space. Select deep centres first.
    step = .010
    axes = [np.arange(np.ceil(v.min()/step),np.floor(v.max()/step)+1)*step for v in x.T]
    grid = np.stack(np.meshgrid(*axes,indexing='ij'),axis=-1).reshape(-1,3)
    r = -igl.signed_distance(grid,x,faces,igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_PSEUDONORMAL)[0]
    assert np.isfinite(r).all() and (r>0).mean()<.75
    if dense:
        live = np.where(r>=.012)[0]
    else:
        axis = 2 if np.ptp(x[:,2])>2 else 1
        table = np.arange(len(r)).reshape(tuple(map(len,axes)))
        rows = np.moveaxis(table,axis,0).reshape(len(axes[axis]),-1)
        live = rows[np.arange(len(rows)),r[rows].argmax(1)]
        live = live[r[live]>=.006]
    balls = []
    while live.size:
        i = live[r[live].argmax()]
        balls.append(i)
        dist = np.linalg.norm(grid[live]-grid[i],axis=1)
        limit = np.maximum(1.02*r[i], .62*(r[i]+r[live])) if dense else .43*(r[i]+r[live])
        live = live[dist>=limit]
    c,r = grid[balls],r[balls]
    assert (igl.fast_winding_number(x,faces,c)>.99).all()
    # Local votes use surface samples on the same closed piece.
    dst,near = cKDTree(x).query(c,k=24)
    votes = np.einsum('ij,ijk->ik',np.exp(-2*(dst/r[:,None])**2),skin[near])
    owner = votes.argmax(1)
    gaps = cdist(x,c)-r
    assigned = gaps.argmin(1)
    extra = np.array([np.quantile(gaps[assigned==i,i],.90) if (assigned==i).any() else 0
                      for i in range(len(r))])
    return c,r,r+np.clip(extra,0,.65*r),owner


def fit(work,pilot):
    data = np.load(work/'bind.npz')
    x,f,part,skin,first = split(data)
    names = data['names'].tolist()
    t = time.perf_counter()
    result = []
    for j in ([1,0] if pilot else range(5)):
        ix = np.where(part==j)[0]
        tri = np.searchsorted(ix,f[part[f[:,0]]==j])
        if j in (2,4):
            c,r,out,bone,_ = result[-1]
            c = c*[-1,1,1]
            bone = np.array([names.index(n[:-1]+'L' if n.endswith('R') else n)
                             for n in (names[b] for b in bone)])
            assert cKDTree(x[ix]).query(x[part==j-1]*[-1,1,1])[0].max()<1e-5
        else:
            c,r,out,bone = pack(x[ix],tri,skin[ix],pilot and '--dense' in sys.argv)
        result.append((c,r,out,bone,np.full(len(r),j)))
        print(PARTS[j],len(r),'balls, time',round(time.perf_counter()-t,2))
        if pilot:
            for i in np.argsort(c[:,2] if j==0 else -c[:,1]):
                print(names[bone[i]],np.rint(c[i]*1000).astype(int),*np.rint([r[i]*1000,out[i]*1000]).astype(int))
        else:
            for radius in (r*.65,r,out,out*1.12):
                gap=(cdist(x[ix],c)-radius).min(1)*1000
                print('coverage, gap p50 p95 max mm',round(float((gap<=0.01).mean()),3),np.round(np.r_[np.quantile(gap,[.5,.95]),gap.max()],1))
    if not pilot:
        c,r,out,bone,p = [np.concatenate(a) for a in zip(*result)]
        np.savez(work/'balls.npz',c=c,r=r,out=out,bone=bone,part=p)
        np.savez(work/'pieces.npz',x=x,f=f,part=part,skin=skin,first=first)


if __name__ == '__main__':
    fit(Path(sys.argv[1]), '--pilot' in sys.argv)

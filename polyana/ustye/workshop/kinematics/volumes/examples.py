"""Additional measurements on declared controls and witnesses chosen after playback."""
import json
from pathlib import Path
import sys
import igl
import numpy as np
from scipy.spatial import cKDTree
from surface import Surface, test
from model import Model, ZONES, norm
from score import spans
from clips import check


def gap(x,f,y,g):
    """Minimum for disjoint meshes. Vertex-face and interior edge-edge minima."""
    dist = min(igl.point_mesh_squared_distance(x,y,g)[0].min(),
               igl.point_mesh_squared_distance(y,x,f)[0].min())**.5
    def edges(x,t):
        e = np.unique(np.sort(t[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
        a,b = x[e].transpose(1,0,2)
        return a,b-a,(a+b)*.5,norm(b-a)*.5
    a,u,c,r = edges(x,f)
    b,v,d,s = edges(y,g)
    pairs = cKDTree(c).sparse_distance_matrix(cKDTree(d),float(dist+r.max()+s.max()),output_type='ndarray')
    i,j = pairs['i'],pairs['j']
    keep = pairs['v']<=dist+r[i]+s[j]
    i,j = i[keep],j[keep]
    a,u,b,v = a[i],u[i],b[j],v[j]
    w = b-a
    dot = lambda a,b:(a*b).sum(1)
    A,B,C,D,E = dot(u,u),dot(u,v),dot(v,v),dot(w,u),dot(w,v)
    det = A*C-B*B
    nonparallel = det>1e-14*A*C
    alpha = np.divide(C*D-B*E,det,where=nonparallel,out=np.zeros_like(A))
    beta = np.divide(B*D-A*E,det,where=nonparallel,out=np.zeros_like(A))
    valid = nonparallel&(alpha>0)&(alpha<1)&(beta>0)&(beta<1)
    sep = norm((w-alpha[:,None]*u+beta[:,None]*v)[valid])
    return float(min(dist,sep.min(initial=dist)))


def witness(m,s,a,i,z):
    x = s.pose(a['d'][i])
    centers = m.centres(a['d'][i])
    group = m.groups[z]
    j,k = m.i[group],m.j[group]
    dist = norm(centers[j]-centers[k])
    assert not m.local[group].any()
    ratio = dist/(m.r[j]+m.r[k])
    depth = a['depth'][i,:,z]
    hits = s.tree.hits(x)
    mask,ex = s.label(hits)
    h = hits[(mask==z)&~ex]
    out = dict(region=ZONES[z],alerts_mm=(depth*1000).round(3).tolist(),
               first_scale=float(ratio.min()),count=len(h),line_mm=float(h[:,2].sum()*1000),
               angle=a['flag'][i].tolist())
    if z>=13:
        meshes = []
        for p in (m.part[j[0]],m.part[k[0]]):
            ix = np.where(s.part==p)[0]
            meshes.append((x[ix],np.searchsorted(ix,s.f[s.fp==p])))
        inside = []
        for (u,_),(v,t) in (meshes,meshes[::-1]):
            sd = igl.signed_distance(u,v,t,igl.SignedDistanceType.SIGNED_DISTANCE_TYPE_WINDING_NUMBER)[0]
            inside.append([int((sd<0).sum()),float(sd.min()*1000)])
        out['vertices'] = inside
        if not len(h):
            out['clearance_mm'] = gap(*meshes[0],*meshes[1])*1000
    return out


def main(work):
    check(work)
    test(work)
    assert [len(g) for g in spans([1,0,1,1,0,1],True)]==[2,2]
    assert [len(g) for g in spans([1,0,1,1,0,1],False)]==[1,2,1]
    m,s = Model(work),Surface(work)
    off = json.loads((work/'timeline.json').read_text())['offsets']
    play = dict(np.load(work/'play.npz'))
    controls = dict(np.load(work/'forecast.npz'))
    ids = controls['ids'].tolist()
    results = {}
    for name,t,z in [('start',29,14),('runTrot',15.25,17),('miss',34,18),('run',16.5,14),
                     ('leapLeft360',23,9),('leapLeft360',39.5,9)]:
        results[name+'_'+str(t)] = witness(m,s,play,off[name][0]+round(t*4),z)
    for name in ['F.R.10','F.L.10','F.both.8','F.both.9','F.both.10','FR.-10.20','FR.-20.20','FR.-40.20']:
        results[name] = witness(m,s,controls,ids.index(name),13 if name.startswith('F.') else 9)
    assert results['F.both.10']['count']>0 and results['F.both.10']['alerts_mm'][2]>0
    assert all(not results[k]['count'] and results[k]['alerts_mm'][2]<0
               for k in ('F.R.10','F.L.10','F.both.8'))
    assert results['start_29']['count'] and results['start_29']['alerts_mm'][2]<0
    assert results['miss_34']['clearance_mm']>0 and results['miss_34']['alerts_mm'][2]>0
    assert not any(results['runTrot_15.25']['angle'])
    assert results['runTrot_15.25']['count'] and results['runTrot_15.25']['alerts_mm'][2]>0
    # Impossible target on a copy. A second parent application breaks the stance.
    joints = m.pos.copy()
    ix = m.chains[0]
    joints[ix[-1]] = joints[ix[0]]+[0,-.90,0]
    assert m.reach(joints)[0][0]<-.10
    assert play['drift'].max()<.005<play['twice'].max()
    # Pose invariance of all shell distances under a rigid world transform.
    from scipy.spatial.transform import Rotation
    world = np.eye(4)
    world[:3,:3]=Rotation.from_rotvec([.32,.68,-.7]).as_matrix()
    world[:3,3]=[1,-2,.1]
    assert np.max(abs(m.predict(world@play['d'][::400])-m.predict(play['d'][::400])))<1e-9
    for name,r in results.items():
        print(name,r['count'],r['alerts_mm'][2],round(r['first_scale'],4),r.get('clearance_mm'),r.get('vertices'))
    s.tree.close()
    (work/'examples.json').write_text(json.dumps(results,indent=1))


if __name__=='__main__':
    main(Path(sys.argv[1]))

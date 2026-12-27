"""Compare complete outputs with the GLB and with geometric constraints."""
import hashlib, json
from pathlib import Path
import numpy as np
from statistics import median

w=Path('work')
z=np.load('reference.npz')
ref=z['ref']; clips=json.loads(str(z['clips']))
motion=json.loads(Path('inputs/motion.json').read_text(encoding="utf-8"))
test=Path("inputs/checks.json")
assert hashlib.sha256(test.read_bytes()).hexdigest()=="ea1ff1eaef41a934238e3f694bfdfa5f344894ab319b43d10f5afb1ed9430497"
archive=json.loads(test.read_text(encoding="utf-8"))["checks"]["run"]["after"]
legs=np.fromfile(w/'legs.bin','<f8').reshape(-1,11)
A,B,P=legs[:,:3],legs[:,3:6],legs[:,6:9]
norm=lambda v: np.linalg.norm(v,axis=-1)
d=norm(B-A)
valid=(d<=legs[:,9]+legs[:,10])&(d>=abs(legs[:,9]-legs[:,10]))
assert valid[:26900].all() and valid[53800:].all()
fail=(~valid).reshape(3,4,6725)[1]
print('unreachable',int(fail.sum()))
for clip,(start,n) in clips.items():
    failures=fail[:,start:start+n].sum(1)
    if failures.sum():print(clip,failures.tolist())
assert int(fail.sum())==53
def check(x,y):
    assert np.isfinite(x).all() and np.isfinite(y).all()
    err=np.max(abs(x-ref))
    assert err<1e-10
    assert np.array_equal(y[:,0],valid.astype(float))
    assert not y[~valid,1:].any()
    M=y[:,1:]
    length=max(abs(norm(M-A)-legs[:,9])[valid].max(),abs(norm(M-B)-legs[:,10])[valid].max())
    offset=norm((M-P)[:26900]).max()
    # Check plane and branch with cross products (different from the IK projection formula).
    normal=np.cross(B-A,P-A)
    solved=np.cross(B-A,M-A)
    dot=np.sum(normal*solved,axis=1)
    assert (dot[valid]>0).all()
    assert norm(np.cross(normal,solved))[valid].max()<1e-10
    assert length<1e-10 and offset<1e-10
    start,n=clips["run"]
    assert start==0 and n==137 and list(z["names"][16:20])==['ArmR','RadiusR','CarpusR','PawFR']
    p=x[16:20,:n,:,3]
    u,v=p[2]-p[1],p[3]-p[2]
    angle=np.degrees(np.arctan2(norm(np.cross(u,v)),np.sum(u*v,axis=1)))
    assert np.allclose(angle[[12,36,83]],[12,12,12.08],atol=.01)
    assert abs(norm(p[3,12]-p[0,12])-.7532)<.0001
    marker=z['bind'][19]@np.array([*motion['paw_rest']['FR'],1])
    pos=x[19,36:61]@marker
    drift=norm(pos[0]-pos).max()*1000
    assert abs(drift-archive['max_drift'])<0.005, (drift,archive['max_drift'])
    return err,length,offset,drift,angle[83]
def reject(a,b):
    try:check(a,b)
    except AssertionError:return
    raise RuntimeError("negative control escaped")
for kind in ['py','np','cpp','rt']:
    x=np.fromfile(w/f'{kind}_fk.bin','<f8').reshape(ref.shape)
    y=np.fromfile(w/f'{kind}_ik.bin','<f8').reshape(-1,4)
    print(kind,'max error, lengths, elbow, drift, angle',*check(x,y))
    if kind=='py':baseline=y
    else: assert abs(y-baseline).max()<1e-10
a=x.copy();a[19,39,0,3]+=.005;reject(a,y)
b=y.copy();b[0,0]=0;reject(x,b)
b=y.copy();b[0,1]+=.01;reject(x,b)
print('3 negative cases rejected')
rows=[json.loads(line) for line in Path('timings.jsonl').read_text().splitlines()]
assert len(rows)==32
for name in ['py','np','cpp','rt']:
    part=[r for r in rows if r['kind']==name]
    assert sorted(r['trial'] for r in part)==list(range(8))
    for op in ['fk','ik']:
        times=[r[op] for r in part]
        print(name,op,round(median(times),5),[round(x,4) for x in times])

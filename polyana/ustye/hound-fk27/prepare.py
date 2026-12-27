"""Build the common binary inputs from pinned, baked local tracks, never from a running DCC."""
import os
for lib in ["OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"]: os.environ[lib]="1"
import sys, hashlib, json
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation, Slerp
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"creatures01"))
from forge.gltf import GLB

base=Path("inputs")
work=Path("work")
work.mkdir(exist_ok=True)
def sha(f): return hashlib.sha256(f.read_bytes()).hexdigest()
for name,expected in [
    ('Hound.glb','0cffcb3217aa45bac86d3187fbe9ecee967ac48c00e6090d4afb55ae3e30df94'),
    ('motion.json','17d6fdde95ee441f45eeabc484d55cb47d584589e8b831164472b88234c3a03b')]:
    assert sha(base/name)==expected
g=GLB(base/'Hound.glb')
book=json.loads((base/'motion.json').read_text(encoding='utf8'))
assert len(g.ids)==32 and set(g.clips)==set(book['clips']) and len(g.clips)==33
assert g.parent[0]==-1 and all(0<=p<i for i,p in enumerate(g.parent) if i)
local=[]; reference=[]; clips={}; count=0
for name,rec in book['clips'].items():
    clip=g.clips[name]
    ts=np.linspace(0,rec['duration'],round(rec['duration']*240)+1)
    n=len(ts)
    clips[name]=[count,n];count+=n
    values={}
    for channel in clip['channels']:
        key=channel['target']
        j=g.ids.index(key['node'])
        sm=clip['samplers'][channel['sampler']]
        xp=g.array(sm["input"]).ravel().astype(float)
        v=g.array(sm["output"]).astype(float)
        assert sm.get('interpolation','LINEAR')=='LINEAR'
        if key['path']=='rotation':
            a=Slerp(xp,Rotation.from_quat(v))(np.clip(ts,xp[0],xp[-1])).as_matrix()
        else:
            a=np.stack([np.interp(ts,xp,col) for col in v.T],axis=-1)
        values[j,key['path']]=a
    mats=np.empty((32,n,3,4))
    for j in range(32):
        mats[j,:,:,:3]=values[j,'rotation']*values[j,'scale'][:,None,:]
        mats[j,:,:,3]=values[j,'translation']
    path=np.array(rec['root'])
    x,z,yaw=[np.interp(ts,path[:,0],col) for col in path[:,1:].T]
    world=np.broadcast_to(np.eye(4),(n,4,4)).copy()
    world[:,:3,:3]=Rotation.from_euler('y',yaw[:,None]).as_matrix()
    world[:,0,3]=x;world[:,2,3]=z
    mats[0]=world[:,:3,:3]@mats[0]
    mats[0,:,:,3]+=world[:,:3,3]
    local.append(mats)
    ref=(world[:,None]@g.forward(name,ts)).transpose(1,0,2,3)[:,:,:3,:]
    reference.append(ref)
assert count==6725
local=np.ascontiguousarray(np.concatenate(local,axis=1),'<f8')
ref=np.ascontiguousarray(np.concatenate(reference,axis=1),'<f8')
assert np.isfinite(local).all()
legs=[]
for start in [11,16,24,28]:
    # shoulder/elbow/carpus or hip/knee/hock. Use actual segment lengths, not fitted constants.
    a,m,b=ref[start:start+3,:,:,3]
    l=np.linalg.norm(m-a,axis=1)
    r=np.linalg.norm(b-m,axis=1)
    legs.append(np.column_stack([a,b,m,l,r]))
original=np.concatenate(legs)
short=original.copy();short[:,9:]*=.95
shift=original.copy();shift[:,3]+=.025
ik=np.ascontiguousarray(np.concatenate([original,short,shift]),'<f8')
parents=np.array(g.parent,'<i4')
parents.tofile(work/'parents.bin')
local.tofile(work/'local.bin')
ik.tofile(work/'legs.bin')
np.savez('reference.npz',ref=ref,bind=g.bind,clips=json.dumps(clips),names=g.names)
print('clips',len(clips),'poses',count,'nodes',len(g.ids),'ik',ik.shape,'parents',g.parent)
print('local',sha(work/'local.bin'),'legs',sha(work/'legs.bin'))

"""Read-only measurements from HoundTurn01, in metres. Run from repository root."""
from pathlib import Path
import sys, json, struct, hashlib
import numpy as np
from scipy.spatial.transform import Rotation
root = Path(__file__).resolve().parents[1]
src = Path('polyana/ustye/hound01')
sys.path.insert(0, str((src/'40-stage/source').resolve()))
from ground import read_skin
lab = root/'input'
review = root/'review'
def read(p):
    return json.loads(p.read_text(encoding="utf-8-sig"))
def save(name, value):
    (review/name).write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False),encoding='utf8')
protected = read(src.parent/'houndturn01/v02/protected.json')
glb = (lab/'v02/Hound.glb').read_bytes()
assert hashlib.sha256(glb).hexdigest()==protected['sha256']
data = json.loads(glb[20:20+struct.unpack_from('<I',glb,12)[0]])
names = [data['nodes'][k]['name'] for k in data['skins'][0]['joints']]
book = read(lab/'v02/motion.json')
meta, mat, marker, rest, weights = read_skin(lab/'50-trials/poses02')
faces = np.fromfile(lab/'50-trials/faces02/indices.bin','<i4').reshape(-1,3)
assert meta['skins']==[32] and meta['hz']==240 and book['fps']==60 and len(faces)==26792
assert faces.min()>=0 and faces.max()<len(rest)
assert set(meta['clips'])==set(protected['unchanged']+protected['added'])==set(book['clips'])
neutral = read(src/'20-motion/source/rest.json')
bones = ['Arm','Radius','Carpus','PawF']
pivots = ['shoulder','elbow','wrist','fball','ftoe']
main = 'leapLeft180'
def norm(a):
    return np.linalg.norm(a,axis=-1)
def unit(a):
    return a/norm(a)[...,None]
def dot(a,b):
    return np.sum(a*b,axis=-1)
def angle(a,b):
    return np.rad2deg(np.arccos(np.clip(dot(unit(a),unit(b)),-1.,1.)))
def bends(pts):
    v = np.diff(pts,axis=-2)
    return angle(v[...,:-1,:],v[...,1:,:])
def wrap(a):
    return (a+180)%360-180
def tilt(v):
    return np.rad2deg(np.arctan2(v[...,1],-v[...,2]))
def gd(a):
    return a[...,[0,2,1]]*[1,1,-1]
def bl(a):
    return a[...,[0,2,1]]*[1,-1,1]
def turns(t):
    return Rotation.from_euler('z',t[:,None]).as_matrix()
def transform(a,rot):
    return np.einsum('tij,t...j->t...i',rot,a)
def origins(s):
    return np.array([neutral[k] for k in pivots])*([1,1,1] if s=='L' else [-1,1,1])
def serial(a):
    return np.round(a,5).tolist()
def clip(name):
    off,n = meta['clips'][name]
    ids = slice(off,off+n)
    mov=book['clips'][name]
    rootkeys=np.array(mov['root'])
    t=np.arange(n)/meta['hz']
    x,z,yaw=[np.interp(t,rootkeys[:,0],a) for a in rootkeys.T[1:]]
    base=np.array([x,-z,x*0]).T
    return ids, t*60, base, yaw
def position(name,s):
    ids,frames,base,yaw=clip(name)
    m=mat[ids].reshape(-1,32,4,3)
    idx=[names.index(b+s) for b in bones]
    bind=gd(origins(s))
    def path(i,k):
        return np.r_[bind[i],1.]@m[:,idx[k]]
    world=np.stack([path(i,min(i,3)) for i in range(5)],1)
    local=transform(bl(world)-base[:,None],turns(-yaw))
    gaps=np.stack([norm(path(i,i)-path(i,i-1)) for i in range(1,4)],1)
    foot=np.r_[book['paw_rest']['F'+s],1.]@m[:,idx[-1]]
    err=norm(foot-marker[ids,'LR'.index(s)])
    return local,world,gaps,err
def support(name,s):
    f=clip(name)[1]
    result=np.zeros(len(f),bool)
    for begin,end in book['clips'][name]['contacts']['F'+s]:
        result[round(begin*240):round(end*240)+1]=True
    return result
def pole_check(p,s):
    # Reconstruct the elbow from the shoulder and wrist, with the original pole.
    u,e,w=p[:,0],p[:,1],p[:,2]
    base=origins(s)
    a,b=norm(np.diff(base[:3],axis=0))
    rest_ray=unit(base[2]-base[0])
    arm=base[1]-base[0]
    pole=unit(arm-rest_ray*np.dot(arm,rest_ray))
    axis=unit(w-u)
    side=pole-axis*dot(axis,pole)[:,None]
    d=norm(w-u)
    along=(a*a-b*b+d*d)/(2*d)
    height=np.sqrt(np.maximum(0,a*a-along*along))
    middle=u+axis*along[:,None]
    shift=unit(side)*height[:,None]
    return middle+shift, middle-shift, norm(side)

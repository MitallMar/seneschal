"""Adapt the test bob to the F6 ear morph. Input coordinates in UE centimetres.
The underlying head is reconstructed from the same LOD0 sources as hair12/ue/extract.py.
"""
import json,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
args=sys.argv[sys.argv.index('--')+1:]
lab=Path(args[0]);logs=lab/'logs'
variant=args[1] if len(args)>1 else 'CinderV3'
assert variant in ('CinderV2','CinderV3')
c=lab.parent/'Anna_C1/cache'
pose=np.load(c/'pose.npz'); src=np.load(c/'f6/key.npz')
def ue(x): return ((x-pose['t'])@pose['R']/pose['scale'])*[.1,-.1,.1]
F=ue(src['F']);B=ue(src['B']);T=src['tri'][:,::-1]
assert F.shape==(24414,3) and T.shape==(48004,3)
with (logs/'FaceW.bin').open('rb') as f:
    nv,nf=np.fromfile(f,'<u4',2)
    vs=np.fromfile(f,'<f4',nv*3).reshape(-1,3)
    fs=np.fromfile(f,'<u4',nf*3).reshape(-1,3)
ref=BVHTree.FromPolygons(vs.tolist(),fs.tolist(),all_triangles=True)
err=max(ref.find_nearest(Vector(p))[3] for p in B)
assert err<.0001,err
tree=BVHTree.FromPolygons(F.tolist(),T.tolist(),all_triangles=True)
assert tree.ray_cast(Vector((0,0,200)),Vector((0,0,-1)),45)[1][2]>0
def read(name):
    with (logs/(name+'.bin')).open('rb') as f:
        data=[]
        for i in [480,12000]:
            n,m=np.fromfile(f,'<u4',2)
            assert n==i and m==24
            data.append(np.fromfile(f,'<f4',n*m*4).reshape(-1,m,4))
        assert not f.read(1)
    return data
source=read('CinderFit')
def measure(c):
    points=c[:,:,:3]
    starts=points[:,:-1].copy()
    # Ignore 2.5% of the first segment next to the bound root.
    starts[:,0]+=(points[:,1]-points[:,0])*.025
    delta=points[:,1:]-starts
    length=np.linalg.norm(delta,axis=2)
    hits=[]
    for i,(p,d,t) in enumerate(zip(starts.reshape(-1,3),delta.reshape(-1,3),length.ravel())):
        x,n,j,_=tree.ray_cast(Vector(p),Vector(d),float(t))
        if x is not None:hits.append((i//23,i%23,*x,float(np.dot(d,n)),j))
    hits=np.array(hits).reshape(-1,7)
    ear=(abs(hits[:,2])>8)&(hits[:,4]>155)&(hits[:,4]<165.5)&(hits[:,3]<2.7)&(hits[:,3]>-6.5)
    def count(a):
        return dict(segments=len(a),curves=len(np.unique(a[:,0])))
    return dict(all=count(hits),ears=count(hits[ear])),hits
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)
def plus(x,r):
    return r*np.logaddexp(x/r,0)
def blur(a):
    b=np.pad(a,((0,0),(2,2),(0,0)),mode='edge')
    return (b[:,:-4]+4*b[:,1:-3]+6*b[:,2:-2]+4*b[:,3:-1]+b[:,4:])/16
def fit(raw):
    a=raw[:,:,:3].astype(float)
    ref=a.copy()
    # Relax the ridge of the generic human ear before parting the side sections.
    side=smooth((abs(a[:,:,0])-4.5)/3.)
    w=side*smooth((171-a[:,:,2])/6.)
    for _ in range(2):a+=(blur(a)-a)*w[:,:,None]*.82
    x,y,z=a.transpose(2,0,1)
    # Choose one side of the helix for the whole strand, not for individual points.
    j=np.argmin(abs(z-162),axis=1)
    track=y[np.arange(len(y)),j]
    cut,front,rear,top,up,low,down,sigma,tuck,tilt,lift={
        'CinderV2':(-.65,.65,-5.30,170.9,6.7,153.3,5.7,.96,.10,.055,.26),
        'CinderV3':(-.68,-.035,-4.56,166.4,3.85,156.6,3.55,.46,.095,.038,.065)
    }[variant]
    sign=np.where(track>cut,1.,-1.)[:,None]
    boundary=np.where(sign>0,front,rear)
    upper=smooth((top-z)/up)
    lower=smooth((z-low)/down)
    alpha=smooth((abs(x)-5.25)/2.75)*upper*lower
    motion=sign*plus((boundary-y)*sign,sigma)*alpha
    y+=motion
    # Draw the locks behind the ear closer to the skull.
    x*=1-(tuck+tilt*sign)*np.exp(-((y+2.)/6.5)**2)*alpha
    z+=lift*alpha*np.tanh(abs(motion)/2)
    a[:,0]=ref[:,0]
    # Expand only sub-surface regions against the regular head. The pointed ears
    # are checked separately against F6 after the parting, in reference space.
    center=np.array([0.,.6,164.])
    v=a-center
    d=np.linalg.norm(v,axis=2)
    n=v/d[:,:,None]
    def radial(p):
        hit,_,_,t=base_tree.ray_cast(Vector(center+p*32),Vector(-p),32.)
        if hit is None:return 0
        return 32-t
    need=np.array([radial(q) for q in n.reshape(-1,3)]).reshape(d.shape)
    m=np.minimum(1,np.arange(d.shape[1])/4.)[None,:]
    gap=plus(need-d+.145,.21)*m
    gap[:,0]=0
    adjust=gap[:,:,None]*n
    for _ in range(3):
        q=blur(adjust)
        adjust=np.where((np.sum(q*n,axis=2)>gap)[:,:,None],q,adjust)
        adjust[:,0]=0
    a+=adjust
    result=raw.copy()
    result[:,:,:3]=a
    assert np.array_equal(result[:,0],raw[:,0])
    assert np.array_equal(result[:,:,3],raw[:,:,3])
    return result
base_tree=BVHTree.FromPolygons(B.tolist(),T.tolist(),all_triangles=True)
report={};out=[]
for kind,raw in zip(('guides','fibers'),source):
    new=fit(raw)
    before,_=measure(raw)
    after,h=measure(new)
    def lengths(raw):return np.linalg.norm(np.diff(raw[:,:,:3],axis=1),axis=2).sum(axis=1)
    def pct(a):return [round(float(x),5) for x in np.percentile(a,[0,50,95,100])]
    report[kind]=dict(before=before,after=after,delta_length_pct=pct((lengths(new)/lengths(raw)-1)*100),
                      movement_mm=pct(np.linalg.norm(new[:,:,:3]-raw[:,:,:3],axis=2)*10))
    print(kind,report[kind])
    if len(h):
        print('min max',h.min(0),h.max(0),'per segment',np.bincount(h[:,1].astype(int)))
        print('sample',h[::1+len(h)//6,:5])
    out.append(new)
def sample(ch):
    lo=float('inf');near=inside=0
    for t in (.25,.5,.75,1.):
        v=ch[:,:-1]+t*(ch[:,1:]-ch[:,:-1])
        for x,y,z,w in v.reshape(-1,4):
            q=Vector((x,y,z))
            hit,n,_,d=tree.find_nearest(q)
            if (q-hit).dot(n)<0:inside+=1
            r=d-float(w)/2
            if r<0:near+=1
            lo=min(lo,r)
    return dict(sample_count=len(ch)*23*4,negative_normal=inside,below_radius=near,min_margin_mm=round(lo*10,5))
for kind,ch in zip(('guides','fibers'),out):
    report[kind]['sample']=sample(ch)
    print(kind,'distance',report[kind]['sample'])
assert all(report[k]['sample']['negative_normal']==report[k]['sample']['below_radius']==0 for k in report)
assert all(report[k]['after']['all']['segments']==0 for k in report)
if (logs/(variant+'.bin')).exists():
    saved=read(variant)
    assert all(np.array_equal(a,b) for a,b in zip(saved,out))
    assert json.loads((logs/(variant+'.json')).read_text())==report
    print('Reproduction verified',variant)
    sys.exit(0)
with (logs/(variant+'.bin')).open('xb') as f:
    for ch in out:
        np.array(ch.shape[:2],'<u4').tofile(f);ch.astype('<f4').tofile(f)
(logs/(variant+'.json')).write_text(json.dumps(report,indent=2))

"""Adapt the one Cinder export to the UE reference scalp of the Anna W test copy.
Run in Blender --background. Input and output in centimetres, UE +Y forward."""
import sys,json
import numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree
from mathutils import Vector
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]); name=args[1] if len(args)>1 else 'CinderFit'
logs=root/'logs'
with (logs/'FaceW.bin').open('rb') as f:
    nv,nf=np.fromfile(f,'<u4',2)
    vs=np.fromfile(f,'<f4',nv*3).reshape(-1,3)
    fs=np.fromfile(f,'<u4',nf*3).reshape(-1,3)
tri=fs[np.min(vs[fs,2],axis=1)>151]
tree=BVHTree.FromPolygons(vs.tolist(),tri.tolist(),all_triangles=True)
def stats(a):
    return [round(float(x),6) for x in np.percentile(a,[50,95,100])]
def dist(v):
    return np.array([tree.find_nearest(Vector(p))[3]*10 for p in v])
def measure(a):
    p=a.reshape(-1,3)
    return dict(raw=stats(dist(p)))
def load(file):
    with file.open('rb') as f:
        for i in [480,12000]:
            n,m=np.fromfile(f,'<u4',2)
            assert n==i and m==24
            yield np.fromfile(f,'<f4',n*m*4).reshape(n,m,4)
        assert not f.read(1)
src=list(load(logs/'Cinder.bin'))
report={}
for k,ch in enumerate(src):
    n,m=ch.shape[:2]
    p=ch[:,:,:3].astype(float)
    if k==1:
        bl=np.load(root/'blender/Cinder_curves.npz')['points'].reshape(n,m,3)
        assert np.allclose(p,bl[:,:,[0,2,1]]*[1,1,-1],atol=1.e-5,rtol=0.)
    # Humanoit uses +X forward and negated horizontal axis, unlike the target.
    # Align to the crown and increase lateral room for the larger head and ears.
    a=p[:,:,[1,0,2]]*[-1.025,1.08,1.0]+[0,-0.6,3.8]
    r=a[:,0].copy()
    top=[]
    for x,y,z in r:
        hit,normal,i,d=tree.ray_cast(Vector((x,y,200)),Vector((0,0,-1)),45)
        if hit is None: raise ValueError((x,y,z))
        top.append(hit[:])
    v=np.array(top);delta=v-r
    arc=np.cumsum(np.linalg.norm(np.diff(a,axis=1,prepend=a[:,:1]),axis=2),axis=1)
    # Anchor roots to the first outside hit, taper the correction along arclength.
    q=np.clip(arc/8,0,1)
    a+=(1-q*q*(3-2*q))[:,:,None]*delta[:,None,:]
    ch[:,:,:3]=a
    rec=dict(count=int(n),raw_mm=stats(dist(p[:,0])),aligned_mm=stats(dist(r)),
             fit_mm=stats(dist(ch[:,0,:3])),delta_mm=stats(np.linalg.norm(delta,axis=1)*10),
             z_range=[float(v[:,2].min()),float(v[:,2].max())])
    assert rec['fit_mm'][-1]<.01
    report[['guides','fibers'][k]]=rec
with (logs/(name+'.bin')).open('xb') as f:
    for ch in src:
        np.array(ch.shape[:2],'<u4').tofile(f);ch.astype('<f4').tofile(f)
(logs/(name+'.json')).write_text(json.dumps(report,indent=2))
print('FIT',report)

"""Thin-plate RBF transfer of the inside surface. Add only the measured local allowances.
Recompute with host Python, SciPy. Outputs contain no state from the target outfit.
"""
from pathlib import Path
import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.ndimage import gaussian_filter,maximum_filter
from arm import polar,params,read,save
import sys,time
def stats(v):
    u=np.asarray(v);assert u.size and np.isfinite(u).all()
    return dict(n=int(u.size),p50=round(float(np.median(u)),4),p95=round(float(np.percentile(u,95)),4),max=round(float(u.max()),4))
def sm(q,sz,sa):
    return gaussian_filter(q,(sz,sa),mode=('nearest','wrap'))
def fit(w,out):
    start=time.perf_counter()
    d=w/'survey'
    source=np.load(d/'human_f.npz');target=np.load(d/'orc_m.npz')
    labels=read(d/'orc_m.json')['labels']
    a=target['a'];z=target['z']
    def middle(x):
        return polar(a[None,:],x['rest'].mean(0),x['z'][:,None])
    orig=middle(source);dest=middle(target)
    sel=np.zeros(orig.shape[:2],bool)
    sel[np.ix_(np.r_[0:69:6,69],np.arange(0,90,5))]=True
    guides=orig[sel];to=dest[sel]
    # The joint axis anchors taper and the two ends of the mapping.
    T=read(d/'orc_m.json')['arm'];S=read(d/'human_f.json')['arm']
    spine=np.linspace(0,1,7)[:,None]*[0.,0.,1.]
    mapper=RBFInterpolator(np.vstack([guides,spine*S])/100,np.vstack([to-guides,spine*(T-S)]),
         kernel='thin_plate_spline',degree=1,smoothing=1.e-5)
    warp=lambda p:p+mapper(p/100)
    moved=warp(orig.reshape(-1,3)).reshape(orig.shape)
    residual=np.linalg.norm(moved-dest,axis=2)
    normalised=orig.copy();normalised[:,:,2]*=T/S
    iso=np.linalg.norm(orig*T/S-dest,axis=2)
    # When a cuff is transferred bodily, the field also stretches the ornaments.
    # Measure that control directly before recutting the leather.
    from arm import parts
    trial={}
    for name,p,f in parts(w/'base/human_f/raw.glb'):
        if name in ['Hide_body','Horn0_leaf0','Bronze_ring0','Bronze_anchor00']:
            after=warp(p)
            trial[name]=[np.ptp(x,axis=0).round(2).tolist() for x in (p,after)]
    # Interpolate radial correction back to a common wrist frame.
    angle,radius,height=params(moved)
    fitted=np.array([np.interp(a,theta,r,period=360) for theta,r in zip(angle,radius)])
    for k in range(len(a)):
        assert np.all(np.diff(height[:,k])>0)
        fitted[:,k]=np.interp(z,height[:,k],fitted[:,k])
    fitted=sm(fitted,1.,1.)
    rays=target['sweep'];dot=target['angles'];signed=target['signed']
    assert len(labels)==len(rays)==1244
    reference=target['target']
    # Trust outward-facing patches at a local ray exit. An inward leaf of a
    # folded hand or a second cloth layer must not inflate the whole forearm.
    axial=reference-rays
    opposes=(axial*signed<-.05)
    normal_ok=(dot>.45)&np.isfinite(axial)&~opposes&(np.abs(axial)<17)
    surface=np.maximum(target['rest'].max(0),np.max(np.where(normal_ok,rays,0.),0))
    # Solve clearance measured along the local normal on the narrow band.
    # Avoid the almost tangent cases, which are handled by pattern cutouts.
    extra=np.where(normal_ok,np.clip((2.8-signed)/np.maximum(.45,dot),-5.,11.),-10.).max(0)
    envelope=np.maximum(surface+2.55,reference+extra)
    allowed=np.maximum(fitted+2.8,envelope)
    blend=sm(allowed,1.3,1.2)
    for _ in range(3):blend+=sm(np.maximum(allowed-blend,0),.9,1.)
    # Smooth any narrow notch before use as a backing for rigid plates.
    result=sm(blend,.74,.70)
    mask=np.broadcast_to((z[:,None]>=36)&(z[:,None]<=250)&(abs(a[None,:])<=115),surface.shape)
    report=dict(method='thin plate, target wrist mm',source=read(d/'human_f.json')['source'],
        target=read(d/'orc_m.json')['source'],points=len(guides),axial=len(spine),
        test_normalised=stats(iso[~sel]),test_rbf=stats(residual[~sel]),training=stats(residual[sel]),
        angle_error_deg=stats(np.abs((angle-a+180)%360-180)[~sel]),raw_transfer_mm=trial,
        sign=dict(total=int(rays.size),missing=int(np.isnan(axial).sum()),opposite=int(opposes.sum()),
             valid=int(normal_ok.sum()),used_region=int(normal_ok[:,mask].sum()),used_disagreements=int((opposes&normal_ok).sum())),
        maximum_correction_mm=round(float((result-fitted)[mask].max()),3),
        timing_s=round(time.perf_counter()-start,3))
    save(out/'rbf.json',report)
    np.savez(out/'surface.npz',z=z,a=a,form=result,rbf=fitted,minimum=allowed,rest=reference-3,
             dynamic=surface,src=orig,dst=dest,controls=sel,warp=moved)
    print('RBF',report)
if __name__=='__main__':fit(*map(Path,sys.argv[1:3]))

"""Make a compact working surface, and two cut lines from the motion envelope."""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import maximum_filter1d,minimum_filter1d,gaussian_filter1d
from scipy.interpolate import PchipInterpolator
from arm import read,save
def pattern(d):
    x=np.load(d/'bands.npz');q=x['signed'];z=x['z'];theta=x['a']
    y=np.load(d/'surface.npz')
    labels=read(d/'band-frames.json')
    # Rim needs 7 mm of radial space plus clearance. At the top, include the crown.
    low=z<72
    rim=q[:,low,:,:3].min((0,3))
    cap=q[:,~low].min((0,3))
    lower=np.max(np.where(rim<1.6,z[low,None],0),axis=0)
    upper=np.min(np.where(cap<1.5,z[~low,None],270),axis=0)
    # A safety margin along the long axis accounts for samples every 2 or 3 mm.
    guard=maximum_filter1d(lower,3,mode='nearest')+5.
    lip=np.maximum(guard,31+3*(theta/70)**2)
    lip=gaussian_filter1d(lip,1.0,mode='nearest')
    lip=np.maximum(lip,lower+5.)
    # Shape the proximal end over the outer ridge; the flexion side stays shorter.
    crest=PchipInterpolator([-100,-75,-64,-48,-28,-8,7,17,28,44,58,74,100],
        [161,172,184,206,227,249,255,252,239,222,210,191,169])(theta)
    high=np.minimum(crest,minimum_filter1d(upper,3,mode='nearest')-7)
    high=gaussian_filter1d(high,1.0,mode='nearest')
    high=np.minimum(high,upper-6.)
    # A nearly circular elbow in rest can leave a broad unsupported edge when
    # flexed. The softer alternative withdraws only the unsupported flank.
    unsupported=np.percentile(q[:,:,:,0],97,axis=0)
    loose=np.min(np.where(unsupported[~low]>15.,z[~low,None],275.),axis=0)
    # The elbow band starts at 166 mm. Use the long scan to resolve lower limits.
    survey=np.load(d.parent/'survey/orc_m.npz')
    shoulder=np.percentile(survey['signed'],97,axis=0)
    indices=np.searchsorted(y['a'],theta)
    loss=np.min(np.where((y['z'][:,None]>104)&(shoulder[:,indices]>16),y['z'][:,None],275.),axis=0)
    trimmed=gaussian_filter1d(np.minimum(high,np.minimum(loose,loss)+3.),1.6)
    trimmed=np.maximum(136.,np.minimum(high,trimmed))
    # Match the convention of gearparts01: angle starts at zero outside the arm.
    r=np.roll(y['form'],len(y['a'])//2,axis=1)
    profile=dict(name='orc_m',unit='mm',arm=float(round(y['z'][-1]/.91,3)),
        stations=y['z'].round(4).tolist(),radii=r.round(4).tolist(),layer=0,ease=.35,protrusions=[],
        angles=theta.tolist(),wrist=lip.round(3).tolist(),elbow=high.round(3).tolist(),recess=trimmed.round(3).tolist())
    profile['source']=read(d/'rbf.json')['target']
    save(d/'pattern.json',profile)
    print('BR_CUT',[(int(a),round(b),round(c),round(t)) for a,b,c,t in zip(theta,lip,high,trimmed) if abs(a)<77 and a%8==0])
    idx=np.argmin(q[:,low,:,:3].min(3),axis=0)
    hits={}
    for j in np.flatnonzero(lower>0):
        i=np.where(z==lower[j])[0][0]
        hits[str(theta[j])]=[lower[j],labels[idx[i,j]]]
    save(d/'limits.json',dict(angles=theta.tolist(),low=lower.tolist(),high=upper.tolist(),drivers=hits))
if __name__=='__main__':pattern(Path(sys.argv[1]))

"""Build a studio control from the same correspondences as field.py.
No humanoid asset or launcher is needed. The orc and human are our P2 meshes."""
import sys
import numpy as np
from pathlib import Path
from scipy.interpolate import RBFInterpolator
from arm import parts,read,save
def sample(w):
    d=w/'field'
    x=np.load(d/'surface.npz')
    q=x['src'][x['controls']];p=x['dst'][x['controls']]
    src=read(w/'survey/human_f.json')['arm'];dst=read(w/'survey/orc_m.json')['arm']
    spine=np.linspace(0,1,7)[:,None]*[0.,0.,1.]
    warp=RBFInterpolator(np.vstack([q,spine*src])/100,np.vstack([p-q,spine*(dst-src)]),
         kernel='thin_plate_spline',degree=1,smoothing=1.e-5)
    models={};proof={}
    for name,file in [('female','base/human_f'),('naive','base/human_f'),('fitted','seat')]:
        v=[];f=[];offset=0
        for key,a,b in parts(w/file/'raw.glb'):
            if name=='naive':a=a+warp(a/100)
            if key=='Horn0_leaf0':proof[name]=np.ptp(a,axis=0).round(2).tolist()
            v.append(a);f.append(b+offset);offset+=len(a)
        models[name]=np.concatenate(v);models[name+'_f']=np.concatenate(f)
    assert proof['naive']==read(d/'rbf.json')['raw_transfer_mm']['Horn0_leaf0'][1]
    np.savez(d/'transfer.npz',**models)
    print('BR_CONTROL',proof)
if __name__=='__main__':sample(Path(sys.argv[1]))

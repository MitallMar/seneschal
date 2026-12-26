"""Reuse the hammer atlas packer, editable split collections and GLB round-trip checks."""
from pathlib import Path
import sys,time,importlib.util
import numpy as np
root=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('stock',root/'hammer01/finish/finish.py')
stock=importlib.util.module_from_spec(spec);spec.loader.exec_module(stock)
stock.MATERIALS=('Horn0','Horn1','Horn2','Bronze','Iron','Hide','Wrap','Edge')
stock.donor_shapes=lambda parts:[]
def paint(attrs,r,low):
    base=np.ones((2,*attrs.shape[:2],4),np.float32)
    rm=np.ones_like(base);height=np.zeros(attrs.shape[:2],np.float32)
    for k in range(8):
        mask=attrs[:,:,3]==k
        if not mask.any():continue
        x,y,z,_,axis,edge,bevel,_,_=attrs[mask].T
        a=np.degrees(np.arctan2(x,-y));arc=np.radians(a)*np.hypot(x,y)
        n=stock.noise
        fleck=n(arc*.86,z*.95)
        patina=n(x*.047+y*.023,z*.037)*8+n(arc*.24,z*.132)*5+fleck*6
        if k<3:
            guide=np.array(r['shells']['leaf'+str(k)])
            mid,b,v=[np.interp(z,guide[:,0],guide[:,j]) for j in (1,2,3)]
            u=np.interp((a-mid)/b,[-1,-.9,-.3,.05,.11,.17,.26,.4,.7,1],[0,.2,.3,.4,.5,.6,.7,.8,.9,1])
            pic=horn['leaf'+str(k)]
            rgb=pic[(v*(pic.shape[0]-1)).astype(int),(u*(pic.shape[1]-1)).astype(int)].astype(float)
            crest=np.exp(-((u-.5)/.089)**2)
            rgb=rgb*np.array([1.07,1.08,1.1])+(crest*30+edge*30+patina*.46)[:,None]
            rough=.45-.085*crest;metal=.045
        else:
            c,rough,metal=[([206,154,80],.35,.67),([58,54,49],.42,.54),([153,91,47],.63,.02),
                ([84,43,29],.58,.01),([228,185,119],.58,.02)][k-3]
            rgb=np.array(c)+(patina+edge*31+bevel*7)[:,None]*[1,.9,.72]
        for j in [0,1]:
            tone=rgb if not j else rgb*([.79,.92,1.19] if k<3 else [.68,.76,.82])
            base[j,mask,:3]=np.clip(tone/255,.015,.99)
            rm[j,mask,1]=np.clip(rough+fleck*.04-edge*.08,.22,.82);rm[j,mask,2]=metal
        height[mask]=fleck*.05+patina*.005+edge*.21
    y,x=np.gradient(height)
    normal=np.ones_like(base[0]);v=np.stack([-x,-y,np.ones_like(x)],axis=2)
    normal[:,:,:3]=.5+.5*v/np.linalg.norm(v,axis=2,keepdims=True)
    return [[base[k],rm[k],normal.copy()] for k in (0,1)]
stock.paint=paint
if __name__=='__main__':
    args=sys.argv[sys.argv.index('--')+1:]
    horn=dict(np.load(Path(args[0])/'horn.npz'))
    for sub in args[1:]:
        p=Path(sub);stock.finish(p,p/'coat')
        print('BR_FINISH',p.name,flush=True)

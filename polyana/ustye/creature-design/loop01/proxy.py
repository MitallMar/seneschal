"""Early motion gate. Use the actual station frames but only the outside envelopes."""
from pathlib import Path
import sys,json
import numpy as np
sys.path.insert(0,str(Path(__file__).parent))
from spine import CLIPS,RATE,N,STEP,SHAFT,H,pose,dimensions,tusk,tusk_r,unit,BANDS

def probe(out):
    low={}
    def watch(k,x,i):
        x=np.asarray(x); a=x.argmin();v=float(x.flat[a])
        if k not in low or v<low[k][0]:low[k]=[v,int(i),[int(j) for j in np.unravel_index(a,x.shape)]]
    s=np.unique(np.r_[np.linspace(0,N*STEP,3*N+1),BANDS])
    idx=np.minimum(N-1,np.floor(s/STEP).astype(int))
    u=(s/STEP-idx)[:,None]
    lo,r,hi=dimensions(s)
    normal_r=np.maximum(r,hi)
    angles=np.arange(20)*np.pi/10
    xx=np.cos(angles)[None,:];zz=np.sin(angles)[None,:]
    U=np.linspace(0,1,25)
    for clip,count in CLIPS.items():
        low={}
        for i in range(count+1):
            p,axes,g=pose(clip,i/count)
            origin=p[idx]*(1-u)+p[idx+1]*u
            basis=axes[idx]*(1-u[:,:,None])+axes[idx+1]*u[:,:,None]
            bottom=np.where(zz>=0,hi[:,None],lo[:,None])*zz
            shell=origin[:,None]+basis[:,None,:,0]*(xx*r[:,None])[:,:,None]+basis[:,None,:,2]*bottom[:,:,None]
            jaw=np.array([p[-1]+tusk(U,j,g)@axes[-1].T for j in [-1,1]])
            watch('floor',shell[:,:,2],i)
            watch('tip-floor',jaw[:,:,2]-tusk_r(U)[None,:],i)
            for sgn in [-1,1]:
                axis=np.array([sgn*H,0])
                gap=np.linalg.norm(shell[:,:,:2]-axis,axis=2)-SHAFT
                watch('shin'+str(sgn),gap,i)
                watch('horn-shin',np.linalg.norm(jaw[:,:,:2]-axis,axis=-1)-SHAFT-tusk_r(U),i)
                watch('control-shin+12mm',gap-.012,i)
                # Raised toe, a low ellipsoid. The final model is tested independently.
                toe=(shell-[axis[0],-.107,.053])/[.081,.169,.054]
                watch('toe', (np.linalg.norm(toe,axis=2)-1)*.054,i)
            dx=np.linalg.norm(jaw[:,:,None]-origin[None,None],axis=-1)
            watch('horn-coil', (dx-normal_r-tusk_r(U)[:,None])[:,:,:-15],i)
            watch('jaw-tips',np.linalg.norm(jaw[0,-1]-jaw[1,-1])-2*tusk_r(U[-1]),i)
            delta=np.linalg.norm(p[:,None]-p[None,:],axis=-1)
            delta[np.abs(np.arange(N+1)[:,None]-np.arange(N+1))<5]=100
            watch('body-envelope',delta-.150,i)
        print(clip,'mm',json.dumps({k:[round(1000*v,3),j,ix] for k,(v,j,ix) in low.items()}))
        (out/(clip+'-proxy.json')).write_text(json.dumps(low,indent=2))
if __name__=='__main__':probe(Path(sys.argv[1]))

"""Calibrated rays, then a constrained solve. No colour segmentation or pose templates here."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from crab import *
from scipy.linalg import solveh_banded

DOF=N*3  # 3 translations at body and 33 independent absolute rotations
def cross(v):
    x,y,z=np.moveaxis(v,-1,0)
    o=np.zeros_like(x)
    return np.stack([o,z,-y,-z,o,x,y,-x,o],-1).reshape(v.shape+(3,))

def observations(pred,cam,cut):
    n=len(cam)
    assert 2<=n<=3 and .0<cut<1
    assert np.isfinite(pred["uv"]).all() and np.isfinite(pred["conf"]).all()
    raw=pred["conf"][:,:n,:M]
    guess=pred["conf"][:,:n,M:]
    seen=raw>=cut
    uv=np.where(seen[...,None],pred["uv"][:,:n,:M],pred["uv"][:,:n,M:])
    conf=np.where(seen,raw.clip(0,1),.015+.18*guess.clip(0,1))
    return dict(cam=cam,uv=uv,seen=seen,conf=conf)

def rays(obs):
    # Explicit abstention unless two or more accepted views. No hidden bank.
    cam=obs["cam"]
    good=obs["seen"]
    w=obs["conf"]**2*good
    A=cam[:,:2,:3]
    b=cam[:,:2,3]
    H=np.einsum("tvm,vij->tmij",w,tr(A)@A)
    y=np.einsum("vij,tvmj->tvmi",tr(A),obs["uv"]-b[:,None])
    rhs=(w[...,None]*y).sum(1)
    ok=good.sum(1)>=2
    out=np.full_like(rhs,np.nan)
    out[ok]=np.linalg.solve(H[ok],rhs[ok,:,None])[...,0]
    return out,ok

class Pose:
    def __init__(self,r,n,init=None):
        self.r=r
        self.n=n
        if init is None:
            self.D=np.tile(np.eye(3),(n,N,1,1))
            self.body=np.tile(r.P[1],(n,1))
        else:
            self.D=init[0].copy()
            self.body=init[1][:,1].copy()
        self.refresh()

    def refresh(self):
        r=self.r
        T=self.D
        J=np.zeros((self.n,N,3,DOF))
        J[:,1,:,:3]=np.eye(3)
        self.P=r.fk(T,self.body)
        for j in range(2,N):
            p=r.parent[j]
            J[:,j]=J[:,p]
            J[:,j,:,3*p:3*p+3]+=cross(self.P[:,j]-self.P[:,p])
        self.J=J

    def points(self,bone,offset):
        q=mv(self.D[:,bone],offset)
        J=self.J[:,bone].copy()
        cj=cross(q)
        for i,j in enumerate(bone):
            J[:,i,:,3*j:3*j+3]+=cj[:,i]
        return self.P[:,bone]+q,J

    def update(self,step,alpha=1.):
        x=step.reshape(self.n,N,3)
        limits=np.r_[.07,np.full(N-1,.38)]
        x=x*np.minimum(1.,limits/np.maximum(norm(x),1e-12))[...,None]*alpha
        self.body+=x[:,0]
        self.D[:,1:]=rotvec(x[:,1:])@self.D[:,1:]
        self.refresh()

    def state(self):
        return self.D.copy(),self.P.copy()

class System:
    def __init__(self,pose):
        self.pose=pose
        self.H=np.zeros((pose.n,DOF,DOF))
        self.b=np.zeros((pose.n,DOF))

    def observe(self,J,delta,w):
        n=self.pose.n
        a=J.reshape(n,-1,DOF)
        wt=np.broadcast_to(w,delta.shape).reshape(n,-1)
        at=tr(a*wt[...,None])
        self.H+=at@a
        self.b+=mv(at,delta.reshape(n,-1))

    def landmarks(self,obs,sigma,strength=1.):
        p=self.pose
        X,J=p.points(p.r.bone,p.r.offset)
        for i,C0 in enumerate(obs["cam"]):
            s=norm(C0[0,:3])
            A=C0[:2,:3]/s
            err=(obs["uv"][:,i]-C0[:2,3])/s-X@A.T
            w=obs["conf"][:,i]**2/(1+(norm(err)/sigma)**2)
            w[:,49:]*=.5
            self.observe(A@J,err,strength*w[...,None])

    def step(self,damp=.003,prior=1.,time=1.):
        m=self.pose
        n=m.n
        H,b=self.H,self.b
        # Soft minimum rotation in bind coordinates, shared by both sides.
        scale=np.full(N,.010)
        scale[0]=0
        scale[1]=.055
        scale[m.r.tools]=.006
        w=np.repeat(scale**2*prior,3)
        idx=np.arange(DOF)
        H[:,idx,idx]+=w+np.r_[np.ones(3),np.full(DOF-3,.14**2)]*damp
        b-=logrot(m.D).reshape(n,DOF)*w
        if n<3 or time==0:
            return np.linalg.solve(H,b[...,None])[...,0]
        # Robust constant-velocity prior in frame coordinates. Only velocities within the take.
        vel=logrot(m.D[1:]@tr(m.D[:-1]))
        vel[:,0]=np.diff(m.body,axis=0)
        acc=np.diff(vel,axis=0)
        limit=np.r_[.016,np.full(N-1,.20)]
        scale=np.r_[.5,np.full(N-1,.044)]
        wt=np.repeat(time*scale**2/np.sqrt(1+(norm(acc)/limit)**2),3,axis=1)
        band=np.zeros((2*DOF+1,n,DOF))
        i,j=np.tril_indices(DOF)
        band[i-j,:,j]=H[:,i,j].T
        for i,wi in enumerate((1,-2,1)):
            b[i:i+n-2]-=wi*wt*acc.reshape(n-2,DOF)
            for j,wj in enumerate((1,-2,1)):
                if i>=j:
                    band[(i-j)*DOF,j:j+n-2]+=wi*wj*wt
        step=solveh_banded(band.reshape(2*DOF+1,-1),b.ravel(),lower=True)
        return step.reshape(n,DOF)

def joints(r,obs):
    m=Pose(r,len(obs["uv"]))
    for i in range(20):
        q=System(m)
        f=max(0,1-i/14)
        q.landmarks(obs,.013+.19*f*f)
        m.update(q.step(.00055+.024*f,1+f,.9),.91)
    return m.state()

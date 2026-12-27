"""Fit smooth skin weights on all poses. Penalize the gradient of rigid transforms on the cage."""
from body import *
from scipy import sparse
from scipy.sparse.linalg import cg
from numba import njit


@njit
def energy(p,f,index,cov,g,mid,penalty,ids,cols,vals):
    # Sparse triangle operator. F = sum_i (bone_i(p) - rest(p)) grad(w_i).
    # Penalize its norm across the sample set plus ordinary surface diffusion.
    k=0
    for face in range(len(f)):
        m=np.empty(12,np.int64)
        slot=np.empty(12,np.int64)
        K=np.zeros((12,12))
        cnt=0
        for a in range(3):
            i=f[face,a]
            for j in range(index.shape[1]):
                if index[i,j]<0:continue
                slot[cnt]=j
                m[cnt]=a
                cnt+=1
        for h in range(cnt):
            a=m[h]
            j=slot[h]
            for l in range(h+1):
                b=m[l]
                t=slot[l]
                v=0.
                for z in range(4):
                    for y in range(4):
                        v+=mid[face,z]*mid[face,y]*cov[j,t,z,y]
                if t==j:
                    v+=.0036
                v*=g[face,a,b]*penalty[face]
                ids[k]=index[f[face,a],j]
                cols[k]=index[f[face,b],t]
                vals[k]=v
                k+=1
    return k


def solve(p,f,w,motions,*,strength=.21,outer=2):
    n=len(p)
    e=np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]))
    d=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
    L=sparse.csr_matrix((1/np.maximum(d,.018),e.T),shape=(n,n))
    L=L+L.T
    L=sparse.diags(1./np.asarray(L.sum(1)).ravel())@L
    # Give compact islands some overlap for the optimizer, but pin the feet and the plate.
    guide=w.copy()
    for _ in range(24):
        guide=.046*guide+.954*(L@guide)
    guide/=guide.sum(1,keepdims=True)
    pin=((p[:,2]<.14)|(p[:,1]<-1.89)&(abs(p[:,0])<1.17))
    guide[pin]=w[pin]
    guide[guide<.0001]=0
    drop=np.argpartition(guide,-4,axis=1)[:,:-4]
    np.put_along_axis(guide,drop,0.,axis=1)
    guide/=guide.sum(1,keepdims=True)
    view=np.where(guide>0)
    A=len(view[0])
    ix=np.full(w.shape,-1,int)
    ix[view]=np.arange(A)
    target=guide[view]
    a,b,c=p[f].transpose(1,0,2)
    u,v=b-a,c-a
    cross=np.cross(u,v)
    area=np.linalg.norm(cross,axis=1)
    grad=np.stack([np.cross(cross,x) for x in [c-b,a-c,b-a]],1)/area[:,None,None]**1.5
    g=grad@grad.transpose(0,2,1)
    mid=np.c_[(a+b+c)/3,np.ones(len(a))]
    cov=np.zeros((w.shape[1],w.shape[1],4,4))
    mats=np.concatenate([m[::max(1,len(m)//14)] for m in motions])
    q=mats[:,:,:3]-np.eye(4)[:3]
    cov=np.einsum("nkij,nlih->kljh",q,q,optimize=True)/len(mats)
    area_v=np.bincount(f.ravel(),np.repeat(area/3,3))
    prior=area_v[view[0]]*strength
    delta=np.clip(np.median(area)/area,.35,4.)
    counts=(guide>0).sum(1)[f].sum(1)
    seq=int((counts*(counts+1)//2).sum())
    ids=np.empty(seq,np.int32);cols=np.empty_like(ids);vals=np.empty(seq,float)
    for it in range(outer):
        count=energy(p,f,ix,cov,g,mid,delta,ids,cols,vals)
        assert count==seq
        half=sparse.csr_matrix((vals,(ids,cols)),shape=(A,A))
        Q=half+half.T+sparse.diags(prior-half.diagonal())
        base=np.zeros((n,len(w[0])))
        primary=np.argmax(guide,axis=1)
        base[np.arange(n),primary]=1.
        fixed=base[view]
        free=fixed==0
        for solve_no in range(4):
            keep=np.flatnonzero(free)
            dst=ix[view[0][keep],primary[view[0][keep]]]
            P=sparse.csr_matrix((np.tile([1.,-1.],len(keep)),
                (np.stack((keep,dst),1).ravel(),np.repeat(np.arange(len(keep)),2))),shape=(A,len(keep)))
            D=(P.T@Q@P).tocsr()
            rhs=P.T@(prior*target-Q@fixed)
            x,reason=cg(D,rhs,M=sparse.diags(1./D.diagonal()),rtol=3e-7,maxiter=410)
            out=P@x+fixed
            if out.min()>-.00008:break
            free[out<0]=False
        weights=np.zeros_like(w)
        weights[view]=np.maximum(out,0.)
        weights[weights<.00015]=0.
        weights/=weights.sum(1,keepdims=True)
        if it+1==outer:
            return weights
        # Focus the next solve on the worst surface distortion over time.
        longest=np.zeros(len(area))
        scale=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1)
        aug=np.c_[p,np.ones(len(p))]
        for tr in mats[::2]:
            sk=np.einsum("ijk,ik->ij",(weights@tr[:,:3].reshape(-1,12)).reshape(-1,3,4),aug)
            loss=abs(1-np.linalg.norm(sk[e[:,0]]-sk[e[:,1]],axis=1)/scale)
            longest=np.maximum(longest,loss.reshape(3,-1).max(0))
        delta*=np.clip((longest/.17)**1.05,1.,4.)
        delta=np.minimum(100.,delta)

"""RGB-only bootstrap and differential contour registration for rigid parts.

Target segment support comes from BGR alone. Only the candidate mesh can be rendered
with a face index. Projecting changes through 6x6 blocks keeps the fit independent
of a dense vertex Jacobian.
"""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from motion import *
from scipy.spatial import cKDTree
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter

PALETTE=cKDTree(unit(BGR.astype(float)))
def colours(img):
    y,x=np.nonzero(np.any(img!=BG,axis=-1))
    value=img[y,x].astype(float)
    err,part=PALETTE.query(unit(value))
    shade=norm(value)/norm(BGR[part].astype(float))
    ok=(err<.0085)&(shade>.67)&(shade<1.012)&(part>0)
    # Discard thin accidental colours, e.g. AA blends between touching parts.
    idx=part[ok]
    mass=np.bincount(idx,minlength=N)
    center=np.stack([np.bincount(idx,weights=k[ok]+.5,minlength=N) for k in (x,y)],-1)/np.maximum(1,mass[:,None])
    return center,mass

def rough(r,cam,imgs,obs=None,init=None):
    """Propose poses from visible patch centroids. A clipped patch is only weak evidence."""
    n=len(imgs)
    m=Pose(r,n,init)
    with ThreadPoolExecutor(4) as pool:
        centers,counts=zip(*pool.map(colours,imgs.reshape(-1,*imgs.shape[2:])))
    c=np.array(centers).reshape(n,len(cam),N,2)
    mass=np.array(counts).reshape(n,len(cam),N)
    # Axis centre for roughly cylindrical limbs. For the asymmetric palm use the actual mesh.
    mid=(r.ends-r.P)*.5
    mid[1]=r.center[1]
    mid[r.tools]=r.center[r.tools]
    ix=np.arange(1,N)
    # At bind, the projected visible patch does not coincide with the projection
    # of the midpoint. Correct the systematic difference, bounded if obscured.
    size=imgs.shape[2]
    full=project(r.P+mid,cam)
    for j,A in enumerate(cam):
        image,_=r.draw(r.v,A,size)
        ctr,area=colours(image)
        shift=ctr-full[j]
        cap=np.minimum(1.,(.055*size/FOV)/np.maximum(norm(shift),1.e-6))
        cap[1]=1.
        c[:,j]-=shift*(cap*np.clip((area-18)/64.,0,1))[:,None]
    for i in range(16):
        q=System(m)
        f=max(0,1-i/12)
        X,J=m.points(ix,mid[1:])
        for j,C0 in enumerate(cam):
            s=norm(C0[0,:3])
            A=C0[:2,:3]/s
            err=(c[:,j,1:]-C0[:2,3])/s-X@A.T
            w=np.clip((mass[:,j,1:]-12)/110,0,1)
            w/=1+(norm(err)/(.038+.35*f))**2
            w[:,0]*=3.
            q.observe(A@J,err,w[...,None])
        if obs is not None:
            q.landmarks(obs,.018+.035*f,2.)
        m.update(q.step(.003+.033*f,2.,1.4),.84)
    return m.state()

def edges(r,v,cam,ids,ss):
    parts=r.lookup[ids]
    h,w=parts.shape
    dy,dx=np.nonzero(parts[1:]!=parts[:-1])
    hy,hx=np.nonzero(parts[:,1:]!=parts[:,:-1])
    x=np.r_[dx,hx]
    y=np.r_[dy,hy]
    a=ids[y,x]
    b=np.r_[ids[dy+1,dx],ids[hy,hx+1]]
    z=v@cam[2,:3]
    front=(b<0)|((a>=0)&(z[r.tri[a]].sum(1)>=z[r.tri[b]].sum(1)))
    faces=np.where(front,a,b)
    delta=np.arange(len(y))<len(dy)
    x=(x+(~front&~delta))//ss
    y=(y+(~front&delta))//ss
    _,i=np.unique(y*(w//ss)+x,return_index=True)
    return y[i],x[i],faces[i]

def blur(img,sigma):
    return cv2.GaussianBlur(img,(0,0),sigma) if sigma>.01 else img

def blocks(r,D,P,cam,target,sigma,ss):
    size=len(target[0])
    verts=r.skin(D,P)
    H=np.zeros((N,6,6))
    b=np.zeros((N,6))
    cost=weight=0
    for A,t in zip(cam,target):
        raw,idx=r.draw(verts,A*ss,size*ss)
        image=cv2.resize(raw,(size,size),interpolation=cv2.INTER_AREA) if ss>1 else raw
        y,x,faces=edges(r,verts,A,idx,ss)
        if not len(faces):
            continue
        im=blur(image,sigma)
        dx=cv2.Sobel(im,cv2.CV_32F,1,0,scale=.125)[y,x]
        dy=cv2.Sobel(im,cv2.CV_32F,0,1,scale=.125)[y,x]
        diff=im[y,x].astype(np.float32)-t[y,x]
        g=unit(np.where((norm(dx)>norm(dy))[:,None],dx,dy))
        vec=np.stack([(dx*g).sum(1),(dy*g).sum(1)],-1)
        gr=norm(vec)
        res=(diff*g).sum(1)/np.maximum(2.,gr)
        w=np.minimum(gr*(sigma+.6)/30,1)**2/(1+(res/(1.6+sigma))**2)
        pix=norm(A[0,:3])
        normal=unit(vec)@A[:2,:3]/pix
        owner=r.part[faces]
        # Barycentric evaluation at the projected boundary; clamp outside samples
        # on very narrow or nearly edge-on triangles.
        tri=verts[r.tri[faces]]
        u,v,t0=tri[:,1]-tri[:,0],tri[:,2]-tri[:,0],tri[:,0]
        xy=np.stack([x+.5,y+.5],1)-A[:2,3]-t0@A[:2,:3].T
        a,c=u@A[:2,:3].T,v@A[:2,:3].T
        det=a[:,0]*c[:,1]-a[:,1]*c[:,0]
        det=np.where(abs(det)<1e-8,1.,det)
        alpha=np.clip((xy[:,0]*c[:,1]-xy[:,1]*c[:,0])/det,0,1)
        beta=np.clip((xy[:,1]*a[:,0]-xy[:,0]*a[:,1])/det,0,1-alpha)
        delta=t0+u*alpha[:,None]+v*beta[:,None]-P[owner]
        J=np.concatenate([normal,np.cross(delta,normal)],1)
        for i in range(6):
            wx=w*J[:,i]
            b[:,i]+=np.bincount(owner,weights=wx*res/pix,minlength=N)
            for k in range(i+1):
                vals=np.bincount(owner,weights=wx*J[:,k],minlength=N)
                H[:,i,k]+=vals
                if k!=i:
                    H[:,k,i]+=vals
        cost+=float((w*res**2).sum())
        weight+=float(w.sum())
    return H,b,cost,weight

SCHEDULE=[(3.2,1,6,.08),(1.6,1,5,.15),(.85,2,6,.32),(.52,2,7,.65),(.30,2,8,1.3)]
def refine(r,cam,imgs,init,obs=None,schedule=SCHEDULE,threads=4):
    n=len(imgs)
    m=Pose(r,n,init)
    log=[]
    assert imgs.shape[1]==len(cam)
    # Map local translation and absolute angular increments through the chain.
    basis=np.zeros((n,N,6,DOF))
    for j in range(1,N):
        basis[:,j,3:,3*j:3*j+3]=np.eye(3)
    with ThreadPoolExecutor(threads) as pool:
        for sigma,ss,count,mult in schedule:
            targets=[[blur(f,sigma) for f in row] for row in imgs]
            for i in range(count):
                start=perf_counter()
                q=System(m)
                if obs is not None:
                    q.landmarks(obs,.012,1.0 if sigma>1 else .27)
                def one(k):
                    return blocks(r,m.D[k],m.P[k],cam,targets[k],sigma,ss)
                basis[:,:,:3]=m.J
                results=list(pool.map(one,range(n)))
                H,b,loss,div=map(np.stack,zip(*results))
                Bt=tr(basis)
                q.H+=mult*(Bt@H@basis).sum(1)
                q.b+=mult*mv(Bt,b).sum(1)
                step=q.step(.010 if sigma>.6 else .0012,1.0,1.25)
                m.update(step,.80 if sigma>.6 else .62)
                log.append(dict(sigma=sigma,ss=ss,px=float(np.sqrt(loss.sum()/max(1.,div.sum()))),
                                sec=perf_counter()-start))
    return m.state(),log

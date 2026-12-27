"""Reduce extreme stretch by projecting the active constraints onto admissible skin weights."""
from body import *
from scipy import sparse
from scipy.optimize import minimize
from numba import njit,prange


@njit
def norm3(v):
    return np.sqrt(v[0]*v[0]+v[1]*v[1]+v[2]*v[2])


@njit
def move(m,p):
    return m[:,0]*p[0]+m[:,1]*p[1]+m[:,2]*p[2]+m[:,3]


@njit(parallel=True)
def samples(p,w,ids,poses):
    result=np.empty((len(poses),len(p),3))
    for k in prange(len(poses)):
        for i in range(len(p)):
            for a in range(3):
                x=0.
                for j in range(4):
                    if w[i,j]>0:
                        row=poses[k,ids[i,j],a]
                        x+=w[i,j]*(row[0]*p[i,0]+row[1]*p[i,1]+row[2]*p[i,2]+row[3])
                result[k,i,a]=x
    return result


@njit(parallel=True)
def residual(p,f,n,points,edge,dr,area,order,poses):
    err=np.zeros(len(edge))
    times=np.zeros(len(edge),np.int32)
    for i in prange(len(edge)):
        u,v=edge[i]
        for k in range(len(points)):
            dx=points[k,u,0]-points[k,v,0]
            dy=points[k,u,1]-points[k,v,1]
            dz=points[k,u,2]-points[k,v,2]
            change=np.sqrt(dx*dx+dy*dy+dz*dz)/dr[i]-1.
            if abs(change)>abs(err[i]):
                err[i]=change
                times[i]=k
    loss=np.zeros(len(f))
    when=np.zeros(len(f),np.int32)
    for i in prange(len(f)):
        a,b,c=f[i]
        joint=order[a,0]
        n0,n1,n2=n[i]
        for k in range(len(points)):
            u0=points[k,b,0]-points[k,a,0]
            u1=points[k,b,1]-points[k,a,1]
            u2=points[k,b,2]-points[k,a,2]
            v0=points[k,c,0]-points[k,a,0]
            v1=points[k,c,1]-points[k,a,1]
            v2=points[k,c,2]-points[k,a,2]
            x,y,z=u1*v2-u2*v1,u2*v0-u0*v2,u0*v1-u1*v0
            mat=poses[k,joint]
            f0=n0*mat[0,0]+n1*mat[0,1]+n2*mat[0,2]
            f1=n0*mat[1,0]+n1*mat[1,1]+n2*mat[1,2]
            f2=n0*mat[2,0]+n1*mat[2,1]+n2*mat[2,2]
            shrink=1-(x*f0+y*f1+z*f2)/area[i]
            if shrink>loss[i]:
                loss[i]=shrink
                when[i]=k
    return err,times,loss,when


def apply_limits(p,f,w,clips,steps=12):
    from numba import set_num_threads
    set_num_threads(6)
    # Include endpoints and turning points of every clip, and a dense set in stance changes.
    sample=np.concatenate([m[::max(1,len(m)//75)] for k,m in clips.items()])
    order=np.argsort(-w,1)[:,:4]
    compact=np.take_along_axis(w,order,1)
    free=compact[:,1:]>0.
    variable=np.full(free.shape,-1,int)
    variable[free]=np.arange(free.sum())
    values=compact[:,1:][free]
    edges=np.unique(np.sort(np.vstack((f[:,[0,1]],f[:,[1,2]],f[:,[0,2]])),1),axis=0)
    lengths=np.linalg.norm(p[edges[:,1]]-p[edges[:,0]],axis=1)
    normal=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    areas=np.linalg.norm(normal,axis=1)
    one=np.c_[p,np.ones(len(p))]
    normal=unit(normal)
    for step in range(steps):
        posed=samples(p,compact,order,sample)
        err,time,loss,when=residual(p,f,normal,posed,edges,lengths,areas,order,sample)
        hit=np.flatnonzero(abs(err)>.185)
        small=np.flatnonzero(loss>.297)
        if not len(hit)+len(small):break
        affected=np.r_[edges[hit].ravel(),f[small].ravel()]
        index=np.unique(variable[affected].ravel())
        index=index[index>=0]
        if not len(index):break
        def row(vertex,at,grad):
            trs=sample[at[:,None],order[vertex],:3,:]
            deformed=np.einsum("nkij,nj->nki",trs[:,1:]-trs[:,:1],one[vertex])
            values=np.einsum("nki,ni->nk",deformed,grad)
            cols=variable[vertex]
            use=cols>=0
            return sparse.csr_matrix((values[use],(np.nonzero(use)[0],np.searchsorted(index,cols[use]))),shape=(len(vertex),len(index)))
        i,j=edges[hit].T
        k=time[hit]
        de=posed[k,i]-posed[k,j]
        dl=unit(de)/lengths[hit,None]
        A=row(i,k,dl)-row(j,k,dl)
        b=np.sign(err[hit])*.185-err[hit]
        i,j,l=f[small].T
        k=when[small]
        u=posed[k,j]-posed[k,i]
        v=posed[k,l]-posed[k,i]
        g=act(sample[k,order[i,0],:3,:3],normal[small])/areas[small,None]
        du=np.cross(v,g)
        dv=np.cross(g,u)
        B=row(j,k,du)+row(l,k,dv)-row(i,k,du+dv)
        target=loss[small]-.30
        weight=np.minimum(7.,np.maximum(1.,(abs(err[hit])/.235)**3))
        A=sparse.vstack((sparse.diags(weight)@A,B*.66)).tocsr()
        b=np.r_[weight*b,target*.66]
        def energy(dx):
            residual=A@dx-b
            return .5*(residual@residual+1.5*(dx@dx)),A.T@residual+1.5*dx
        result=minimize(energy,np.zeros(len(index)),method='L-BFGS-B',jac=True,
                        bounds=[(-v,min(.08,.95-v)) for v in values[index]],
                        options={"maxiter":85,"ftol":1.e-10})
        values[index]+=.38*result.x
        compact[:,1:][free]=values
        compact[:,0]=1.-compact[:,1:].sum(1)
        require(compact.min()>-1e-9,"invalid primary weight")
        if abs(err).max()<.278 and loss.max()<.402:break
    compact[compact<.00015]=0.
    out=np.zeros_like(w)
    np.put_along_axis(out,order,compact,axis=1)
    return out/out.sum(1,keepdims=True)

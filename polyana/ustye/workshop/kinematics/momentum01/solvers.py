"""One linearized contact step over a whole segment, two independent implementations.

Each row describes a supporting plane in a 2D or 3D space of normalized K2
control displacements. The Momentum joint is a control, never a mesh bone.
Only the outer kinematics knows how those controls drive the full character.
"""
import time
import numpy as np
from scipy import sparse
from scipy.linalg import solveh_banded
from scipy.optimize import least_squares


def objective(u,rows,weights):
    speed,accel,penalty = weights
    terms = [np.sum(u*u), speed*np.sum(np.diff(u,axis=0)**2),
             accel*np.sum(np.diff(u,2,axis=0)**2)]
    terms.append(penalty*sum(max(0.,b-a @ u[i])**2 for i,a,b in rows))
    return np.array(terms)


def scipy_step(init,rows,weights):
    speed,accel,penalty = weights
    n,m = init.shape
    d = n*m
    i = np.eye(n)
    reg = np.vstack([i, speed**.5*np.diff(i,axis=0),accel**.5*np.diff(i,2,axis=0)])
    base = sparse.kron(reg,sparse.eye(m),format="csr")
    q = np.array([a for _,a,_ in rows]).reshape(-1,m)
    rhs = np.array([b for _,_,b in rows])*penalty**.5
    cols = m*np.array([k for k,a,b in rows],int)[:,None]+np.arange(m)
    mat = sparse.csr_matrix((q.ravel()*penalty**.5,cols.ravel(),np.arange(len(rows)+1)*m),
                            shape=(len(rows),d))
    reg = base.toarray()
    effects = mat.toarray()

    def fun(t):
        return np.r_[base@t,np.minimum(mat@t-rhs,0.)]

    def jac(t):
        return np.vstack((reg, effects * ((mat@t-rhs)<0)[:,None]))

    fit = least_squares(fun, init.ravel(), jac=jac, method="lm", max_nfev=100,
                        xtol=1.e-10, gtol=1.e-10, ftol=1.e-10)
    return fit.x.reshape(n,m), dict(iterations=fit.nfev, success=bool(fit.success),
                                   optimality=float(fit.optimality))


def make_control(dim):
    import pymomentum.geometry as geom
    if dim not in (2,3):
        raise ValueError(dim)
    skel = geom.Skeleton([geom.Joint("IK correction", -1, np.array([0.,0.,0.,1.]),np.zeros(3))])
    axes = sparse.csr_matrix(np.eye(7,dim,dtype=np.float32))
    names = (["swivel1","swivel2"] if dim==2 else ["swivelF","swingF","swingH"])
    return geom.Character("K2",skel,geom.ParameterTransform(names,skel,axes))


def momentum_step(init,rows,weights):
    import pymomentum.solver2 as mm
    speed,accel,penalty = weights
    n,m = init.shape
    ctrl = make_control(m)
    seq = mm.SequenceSolverFunction(ctrl,n)
    by_frame = [[] for _ in range(n)]
    for i,a,b in rows:
        by_frame[i].append((a,b))
    for k,items in enumerate(by_frame):
        # The package scales model-parameter residual energy by 0.1.
        seq.add_error_function(k,mm.ModelParametersErrorFunction(
            ctrl,np.zeros(m),weights=np.ones(m),weight=10.))
        if not items:
            continue
        plane = mm.PlaneErrorFunction(ctrl, above=True,weight=penalty)
        normals = np.zeros((len(items),3),np.float32)
        normals[:,:m] = np.stack([a for a,_ in items])
        targets = np.asarray([b for _,b in items],np.float32)
        plane.add_constraints(normals,targets,np.zeros(len(items),np.int32))
        seq.add_error_function(k,plane)
    seq.add_sequence_error_function_all_frames(mm.ModelParametersSequenceErrorFunction(
        ctrl,weight=speed*10.))
    seq.add_sequence_error_function_all_frames(mm.AccelerationSequenceErrorFunction(
        ctrl,weight=accel))
    opt = mm.SequenceSolverOptions()
    opt.min_iterations=2
    opt.max_iterations=70
    opt.do_line_search=True
    opt.threshold=1.e-8
    opt.regularization=1.e-6
    opt.multithreaded=False
    u=mm.solve_sequence(seq,init.astype(np.float32),opt).astype(float)
    if not np.isfinite(u).all():
        raise ValueError("Nonfinite Momentum response")
    return u, dict(success=True)


def banded(init,rows,weights):
    """Extra control against a structure-aware SciPy baseline on the same quadratic."""
    speed,acc,penalty=weights
    n,m=init.shape
    d=n*m
    idx=np.array([i for i,a,b in rows])
    normal=np.array([a for i,a,b in rows])
    rhs=np.array([b for i,a,b in rows])
    targets=(normal*(penalty*rhs)[:,None])
    template=np.zeros((2*m+1,d))
    g=np.eye(n)
    v=np.diff(g,axis=0)
    a=np.diff(g,n=2,axis=0)
    reg=g+speed*(v.T@v)+acc*(a.T@a)
    for k in range(3):
        template[m*k,:d-m*k]=np.repeat(np.diag(reg,k),m)
    triangle=np.tril_indices(m)
    coeff=penalty*normal[:,triangle[0]]*normal[:,triangle[1]]
    bands=triangle[0]-triangle[1]
    cols=idx[:,None]*m+triangle[1]
    def deficit(u):
        return rhs-(normal*u[idx]).sum(axis=1)
    def cost(u):
        return np.sum(u*(reg@u))+penalty*np.sum(np.maximum(0.,deficit(u))**2)
    u=init.copy()
    for iteration in range(80):
        active=deficit(u)>0.
        h=template.copy()
        np.add.at(h,(bands,cols[active]),coeff[active])
        g=np.zeros_like(u)
        np.add.at(g,idx[active],targets[active])
        ideal=solveh_banded(h,g.ravel(),lower=True,check_finite=False).reshape(n,m)
        change=ideal-u
        if abs(change).max()<2e-9:
            return u,iteration+1
        val=cost(u)
        for k in range(35):
            cand=u+change*2.**(-k)
            if cost(cand)<=val+1e-12:
                u=cand
                break
        else:
            raise RuntimeError("line search")
    raise RuntimeError("banded solver did not converge")


def local_banded(init,rows,weights):
    u,n=banded(init,rows,weights)
    return u,dict(success=True,iterations=n)


def solve(backend,init,rows,weights):
    start=time.perf_counter()
    u,detail = {"scipy":scipy_step,"momentum":momentum_step,"banded":local_banded}[backend](init,rows,weights)
    detail.update(time=time.perf_counter()-start, cost=objective(u,rows,weights))
    return u,detail


def check():
    # Closed form control: a single active half-space at the middle frame.
    for d in (2,3):
        n = 9
        normal=np.arange(1,d+1,dtype=float)
        normal/=np.linalg.norm(normal)
        rows=[(4,normal,1.),(4,-normal,-2.)]
        i=np.eye(n)
        weights=(.7,1.3,1.2)
        b=np.diff(i,axis=0)
        a=np.diff(i,2,axis=0)
        exact=np.linalg.solve(i+.7*b.T@b+1.3*a.T@a+np.diag(i[4])*1.2,
                              1.2*i[4])[:,None] * normal
        for key in ("scipy","momentum"):
            out,detail=solve(key, np.zeros((n,d)),rows,weights)
            err=abs(out-exact).max()
            print(key,d,"max error",err)
            assert err < .00002


if __name__ == "__main__":
    check()

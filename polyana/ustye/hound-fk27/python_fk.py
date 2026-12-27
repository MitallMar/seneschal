"""Single-thread FK + analytic two-link IK, CPython loops and NumPy batches."""
import os
for lib in ["OPENBLAS_NUM_THREADS","OMP_NUM_THREADS","MKL_NUM_THREADS"]: os.environ[lib]="1"
import numpy as np
from pathlib import Path
import math,time,sys,gc,json
work=Path('work')
parents=np.fromfile(work/'parents.bin','<i4').tolist()
local=np.fromfile(work/'local.bin','<f8').reshape(32,-1,3,4)
legs=np.fromfile(work/'legs.bin','<f8').reshape(-1,11)
N=local.shape[1]

def fk_py(data,out):
    out[0:12*N]=data[0:12*N]
    for j in range(1,32):
        p=parents[j]*N*12
        for t in range(j*N*12,(j+1)*N*12,12):
            a,b,c,d,e,f,g,h,i,k,l,m=data[t:t+12]
            for w in (0,4,8):
                x,y,z,q=out[p+w:p+w+4]
                o=t+w
                out[o]=x*a+y*e+z*i
                out[o+1]=x*b+y*f+z*k
                out[o+2]=x*c+y*g+z*l
                out[o+3]=x*d+y*h+z*m+q
            p+=12

def fk_np(data,out):
    out[0]=data[0]
    for j,p in enumerate(parents[1:],1):
        np.matmul(out[p,:,:,:3],data[j],out=out[j])
        out[j,:,:,3]+=out[p,:,:,3]

def ik_py(data,out):
    for j,(ax,ay,az,bx,by,bz,mx,my,mz,L,R) in enumerate(data):
        x,y,z=bx-ax,by-ay,bz-az
        d2=x*x+y*y+z*z
        d=math.sqrt(d2)
        if d>L+R or d<abs(L-R):
            out[j]=(0.,0.,0.,0.)
            continue
        if d<1e-12:
            out[j]=(2.,0.,0.,0.)
            continue
        x,y,z=x/d,y/d,z/d
        u,v,w=mx-ax,my-ay,mz-az
        s=x*u+y*v+z*w
        u,v,w=u-s*x,v-s*y,w-s*z
        h=math.sqrt(u*u+v*v+w*w)
        if h<1e-12:
            out[j]=(2.,0.,0.,0.)
            continue
        q=(L*L-R*R+d2)/(2*d)
        k=math.sqrt(max(0.,L*L-q*q))/h
        out[j]=(1.,ax+q*x+k*u,ay+q*y+k*v,az+q*z+k*w)

def ik_np(data,out):
    ax,ay,az,bx,by,bz,mx,my,mz,L,R=data.T
    x,y,z=bx-ax,by-ay,bz-az
    d2=x*x+y*y+z*z
    d=np.sqrt(d2)
    impossible=(d>L+R)|(d<np.abs(L-R))
    small=d<1e-12
    d[small]=1.
    x/=d;y/=d;z/=d
    u,v,w=mx-ax,my-ay,mz-az
    s=x*u+y*v+z*w
    u-=s*x;v-=s*y;w-=s*z
    h=np.sqrt(u*u+v*v+w*w)
    singular=small|(h<1e-12)
    h[singular]=1.
    q=(L*L-R*R+d2)/(2*d)
    k=np.sqrt(np.maximum(0.,L*L-q*q))/h
    out[:,0]=1.
    out[:,1]=ax+q*x+k*u
    out[:,2]=ay+q*y+k*v
    out[:,3]=az+q*z+k*w
    out[singular]=[2.,0.,0.,0.]
    out[impossible]=0.

if __name__=='__main__':
    kind=sys.argv[1]
    reps=int(sys.argv[2])
    if kind=='py':
        tasks=[(fk_py,local.ravel().tolist(),[0.]*local.size),(ik_py,legs.tolist(),[None]*len(legs))]
    else:
        tasks=[(fk_np,local,np.empty_like(local)),(ik_np,legs,np.empty((len(legs),4)))]
    for name,(fn,data,out) in zip(['fk','ik'],tasks):
        fn(data,out)
        gc.disable()
        start=time.perf_counter_ns()
        for _ in range(reps): fn(data,out)
        ns=time.perf_counter_ns()-start
        gc.enable()
        print(name,reps,ns)
        np.asarray(out,dtype='<f8').tofile(work/f'{kind}_{name}.bin')

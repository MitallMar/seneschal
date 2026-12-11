"""Original spotted toad. Implicit sculpt in mm. Run from project directory."""
import sys,time
sys.path.insert(0,'.deps')
import numpy as np
from scipy.interpolate import PchipInterpolator
from skimage.measure import marching_cubes
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix
from numpy import sqrt,exp,maximum as mx,minimum as mn,clip
from pathlib import Path
out=Path('work')
h=float(sys.argv[1]) if len(sys.argv)>1 else .32
def sat(a):return clip(a,0,1)
def smooth(a):
    t=sat(a); return t*t*(3-2*t)
def union(a,b,k):
    return mn(a,b)-.25/k*mx(k-abs(a-b),0)**2
def inter(a,b,k):return -union(-a,-b,k)
def eye(x,y,z):
    x=x-23.4;y=y+53.3;z=z-55
    return .72*x+.693974*y, .98869*z-.15*(.693974*x-.72*y), .98869*(.693974*x-.72*y)+.15*z
def gape(x,y):
    return 40.8-.122*(y+70)-.42*exp(-((x-19)/6.7)**2)+.28*exp(-((y+43)/4)**2)-1.95*smooth((y+41)/10)
def loft(x,y,z):
    # transverse sections: longitudinal station, breadth, keel, crown
    tab=np.array([(-71,0,42,42),(-70,8,36,45.8),(-67,15,32.8,49),(-62,20.8,29,51.3),(-54,27.7,23.3,54.2),(-46,31.7,19,55.8),(-36,34,16.9,57.4),(-26,35,13.7,58.4),(-15,37,8.2,59.7),(1,43,.85,60.2),(16,44,-1,57.8),(32,40,-.8,53),(48,31,1,44),(58,23.3,5,36),(65,14,10,27.5),(68,7,14,23),(69,0,18,18)]).T
    Y,W,L,H=tab; T=(H+L)/2
    r2=PchipInterpolator(Y,W**2)(y).astype('f')
    z0=PchipInterpolator(Y,T)(y).astype('f')
    aspect=W[1:-1]/(H-L)[1:-1]*2
    a=PchipInterpolator(Y[1:-1],aspect)(clip(y,-70,68)).astype('f')
    dz=z-z0
    # cheek plane broadest near the jaw
    head=smooth((-y-18)/20)
    p=2+.35*head*smooth((y+69)/13)
    taper=1+.0035*dz-.011*head*dz
    v=((x/mx(taper,.72))**p+abs(a*dz)**p)**(2/p)
    d=(v-r2)/(sqrt(v+1)+sqrt(mx(r2,0))+3)
    d=mx(d,mx(-71-y,y-69))
    j=z-gape(x,y)
    # overhanging lip, chin shelf, deep vermilion sulcus
    w=smooth((-y-30)/7)*smooth((z-23)/9)
    d+=w*(1.15*smooth(-j/1.35)-.54*exp(-((j-1.6)/1.2)**2)-.76*exp(-((j+1.9)/1.3)**2))
    return d
def ell(x,y,z,c,r,axis=None,p=2):
    x=x-c[0];y=y-c[1];z=z-c[2]
    if axis is not None:
        a=np.array(axis,dtype='f');a/=np.linalg.norm(a);b=np.array((a[1],-a[0],0));b/=np.linalg.norm(b);c=np.cross(b,a)
        x,y,z=tuple(u[0]*x+u[1]*y+u[2]*z for u in (a,b,c))
    return ((abs(x/r[0])**p+abs(y/r[1])**p+abs(z/r[2])**p)**(1/p)-1)*min(r)
def limbfield(X,Y,Z):
    D=np.full((len(X),Y.shape[1],Z.shape[2]),100,'f')
    def part(fn,lo,hi,k=2):
        sl=tuple(slice(*np.searchsorted(A.ravel(),[a-2*k-1,b+2*k+1])) for A,a,b in zip((X,Y,Z),lo,hi))
        if min(s.stop-s.start for s in sl)<=0:return
        x,y,z=X[sl[0]],Y[:,sl[1]],Z[:,:,sl[2]]
        D[sl]=union(D[sl],fn(x,y,z),k)
    def oval(c,r,axis,k=2,p=2):
        size=max(r)
        part(lambda x,y,z:ell(x,y,z,c,r,axis,p),np.array(c)-size,np.array(c)+size,k)
    def run(points,k=1.5,flat=1):
        for A,B in zip(points,points[1:]):
            a,b=np.array(A[:3]),np.array(B[:3]);u,v,w=(b-a)*[1,1,1/flat]; ra,rb=A[3],B[3]
            def tube(x,y,z):
                x=x-a[0];y=y-a[1];z=(z-a[2])/flat
                t=sat((x*u+y*v+z*w)/(u*u+v*v+w*w))
                return sqrt((x-t*u)**2+(y-t*v)**2+(z-t*w)**2)-ra-t*(rb-ra)
            part(tube,mn(a,b)-max(ra,rb),mx(a,b)+max(ra,rb),k)
    # shoulder, triceps, elbow and tapering radius
    run([(27,-24,31,10.4),(37,-18.5,26,10.2),(46,-17,19,8.1)],3.8)
    oval((38,-19,25.3),(16,10.3,10.6),(18,6,-11),3)
    run([(46,-17,19,7.8),(47.6,-26,15.2,8.6),(46,-34,11,7.2),(42,-45,6,4.6)],2.3)
    oval((46.1,-28.3,14),(14.6,8.3,8.35),(-4,-16,-7),2.6)
    oval((41,-48.7,4.25),(9,7.6,4.05),(-3,-8,-2),2.7)
    run([(44,-34,15,2),(40,-46,8,1.3),(37,-51,5,1.25)],1.9)
    # four naturally flexed digits
    for ps in [
    [(36.7,-50,3.8,2.4),(32,-54,2.8,1.97),(28.4,-56,1.62,1.72),(26,-59,1.28,1.51)],
    [(38,-53,3.4,2.35),(35,-58,2.38,1.9),(32,-63,1.85,1.57),(32,-67,1.25,1.42)],
    [(42,-54,3.25,2.35),(42.7,-60,2.3,1.9),(42.3,-65,2.05,1.7),(44,-69.4,1.24,1.47)],
    [(46,-51,3.15,2.45),(49.3,-56,2.15,1.91),(52.6,-59,1.82,1.6),(55,-60.6,1.15,1.33)]]:
        run(ps,1.05,.87)
    # hind limb, folded thigh and shank
    oval((37,28.5,25.9),(33,16.25,16.9),(23,-39,-9),4.4,2.12)
    run([(46,12,20,12),(50.3,6,17.4,10.15),(54,7,12,8.75)],3.1)
    oval((55.8,29,13.55),(29,9.78,10.4),(-7,42,-5),2.25)
    run([(54,8.4,12,8.35),(56,21,13.8,9.25),(52,38,11.45,7.85),(44,54,7.3,6.6)],2.25)
    oval((44,54,7.15),(8.3,6.9,6.95),(-2,6,0),1.9)
    run([(46,55,5.6,5.1),(54,49,4.7,5.2),(61,34,3.2,5.3)],1.6,.68)
    oval((62.3,32,3.18),(9,6.5,3.35),(3,-9,0),1.6)
    for ps in [
    [(58,32,2.8,2.48),(54,25,1.7,1.77),(53,20,1.21,1.52)],
    [(60,30,2.7,2.2),(58,20,1.86,1.79),(55,12,1.3,1.47)],
    [(62,28,2.46,2.2),(62.2,15,1.62,1.78),(61,8,1.23,1.47),(59,4,1.12,1.28)],
    [(65,28,2.78,2.2),(67,18,1.9,1.83),(67.4,8,1.59,1.57),(66.2,1,1.25,1.31),(64.8,-1.7,1.03,1.15)],
    [(67,31,2.32,2.05),(70,23,1.72,1.65),(71,18,1.28,1.5),(70,14,1.12,1.2)]]:
        run(ps,.88,.81)
    return D

def sculpt(x,y,z):
    d=loft(x,y,z)
    # muscular submandibular pouch
    d=union(d,ell(x,y,z,(0,-46,30),(23.6,17.1,14.55),(0,1,-.28)),3.6)
    d=union(d,ell(x,y,z,(20,-44,44.5),(19,10.5,10),( .45,1,-.07)),3.75)
    d=union(d,ell(x,y,z,(14,-58.6,49.5),(14.6,4.75,4.1),(.67,.75,.39)),3.2)
    d=union(d,ell(x,y,z,(9.8,-65,47.5),(5.5,4.1,3.8),(.65,1,.44)),2.8)
    d=union(d,ell(x,y,z,(20.7,-48.3,53.5),(15.6,11.8,10.4),(.28,1,-.27)),5.9)
    # gland and folds along the flanks
    d=union(d,ell(x,y,z,(31.3,-26.4,49.5),(18.1,8.35,8.1),(.24,1,-.29),2.38),1.6)
    d=union(d,ell(x,y,z,(34.6,-21,39.6),(14.4,4.6,4.4),(.16,1,-.33)),2.1)
    d=union(d,ell(x,y,z,(32.2,7,44),(26,5.7,6.35),(.095,1,-.18)),4)
    d=union(d,ell(x,y,z,(13,33,45.1),(26,8.2,5.7),(-.28,1,-.33)),5)
    # shaped orbit with upper hood, lower lid and infraorbital crease
    u,v,w=eye(x,y,z)
    q=sqrt((u/1.065)**2+(v+.32-.052*u)**2)
    d=union(d,sqrt(u*u+(v-.75)**2+(w+1.4)**2)-10.75,3.1)
    d=union(d,ell(u,v,w,(0,6.05,1.8),(10.15,4.95,6.14),(1,.05,-.05)),2.5)
    d+=.84*exp(-((q-9.15)/.65)**2)*smooth((w-1)/3)*smooth((-v+1)/4)
    # gently curved aperture
    f=sqrt(u*u+((v+.063*u+.48)/(.89-.235*smooth((v+2)/4)))**2)-7.54-.055*(w-4)
    d=inter(d,-mn(sqrt(u*u+v*v+w*w)-8.16,mx(f,2.7-w)),.84)
    # gape and commissure
    j=z-gape(x,y)
    d+=smooth((-y-29)/7)*smooth((x-y-50)/8)*(2.1*exp(-(j/.57)**2)+.28*exp(-(j/1.26)**2))
    # tympanum, raised annulus below the gland
    t=sqrt(((y+37.8)*.96)**2+((z-42.55)*1.13)**2)
    d+=smooth((x-25)/6)*(.57*exp(-(t/3.5)**4)-.39*exp(-((t-4.3)/.61)**2))
    # oblique nares
    d=inter(d,-ell(x,y,z,(10.6,-67,49.2),(3.3,1.26,.98),(.32,-.79,.61)),.42)
    return d
if __name__=='__main__':
    start=time.time()
    X=np.arange(0,77,h,dtype='f')[:,None,None];Y=np.arange(-76,75,h,dtype='f')[None,:,None];Z=np.arange(-6,75,h,dtype='f')[None,None,:]
    field=limbfield(X,Y,Z)
    for i in range(0,len(X),7):
        x=X[i:i+7];d=field[i:i+7]
        body=sculpt(x,Y,Z)
        k=1.6+7*smooth((-Y-6)/12)*smooth((39-x)/9)+4*smooth((x-21)/12)*smooth((Y-15)/20)
        d[:]=inter(union(d,body,k),-Z,.78)
    print('volume',time.time()-start,flush=True)
    field=gaussian_filter(field,.208/h)
    V,F,N,_=marching_cubes(field,0,allow_degenerate=False,gradient_direction='ascent')
    V*=h;V+=[0,-76,-6]
    keep=V[:,0]>.0001
    idx=np.arange(len(V));idx[keep]=np.arange(keep.sum())+len(V)
    V=np.concatenate((V,V[keep]*[-1,1,1])).astype('f')
    F=np.concatenate((F,idx[F[:,::-1]])).astype('i')
    def normal(V,F):
        t=V[F];n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0])
        if (n*t[:,0]).sum()<0:F[:]=F[:,::-1];n*=-1
        ns=np.stack([np.bincount(F.ravel(),weights=a.repeat(3),minlength=len(V)) for a in n.T],axis=1).astype('f')
        return ns/mx(np.linalg.norm(ns,axis=1,keepdims=True),1e-8)
    A=coo_matrix((np.ones(F.size,'f'),(F.ravel(),np.roll(F,1,1).ravel())),shape=(len(V),len(V))).tocsr()
    degree=mx(A.sum(axis=1).A,1)
    for f in [.5,.53,-.42,.51,-.47]:
        V+=f*((A@V)/degree-V)
    N=normal(V,F)
    print('mesh',len(V),V.min(0),V.max(0),time.time()-start,flush=True)
    np.savez(out/'base.npz',V=V,F=F,N=N)


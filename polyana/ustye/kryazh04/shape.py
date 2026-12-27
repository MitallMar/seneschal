"""One continuous skinned hide. Metre-space anatomical sections, muscle bundles and flexion folds."""
from body import *
from math import sqrt,sin,cos,exp,pi
from numba import njit,prange,set_num_threads
from scipy.interpolate import PchipInterpolator
from scipy import sparse
import fast_simplification as fs
import trimesh
from skimage.measure import marching_cubes
set_num_threads(min(7,os.cpu_count() or 2))

# Longitudinal stations. y, half width, brisket, ridge, cleft depth, cleft scale.
STATIONS=np.array([
    [-2.32,.006,.514,.518,.0,.35],
    [-2.20,.545,.482,.601,.006,.36],
    [-2.066,.896,.469,.778,.025,.40],
    [-1.992,1.016,.46,.95,.065,.445],
    [-1.887,1.085,.47,1.274,.137,.423],
    [-1.755,1.115,.49,1.586,.24,.452],
    [-1.622,1.175,.522,1.88,.41,.511],
    [-1.41,1.218,.548,2.090,.576,.532],
    [-1.16,1.21,.594,2.299,.636,.553],
    [-.94,1.152,.63,2.475,.723,.515],
    [-.761,1.131,.682,2.56,.705,.474],
    [-.581,1.066,.705,2.565,.669,.441],
    [-.383,.988,.743,2.473,.568,.398],
    [-.127,.864,.788,2.245,.268,.34],
    [.082,.786,.796,2.075,.118,.313],
    [.27,.747,.796,2.04,.057,.27],
    [.554,.719,.785,2.036,.009,.29],
    [.772,.738,.753,2.114,-.014,.23],
    [.931,.716,.776,2.114,-.02,.264],
    [1.124,.704,.8,2.11,-.016,.303],
    [1.264,.594,.935,1.998,-.02,.236],
    [1.375,.441,1.13,1.872,-.013,.191],
    [1.467,.243,1.297,1.737,-.013,.159],
    [1.503,.006,1.44,1.556,0,.19]])


@njit(inline="always")
def ease(x):
    t=min(1.,max(0.,x))
    return t*t*(3.-2.*t)


@njit(inline="always")
def blend(a,b,w):
    return min(a,b)-.25*max(w-abs(a-b),0.)**2/w


@njit(inline="always")
def capsule(x,y,z,ax,ay,az,bx,by,bz,r0,r1,bulk,wy=1.0,wz=1.0):
    x-=ax
    y=(y-ay)/wy
    z=(z-az)/wz
    dx=bx-ax
    dy=(by-ay)/wy
    dz=(bz-az)/wz
    t=min(1.,max(0.,(x*dx+y*dy+z*dz)/(dx*dx+dy*dy+dz*dz)))
    return sqrt((x-dx*t)**2+(y-dy*t)**2+(z-dz*t)**2)-(r0+(r1-r0)*ease(t)+bulk*4*t*(1-t))


@njit
def trunk(x,y,z,sections):
    side=1. if x>=0 else -1.
    X=abs(x)
    f=(y-STATIONS[0,0])*1000
    j=max(0,min(int(f),len(sections)-2))
    t=min(1.,max(0.,f-j))
    w,lo,hi,dip,span=sections[j]*(1.-t)+sections[j+1]*t
    if y<STATIONS[0,0] or y>STATIONS[-1,0]:
        return .25
    r=X/w
    v=exp(-(X/span)**2)
    # The shoulder crests actually descend into the back and the joint at the lip.
    hi-=v*dip
    hi+=.011*sin(9*y+side*2.7)*ease(r*2.)
    g=.5*(hi-lo)
    center=lo+g
    q=(z-center)/max(.002,g)
    if q<0.:
        dist=sqrt(r**2.23+q*q)-1.
    else:
        dist=sqrt(r**2.84+q*q)-1.
    return dist*max(.016,min(g,w))


@njit
def fore(x,y,z,side):
    # The broad root inserts high on the pectoral arch. The elbow, biceps and extensors
    # are not separate ellipsoids. A gentle ridge follows their own line of pull.
    bulge=side*.013
    upper=capsule(x,y,z,.807,-1.074,1.485,1.674,-1.055,1.123,.419,.319,.025,1.085,1.012)
    pec=capsule(x,y,z,.71,-1.286,1.57,1.489,-.924,1.291,.364,.326,.075,.975,1.02)
    upper=blend(upper,pec,.171)
    cap=capsule(x,y,z,.918,-.928,1.837,1.425,-.87,1.34,.274,.339,.019,1.08,1.08)
    upper=blend(upper,cap,.209)
    ridge=capsule(x,y,z,.953,-1.255,1.57,1.646,-.949,1.138,.244,.255,.059,1.0,1.04)
    upper=blend(upper,ridge,.099)
    lower=capsule(x,y,z,1.732,-1.037,1.127,1.555,-1.390,.329,.302,.23,.087,1.065,1.065)
    extens=capsule(x,y,z,1.836,-1.124,1.10,1.637,-1.398,.434,.218,.14,.098,1.15,1.)
    lower=blend(lower,extens,.128)
    wrist=capsule(x,y,z,1.70,-1.304,.79,1.57,-1.398,.306,.242,.206,.018,1.10,1.0)
    lower=blend(lower,wrist,.069)
    hand=capsule(x,y,z,1.578,-1.355,.249,1.609,-1.566,.176,.263,.304,.019,1.06,.705)
    hand=blend(hand,capsule(x,y,z,1.59,-1.44,.17,1.602,-1.58,.133,.309,.313,.009,.83,.47),.049)
    # Four splayed, flattened tips, attached webbing and a low outer dewclaw.
    for j in range(5):
        h=j-1.5
        yy=-1.944+.061*(h+.17)**2+.008*side*sin(4*h)
        xx=1.607+h*.203
        rad=.108+.011*cos(1.51*h)
        if j==4:
            xx=2.002
            yy=-1.568
            rad=.079
        toe=capsule(x,y,z,1.595+.136*h,-1.600,.176,xx,yy,.092,rad*1.10,rad,.013,.979,.932)
        hand=blend(hand,toe,.037 if j!=4 else .048)
    return upper,lower,hand


@njit
def hind(x,y,z):
    thigh=capsule(x,y,z,.432,.961,1.541,.776,.863,.91,.355,.245,.052,1.04,1.067)
    haunch=capsule(x,y,z,.504,1.142,1.549,.801,1.04,1.014,.324,.206,.045,.924,1.19)
    thigh=blend(thigh,haunch,.159)
    calf=capsule(x,y,z,.777,.874,.85,.57,1.419,.373,.191,.132,.066,1.,1.)
    calf=blend(calf,capsule(x,y,z,.825,.927,.82,.595,1.313,.417,.172,.12,.038),.08)
    h=capsule(x,y,z,.587,1.407,.368,.581,1.304,.139,.132,.197,.021,1.016,.819)
    for j in range(3):
        q=j-1
        h=blend(h,capsule(x,y,z,.577+.107*q,1.29,.121,.586+.147*q,1.103+.042*q*q,.068,
                           .089,.077,.006,1.045,.98),.035)
    return thigh,calf,h


@njit
def fields(sx,y,z,sections):
    x=abs(sx)
    main=trunk(sx,y,z,sections)
    tail=capsule(sx,y,z,.0,1.164,1.566,.074,1.634,1.616,.183,.043,.037)
    main=blend(main,tail,.112)
    a=b=c=d=e=f=10.
    if y<.21 and x>.16 and z<2.48:
        a,b,c=fore(x,y,z,1 if sx>=0 else -1)
    if y>-.078 and x<1.6 and z<2.25:
        d,e,f=hind(x,y,z)
    return main,tail,a,b,c,d,e,f


@njit
def exterior(f,z):
    main,tail,a,b,c,d,e,h=f
    front=blend(blend(a,b,.136),c,.139)
    rear=blend(blend(d,e,.129),h,.055)
    skin=blend(blend(main,front,.201),rear,.158)
    return -blend(-skin,z,.018)


@njit(parallel=True)
def populate(x,y,z,sections):
    buf=np.empty((len(x),len(y),len(z)),np.float32)
    for i in prange(len(x)):
        for j in range(len(y)):
            for k in range(len(z)):
                if (abs(x[i])>1.3 and y[j]>.06) or (abs(x[i])<.24 and z[k]<.37) or (abs(x[i])>1.37 and z[k]>2.14):
                    buf[i,j,k]=.18
                else:
                    buf[i,j,k]=exterior(fields(x[i],y[j],z[k],sections),z[k])
    return buf


@njit
def local_weights(v,sections):
    weights=np.zeros((len(v),9))
    for j in range(len(v)):
        x,y,z=v[j]
        main,tail,a,b,c,d,e,h=fields(x,y,z,sections)
        rear=blend(blend(d,e,.129),h,.055)
        front=blend(blend(a,b,.136),c,.083)
        f=ease(.5+(main-front)/.74)
        f+=(1-f)*ease((1.00-z)/.34)*ease((-y-.16)/.68) * ease((abs(x)-1.0)/.2)
        f*=ease((abs(x)-.65)/.614)
        g=ease((1.70-z+.48*(abs(x)-.57))/.94)
        g*=ease((abs(x)-.06)/.373)*ease((y-.03)/.574)
        g+=(1-g)*ease((.78-z)/.27)*ease(y/.62)*ease((abs(x)-.15)/.195)
        if f+g>1.:
            s=f+g
            f/=s
            g/=s
        # The entire contact patch belongs to a single foot.
        palm=ease((.53-z)/.286)
        mix=ease(.5+(a-b)/.49)
        weights[j,3]=f*(1-mix)*(1-palm)
        weights[j,4]=f*mix*(1-palm)
        weights[j,5]=f*palm
        paw=ease((.511-z)/.297)
        mix=ease((1.143-z)/.556)
        weights[j,6]=g*(1-mix)*(1-paw)
        weights[j,7]=g*mix*(1-paw)
        weights[j,8]=g*paw
        remaining=max(0,1-f-g)
        hip=ease((y+.275)/.755)
        wedge=ease((-y-.806)/.95)
        weights[j,0]=remaining*(1-hip)*(1-wedge)
        weights[j,1]=remaining*hip
        weights[j,2]=remaining*(1-hip)*wedge
    return weights


def bind(v,faces,sections,names):
    initial=local_weights(v,sections)
    matrix=np.zeros((len(v),len(names)))
    for i,n in enumerate(["chest","hips","wedge"]):
        matrix[:,names.index(n)]=initial[:,i]
    for side in ["L","R"]:
        sign=1 if side=="L" else -1
        for n in range(2):
            for i,stage in enumerate(["upper","lower","foot"]):
                matrix[:,names.index(stage+"."+side+str(n+1))]=initial[:,3+3*n+i]*(v[:,0]*sign>0.)
    tail=smooth((v[:,1]-1.317)/.23)*smooth((v[:,2]-1.41)/.22)*smooth((.39-np.abs(v[:,0]))/.24)
    matrix*=1-tail[:,None]
    matrix[:,names.index("tail")]=tail
    edges=np.vstack([faces[:,[0,1]],faces[:,[1,2]],faces[:,[2,0]]])
    lengths=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1)
    vals=np.maximum(.009,lengths)**-1.5
    L=sparse.csr_matrix((vals,edges.T),shape=(len(v),len(v)))
    L=L+L.T
    L=sparse.diags(1./np.asarray(L.sum(1)).ravel())@L
    current=matrix.copy()
    for _ in range(10):
        current=.04*matrix+.96*(L@current)
    current[v[:,2]<.173]=matrix[v[:,2]<.173]
    current[current<.0005]=0
    pick=np.argpartition(current,-4,axis=1)[:,:-4]
    np.put_along_axis(current,pick,0,axis=1)
    require(current.sum(1).min()>.7,"unbound")
    return current/current.sum(1,keepdims=True)


def hide(spacing=.019, count=44000, names=()):
    sections=PchipInterpolator(STATIONS[:,0],STATIONS[:,1:])(np.linspace(-2.32,1.503,3824))
    # Keep z=0 between samples so the floor does not generate degenerate triangles.
    base=np.array([-2.305,-2.445,-.5125*spacing])
    grid=[np.arange(a,b,spacing) for a,b in zip(base,[2.32,1.826,2.699])]
    buf=populate(*grid,sections)
    pts,idx,normals,_=marching_cubes(buf,0,spacing=(spacing,)*3,allow_degenerate=False,gradient_direction='ascent')
    pts=pts.astype(float)+base
    tri=trimesh.Trimesh(pts,idx,process=False)
    require(tri.is_watertight and tri.euler_number==2, f"hide connectivity {tri.is_watertight} {tri.euler_number}")
    if tri.volume<0:
        tri.invert()
    # Relax sampling seams before sculpting. Keep the sole flat.
    mask=pts[:,2]<.0001
    L=trimesh.smoothing.laplacian_calculation(tri,equal_weight=True)
    for c in [.45,-.43,.45,-.43,.27]:
        tri.vertices+=c*(L@tri.vertices-tri.vertices)
    tri.vertices[mask,2]=0.
    tri.vertices[:,2]=np.maximum(0,tri.vertices[:,2])
    if len(idx)>count:
        p,f=fs.simplify(np.asarray(tri.vertices).copy(),np.asarray(tri.faces,dtype=np.int32).copy(),
                        target_count=count,agg=5.)
    else:
        p,f=tri.vertices.copy(),tri.faces.copy()
    p[p[:,2]<.002,2]=0.
    tri=trimesh.Trimesh(p,f,process=False)
    require(tri.is_watertight and tri.euler_number==2 and tri.is_winding_consistent,"decimation topology")
    return p,f,bind(p,f,sections,names)

"""M6-2. Distances in metres, origin in the fixed socket. Clock in 60 Hz ticks."""
import numpy as np
from numpy import pi, sin, cos, exp

FPS=60
END=270
D=np.array([1.,0.,-1.])/2**.5
U=np.array([1.,0.,1.])/2**.5
V=np.array([0.,-1.,0.])
RIM=.128
L0=.393
L1=.458
L2=.276
def smooth(t):return t*t*(3-2*t)
def sstep(t):return smooth(np.clip(t,0.,1.))
def ramp(f,a,b):return float(sstep((f-a)/(b-a)))
def ease(f):
    breath=.155*np.sin(np.pi*np.clip(f/76,0,1))**2
    inhale=ramp(f,76,138)
    jet=ramp(f,153,168)
    recover=ramp(f,186,252)
    return breath+inhale*(1-jet),jet*(1-recover)
def face_list(n,m):
    # m rings, a pole, a socket lid. Circumferential then longitudinal.
    quads=[(i*n+j,i*n+(j+1)%n,(i+1)*n+(j+1)%n,(i+1)*n+j)
           for i in range(m-1) for j in range(n)]
    q=(m-1)*n
    return (quads+[(q+j,q+(j+1)%n,n*m) for j in range(n)]
            +[((j+1)%n,j,n*m+1) for j in range(n)])
def tris(fs):
    return np.array([(f[0],f[k],f[k+1]) for f in fs for k in range(1,len(f)-1)])
def metrics(x,tri):
    a,b,c=x[tri].transpose(1,0,2)
    cr=np.cross(b-a,c-a)
    return dict(extent=float(np.max(x@D)),width=float(np.ptp(x@U)),
        depth=float(np.ptp(x@V)),volume=float(np.einsum('ij,ij->',a,cr)/6),
        area=float(np.linalg.norm(cr,axis=1).sum()*.5))
def surface(n,m,fill=0.,fold=0.,puff=0.):
    # Coordinates of the neutral sheet, plus sculpted deltas in material space.
    t=np.arange(m)[:,None]/m
    a=2*pi*np.arange(n)[None,:]/n
    length=L0+(L1-L0)*fill+(L2-L0)*fold
    radius=.202+.030*fill-.039*fold
    start=np.arcsin(RIM/radius)
    u=start+(pi-start)*t
    l=(cos(start)-cos(u))/(1+cos(start))
    wave=a+.23*t+.037*sin(3*a+1.4*t)+.06*sin(2*a-3*t)
    ridges=cos(7*wave-.72)+.32*cos(4*wave+1.5)+.22*cos(10*wave+.2)
    ridge=(ridges-.21*cos(14*wave-1.44))
    root=sstep(t/.14)
    fade=root*sstep((1-t)/.32)
    basal=(.004+.005*exp(-((t-.18)/.21)**2))*(1-.80*fill)
    amp=basal+fold*(.016+.011*exp(-((t-.65)/.25)**2))+.012*puff
    rough=.0014*cos(16*wave+2*t)+.001*cos(12*a-t*10)+.00065*sin(17*a+5*t)
    # Gather towards the lip. Fade transversal folds before the pole.
    rad=radius*sin(u)+fade*(amp*ridge+rough*(1-.65*fill)+
         .003*sin(2*a-t*5)+.003*cos(a+2*t)+.0023*cos(3*a+t*3))
    axial=l*length+fade*fold*(.0075*ridge+.007*sin(4*wave+1.4))
    axial+=fade*fold*.007*cos(6*pi*t+sin(4*a))
    # Rounded lip of the folded material. No contribution on the neutral solver input.
    axial+=fold*(.007*ridge+.004*cos(4*wave))*sstep((t-.35)/.4)*sstep((1-t)/.25)
    axial+=fold*fade*.005*sin(3*a+9*t)
    rad+=fold*fade*(.004*cos(9*a-2*t)+.0065*sin(5*pi*t+3*a))
    # Short gathering ridges die out before the rounded free end.
    rad-=fold*fade*.46*amp*ridge*sstep((t-.50)/.25)
    rad+=fold*fade*(.008*cos(6*a-2*t+.45)+.008*cos(4*pi*t+sin(7*a+.5)))
    axial-=fold*fade*.003*ridge
    down=.014*(1-.5*fill)*sin(pi*t)**2
    surf=(axial[...,None]*D+(rad*cos(a)*(1-.03*root)-down)[...,None]*U+
        (rad*sin(a)*(1-.075*root))[...,None]*V)
    return np.vstack([surf.reshape(-1,3),length*D,-.026*D])
def as_mesh(name,points,faces):
    import bpy
    me=bpy.data.meshes.new(name)
    me.from_pydata(points.tolist(),[],faces)
    me.update()
    ob=bpy.data.objects.new(name,me)
    bpy.context.collection.objects.link(ob)
    me.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    return ob
def shapes(n,m):
    return [surface(n,m),surface(n,m,fill=1),surface(n,m,fold=.52,puff=.52),surface(n,m,fold=1)]
def mix_at(f):
    a,b=ease(f)
    mid=min(b/.52,(1-b)/.48)
    return (a,mid,max(0.,(b-.52)/.48))
def manual(n,m):
    rest,*ks=shapes(n,m)
    return np.array([rest+sum((x-rest)*w for x,w in zip(ks,mix_at(f))) for f in range(END+1)],dtype='f')
def verts(me):
    xyz=np.zeros((len(me.vertices),3),np.float32)
    me.vertices.foreach_get("co",xyz.ravel())
    return xyz
def setkeys(settings,field,points):
    for frame,val in points:
        setattr(settings,field,val)
        settings.keyframe_insert(data_path=field,frame=frame)
def anime_linear(id):
    if id.animation_data:
        action=id.animation_data.action
        for layer in action.layers:
            for strip in layer.strips:
                for bag in strip.channelbags:
                    for curve in bag.fcurves:
                        for k in curve.keyframe_points:k.interpolation='LINEAR'

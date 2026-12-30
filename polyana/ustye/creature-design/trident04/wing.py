"""One side of Trident02. Distances in mm, glTF axes. X+ is the animal's left."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
from shell import PIVOT,ROOT,BASE,k

RATE=60
LENGTHS={'Stow':72,'Deploy':48}
ARM=56.
SEG=10
ARC=9.6
OPEN=71.
# name, start (relative to wrist), lengths, half-width, open/closed yaw, bend and elevation
DESIGN=[
 ('Long',(0,14,-12),244,216,21,22,91,178,15),
 ('Mid',(0,0,0),218,143,17,1,87,177,6),
 ('Short',(0,-14,12),199,0,14,-19,82,0,-1),
]

def smooth(t,lo,hi):
    a=np.clip((t-lo)/(hi-lo),0.,1.)
    return (3.-2.*a)*a*a


def profile(s):
    def go(a,b):return smooth(s,a,b)
    yaw=42.+48*go(.548,.800)
    gather=.27*go(.025,.25)+.73*go(.56,.795)
    return dict(lid=OPEN*(1-go(.822,1)),yaw=yaw,gather=gather,
                up=1-go(0,.19),Long=go(.33,.534),Mid=go(.204,.410),Short=s*0)


def skeleton():
    nodes={'Chest':(None,np.zeros(3)),'Cover.L':('Chest',PIVOT),'Arm.L':('Chest',ROOT)}
    wrist=ROOT+[ARM,0,0]
    nodes['Wrist.L']=('Arm.L',wrist)
    for name,o,a,b,*_ in DESIGN:
        origin=wrist+o
        root=name+'.L'
        nodes[root]=('Wrist.L',origin)
        if b:
            for i in range(SEG+1):
                prev=root if i==0 else f'{name}_B{i-1:02}.L'
                nodes[f'{name}_B{i:02}.L']=(prev,origin+[a+ARC*(i/SEG-.5),0,0])
    return nodes


NODES=skeleton()
NAMES=list(NODES)
CENTRE=np.array([p for _,p in NODES.values()])
PARENT=[NAMES.index(n) if n else -1 for n,_ in NODES.values()]
OFF=CENTRE-CENTRE[np.maximum(PARENT,0)]
BIND=np.broadcast_to(np.eye(4),(len(NODES),4,4)).copy()
BIND[:,:3,3]=-CENTRE


def pose(s,angle=OPEN,early=False):
    s=np.atleast_1d(s)
    p=profile(s)
    local={j:np.broadcast_to(np.eye(3),(len(s),3,3)) for j in NAMES}
    local['Cover.L']=k.X(angle*(1-smooth(s,.45,.69)) if early else p['lid']*angle/OPEN)
    local['Arm.L']=k.Y(p['yaw'])
    for name,o,a,b,w,f,r,bend,up in DESIGN:
        guide=6+20*smooth(s,.012,.192)+64*smooth(s,.548,.800)
        local[name+'.L']=k.Y(guide-p['yaw']+(f-6)*(1-p['gather'])+(r-90)*p['gather']) @ k.Z(up*p['up'])
        if b:
            for i in range(SEG+1):
                local[f'{name}_B{i:02}.L']=k.Z(bend*p[name]/SEG*(.5 if i in (0,SEG) else 1))
    return np.stack([local[j] for j in NAMES],axis=1)


def forward(r):
    w=np.broadcast_to(np.eye(4),r.shape[:2]+(4,4)).copy()
    w[:,:,:3,:3]=r
    w[:,:,:3,3]=OFF
    for j,parent in enumerate(PARENT):
        if parent>=0:w[:,j]=w[:,parent]@w[:,j]
    return w


def clip(name):
    t=np.arange(LENGTHS[name]+1)/RATE
    s=t/t[-1]
    return t,pose(s if name=='Stow' else 1-s)


def progress(name,t):
    t=np.asarray(t)*RATE/LENGTHS[name]
    return t if name=='Stow' else 1-t


class Part:
    def __init__(self,name,pts,faces,joint,color,normal=None,uv=None,tangent=None,material=1):
        self.name=name
        self.x=x=np.asarray(pts,float)
        self.f=f=np.asarray(faces,int)
        if normal is None:
            v,e,u=x[f].transpose(1,0,2)
            fn=np.cross(e-v,u-v)
            sign=1 if np.sum(fn*v)>0 else -1
            if sign<0:self.f=f[:,::-1]
            normal=np.zeros_like(x)
            for q in f.T:np.add.at(normal,q,fn*sign)
            normal=normal/np.maximum(np.linalg.norm(normal,axis=1)[:,None],1.e-12)
        self.n=normal
        if isinstance(joint,str):joint=[joint]*len(pts)
        self.j=np.array([NAMES.index(bone) for bone in joint])
        self.color=np.broadcast_to(color,x.shape).copy()
        self.uv,self.tangent,self.mat=uv,tangent,material

    def points(self,world):
        m=(world@BIND)[:,self.j,:3]
        return k.act(m[:,:,:,:3],self.x)+m[:,:,:,3]


def paint(h):
    return (np.array([int(h[i:i+2],16) for i in [0,2,4]],float)/255.)**2.2

BARK=paint('2a2630')
AMBER=paint('e88929')
GOLD=paint('ffd375')
EDGE=paint('604332')
PLATE=paint('374455')


def loft(name,m,n,func,material=1):
    p,c,j,f=[],[],[],[]
    for i in range(m):
        for l in range(n):
            pos,tint,bone=func(i,l*np.pi*2/n)
            p.append(pos);c.append(tint);j.append(bone)
    for i in range(m-1):
        for l in range(n):
            a=i*n+l;b=i*n+(l+1)%n
            f.extend([(a,b,b+n),(a,b+n,a+n)])
    for side in [0,m-1]:
        a=side*n
        centre=len(p)
        p.append(np.mean(p[a:a+n],axis=0))
        c.append(np.mean(c[a:a+n],axis=0))
        j.append(j[a])
        for l in range(n):
            b=a+l;d=a+(l+1)%n
            f.append((centre,b,d) if side else (centre,d,b))
    return Part(name,p,f,j,c,material=material)


def wing(spec):
    name,o,a,b,w,_,_,_,_=spec
    base=NODES[name+'.L'][1]
    if b:
        xs=np.r_[np.linspace(0,a-ARC/2,44,endpoint=False),a+np.linspace(-ARC/2,ARC/2,SEG+1),
                 np.linspace(a+ARC/2,a+b,41)[1:]]
    else:xs=np.linspace(0,a,55)
    # A finite fold band, not two disconnected rigid planes. Its centreline is
    # a chain of equal-length links; the fold is distributed over their joints.
    def ring(i,q):
        d=xs[i];u=d/(a+b)
        bone=name+'.L' if not b or i<44 else f'{name}_B{min(i-44,SEG):02}.L'
        y,z=np.sin(q),np.cos(q)
        f=(z+1)/2
        span=np.sin(np.pi*u**1.53)**.91
        size=(1-u)**5*4.8 + (w*span)*(.31+.69*smooth(u,.12,.43))+.33
        root=1-smooth(u,.04,.30)
        stop=1-smooth(u,.9,1.)
        strong=np.exp(-((f-.93)/.058)**2)
        band=smooth(abs(d-a),ARC*.52,ARC*2.7) if b else 1.
        thick=(.68+strong*1.72+.35*np.sin(3*np.pi*f)**2)*(.75+.25*band)
        thick=thick*(1-root)+root*4.5
        arch=span*band*1.12*(1.-z*z)
        # Round the closing ring. The pronounced spar in the penultimate
        # section cannot be capped by a triangle fan through a concave rim.
        taper=.24+.76*stop
        thick=1+(thick-1)*smooth(1.-u,0.,.04)
        dz=5.0*np.sin(u*np.pi)*np.sin(2.7*u+.85)
        pos=base+[d,arch+y*thick*taper,dz+size*z]
        vein=np.exp(-((f-.24-.33*u)/.040)**2)+.6*np.exp(-((f-.55-.19*u)/.038)**2)
        glow=.15+.19*f+.10*np.cos(18*f+3*u)+.12*np.sin(32*u+f*10)
        cells=(.5+.5*np.cos(65*u+f*7.1))*(.5+.5*np.sin(18*u-11*f))
        blade=k.mix(AMBER,GOLD,glow)*(.76+.16*np.sin(q)+.19*cells)
        blade*=1-.45*vein-.19*(.5+.5*np.sin(44*u+10*f))**6
        rim=max(smooth(f,.817,.91),.86*(1-smooth(f,0,.052)),.46*(1-band))
        dark=k.mix(BARK,PLATE,.82*strong+.11*np.sin(8*u))
        pigment=k.mix(blade,dark,max(rim,root))
        pigment=k.mix(pigment,EDGE,.22*(1-band))
        return pos,np.clip(pigment,0,1),bone
    return loft(name,len(xs),40,ring,2)


def tube(name,start,end,radii,bone,c1=PLATE,c2=BARK,n=18):
    d=np.subtract(end,start)
    axis=d/np.linalg.norm(d)
    norm=np.eye(3)[np.argmin(abs(axis))]
    a=k.unit(np.cross(axis,norm))
    b=np.cross(axis,a)
    def ring(i,q):
        step,rad=radii[i]
        p=start+step*d+rad*(a*np.cos(q)+b*np.sin(q))
        color=k.mix(c1,c2,.48-.32*np.cos(q)+.15*np.cos(step*16.))
        return p,color,bone
    return loft(name,len(radii),n,ring)


def ball(name,centre,rad,bone,c1=PLATE,c2=BARK):
    def ring(i,q):
        a=(.014+i/12*.972)*np.pi
        p=centre+np.array(rad)*[np.sin(a)*np.sin(q),np.cos(a),np.sin(a)*np.cos(q)]
        return p,k.mix(c1,c2,.5-.42*np.cos(a)),bone
    return loft(name,13,22,ring)


def organs():
    wrist=ROOT+np.array([ARM,0,0])
    return [
     ball('Seat1',PIVOT+[-13,-3,5],[6.5,8,7],'Chest',EDGE),
     ball('Seat2',PIVOT+[13,-3,5],[6.5,8,7],'Chest',EDGE),
     tube('Socket',ROOT-[0,32,0],ROOT,[(0,16),(.38,17),(.69,14),(.95,12),(1,10)],'Chest'),
     ball('Rotor',ROOT,[13,12,12],'Arm.L',EDGE),
     tube('Arm',ROOT,wrist,[(0,8),(.23,12),(.42,9),(.73,7),(.95,10),(1,11)],'Arm.L'),
     ball('Wrist',wrist,[11,11,11],'Wrist.L'),
     tube('Fork',wrist+[0,-15,13],wrist+[0,15,-13],[(0,4),(.13,7.3),(.46,8),(.85,7),(1,4)],'Wrist.L',EDGE,PLATE),
     tube('CapPin',PIVOT-[18,0,0],PIVOT+[18,0,0],[(0,2),(.07,5),(.15,5.6),(.5,5),(.94,5.5),(1,2)],'Chest',EDGE),
     tube('CapKnuckle',PIVOT-[8,0,0],PIVOT+[8,0,0],[(0,5),(.1,6),(.45,6.6),(.91,6.4),(1,5)],'Cover.L',PLATE,EDGE),
     *[wing(spec) for spec in DESIGN]]

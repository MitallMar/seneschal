"""One continuous snare, in metres. +Z up, front towards -Y. No external root motion."""
from math import pi
import numpy as np

L = 3.20
N = 64
STEP = L / N
H = .203
PAD = np.array([.56, -.325, .088])
SHAFT = .082
RATE = 60
CLIPS = {'M5_Cinch': 300, 'M5_Wait': 168}
BANDS = np.array([.176,.384,.592,.805,1.016,1.228,1.443,1.66,1.87,2.079,2.29,2.50,2.707,2.916,3.073])

def smooth(a):
    x = np.clip(a,0.,1.)
    return (3.-2.*x)*x*x

def keys(t,*points):
    for (a,v),(b,w) in zip(points,points[1:]):
        if t<=b:
            return v+(w-v)*float(smooth((t-a)/(b-a)))
    return points[-1][1]

def unit(v):
    return v / np.maximum(1e-12,np.linalg.norm(v,axis=-1,keepdims=True))

def stance(clip, t):
    if clip=='M5_Wait':
        k=.5-.5*np.cos(t*2*pi)
        return (.476+.007*k, 0., .023*k, .065*k)
    # Let the body uncoil before the catch. Lift the neck before tightening the body.
    R=keys(t,(0,.476),(.14,.525),(.205,.525),(.485,.1416),(.62,.1416),(.93,.476),(1,.476))
    lift=keys(t,(0,0),(.227,0),(.416,1),(.704,1),(.88,0))
    head=keys(t,(0,0),(.19,.035),(.34,.085),(.49,.02),(.58,.065),(.68,.082),(.94,0))
    gape=keys(t,(0,0),(.19,.24),(.48,.07),(.53,-.026),(.59,.105),(.76,.19),(.95,0))
    return R,lift,head,gape

def radius(s):
    return .051+.011*(1.-smooth((s-.05)/.264))+.012*smooth((s-2.835)/.32)-.014*(1.-smooth(s/.099))-.019*smooth((s-3.156)/.044)

def dimensions(s):
    # Belly below axis, lateral envelope and crown above axis.
    u=np.asarray(s)
    r=radius(u)
    d=np.min(abs(u[...,None]-BANDS),axis=-1)
    bump=.0085*smooth((.026-d)/.012)
    return r*.89, r+bump, r*1.03+bump

def path(R,lift,head):
    # A C1 approach, tangent to the front section of a stadium curve.
    a=PAD; b=a+np.array([-.150,.018,0])
    d=np.array([H,-R,.04575+.135*lift])
    c=d+np.array([.155,0.,-.008*lift])
    u=np.linspace(0,1,160,endpoint=False)[:,None]; v=1-u
    lead=v**3*a+3*v**2*u*b+3*v*u**2*c+u**3*d
    dist=np.linalg.norm(np.diff(np.vstack([lead,d]),axis=0),axis=1).sum()
    q=np.linspace(0,L+.03-dist,1450)
    side=2*H; bend=pi*R; half=side+bend
    g=q%half
    sign=1.-2.*(np.floor(q/half)%2.)
    theta=(g-side)/R
    x=np.where(g<=side,H-g,-H-R*np.sin(theta))*sign
    y=np.where(g<=side,-R,-R*np.cos(theta))*sign
    # After one turn leave the front on a tangent and carry the neck away from the prey.
    free=np.maximum(0.,q-2*half-H)
    bend_out=.555
    x=np.where(free>0.,-bend_out*np.sin(free/bend_out),x)
    y=np.where(free>0.,-R-bend_out*(1-np.cos(free/bend_out)),y)
    # Keep the far arc down while the near half lifts over the toes. The neck goes first.
    contact=smooth((.27-R)/.121)
    support=1.-(1.-contact)*smooth((q-.47)/.405)*(1.-smooth((q-1.11)/.66))
    z=.04575+support*lift*(.135+.098*q+.008*np.sin(3*q))
    z+=.00115*smooth(lift/.36)*(1.-contact)*smooth(q/.25)
    z+=(.201*(1-lift)+head)*smooth((q+dist-2.56)/.64)
    line=np.vstack((lead,np.column_stack((x,y,z))))
    # Sample by chord so every skeletal link, including the tightest elbow, stays 50 mm.
    points=[a]
    j=1
    for _ in range(N):
        p=points[-1]
        while j<len(line) and np.dot(line[j]-p,line[j]-p)<STEP**2:
            j+=1
        if j==len(line):
            raise ValueError('curve too short')
        v=line[j]-line[j-1];o=line[j-1]-p
        prod=np.dot(v,o);vv=np.dot(v,v)
        t=(np.sqrt(prod**2+vv*(STEP**2-np.dot(o,o)))-prod)/vv
        points.append(line[j-1]+v*t)
    return np.array(points)

def pose(clip,t):
    R,lift,head,gape=stance(clip,t)
    p=path(R,lift,head)
    f=unit(np.gradient(p,axis=0))
    # Local X across the back, Y along the chain, Z dorsal.
    x=unit(np.cross(f,[0.,0.,1.]))
    z=unit(np.cross(x,f))
    # Start with a fixed tail interface. Slight roll in the raised neck.
    x[0]=unit(np.array([.018,.15,0.]))
    f[0]=unit(np.array([-.15,.018,0.]))
    z[0]=[0.,0.,1.]
    s=np.linspace(0,L,N+1)
    twist=(.18+.05*lift)*smooth((s-2.70)/.50)
    xx=x*np.cos(twist[:,None])+z*np.sin(twist[:,None])
    zz=unit(np.cross(xx,f))
    return p,np.stack((xx,f,zz),axis=-1),gape

def preview():
    import json
    for clip,count in CLIPS.items():
        worst={}; records=[]
        for i in range(count+1):
            t=i/count;p,M,_=pose(clip,t)
            d=np.linalg.norm(np.diff(p,axis=0),axis=1)
            lo,rs,hi=dimensions(np.arange(N+1)*STEP)
            rs=np.maximum(rs,hi)
            pair=np.linalg.norm(p[:,None]-p[None,:],axis=-1)-rs[:,None]-rs[None,:]
            pair[np.abs(np.arange(N+1)[:,None]-np.arange(N+1))<5]=100.
            ij=np.unravel_index(pair.argmin(),pair.shape)
            legs=np.linalg.norm(p[:,None,:2]-np.array([[H,0],[-H,0]])[None,:,:],axis=-1)-rs[:,None]-SHAFT
            floor=p[:,2]-lo
            vals=dict(separation=(float(pair.min()),list(map(int,ij))),floor=(float(floor.min()),int(floor.argmin())),
                      legs=(float(legs.min()),int(legs.min(axis=1).argmin())),
                      link=(-float(abs(d-STEP).max()),0),
                      turn=(-float(np.rad2deg(np.arccos(np.clip(np.sum(np.diff(p,axis=0)[1:]*np.diff(p,axis=0)[:-1],axis=1).min()/STEP**2,-1,1)))),0))
            for k,(v,j) in vals.items():
                if k not in worst or v<worst[k][0]:worst[k]=[round(v,7),i,j]
            if i%30==0:
                records.append([i,*np.round(p[-1],3).tolist(),round(float(legs.min()),4),round(float(pair.min()),4)])
        print(clip,json.dumps(worst),records)
def tusk(u,side,gape):
    u=np.asarray(u)
    # Plane of a horn is inclined forward and down. Its base can pivot independently.
    x=.045*(1-u)+.009*u+.102*np.sin(pi*u)**.91
    y=.242*(u-.14*np.sin(2*pi*u)/pi)
    z=-.121*u+.009*np.sin(2*pi*u)
    co=np.stack((side*(x-.045),y,z),axis=-1)
    ca,sa=np.cos(gape),np.sin(gape)
    rot=np.array([[ca,side*sa,0],[-side*sa,ca,0],[0,0,1.]])
    return co@rot.T+[side*.045,.035,0]

def tusk_r(u):
    return .035*(1-u**1.83)+.003*np.cos(u*2*pi)*(1-u)+.00085

if __name__=='__main__':preview()

"""Centimetres, 60 Hz. Original 136 bones, three reference poses, no surface simulation."""
import math,json,sys
from pathlib import Path
import numpy as np
from math import sin,cos,pi,radians,sqrt
from scipy.interpolate import PchipInterpolator
from functools import lru_cache
V=np.array
def load(folder):
    global ref,wires,R,Q,F,names,rest,rows,lengths
    ref=json.loads((folder/'Measured.json').read_text('utf8'))
    wires=ref['wires']
    rest=ref['pose'][0]['bones']
    names=list(rest)
    R,Q,F=[{n:V(b[:2]) for n,b in f['bones'].items()}for f in ref['pose']]
    lengths={n:np.linalg.norm(b[1]-b[0]) for n,b in R.items()}
    rows=[V([b['A.Axis1'][0]]+[b['A.Axis'+str(i)][1] for i in range(1,9)]) for b in [R,Q,F]]
def unit(v):
    return v/max(1e-10,sqrt(v@v))
def mix(a,b,u):return a+(b-a)*u
def step(a,b,t):
    t=min(1.,max(0.,(t-a)/(b-a)))
    return t*t*(3-2*t)
@lru_cache(None)
def spline(points):
    d=V(points);return PchipInterpolator(d[:,0],d[:,1:],axis=0)
def key(t,*pts):
    return spline(pts)(max(pts[0][0],min(pts[-1][0],t)))
def chain(points,L):
    # FABRIK keeps the endpoints tied to the stone and to the captured chest.
    x=points.copy();A=x[0].copy();B=x[-1].copy()
    for _ in range(95):
        x[-1]=B
        for i in range(len(x)-2,-1,-1):x[i]=x[i+1]+unit(x[i]-x[i+1])*L[i]
        x[0]=A
        for i in range(len(x)-1):x[i+1]=x[i]+unit(x[i+1]-x[i])*L[i]
        if (x[-1]-B)@(x[-1]-B)<1.e-11:break
    return x
def roll(t):
    angle=radians(key(t,(3.39,0),(3.57,8),(3.85,34),(4.1,55),(4.35,67))[0])
    return 3.32*V([sin(angle),0,1-cos(angle)])*(1-step(4.09,4.35,t))
def arm(t):
    r,q,f=rows
    L=np.linalg.norm(np.diff(r,axis=0),axis=1)
    if t<1.96:
        u=step(1.40,1.96,t); prep=step(1.07,1.36,t)*(1-step(1.38,1.72,t))
        pts=mix(r,q,u)
        pts[:,2]+=V([0,0,.2,.9,.6,.35,.15,.1,.04])*prep
        bulge=sin(pi*u)
        pts[:,2]+=bulge*V([0,0,0,0,.5,1.4,2.1,2.5,2])
        pts[:,1]+=bulge*V([0,0,0,.6,1.2,2.4,3.8,4,4])
        p=chain(pts[:8],L[:7]);v=unit(pts[8]-pts[7])
    else:
        pts=q.copy()
        prog=step(1.96,2.34,t)
        pts[7]=key(t,(1.96,*q[7]),(2.07,27.28,5.05,3.20),(2.28,26.99,4.75,5.67),
            (2.43,26.76,4.75,6.12),(2.78,22.95,4.75,7.9),(2.98,21.7,4.75,7.7),
            (3.40,13.3,4.75,8.35),(3.68,8.25,4.75,7.55),(3.95,4.0,4.75,6.7),
            (4.12,2.5,5.4,6.7),(4.33,2.65,7.8,9.3))
        # Roll the wrist around the thorax as the forequarters tip into the throat.
        pts[7]+=roll(t)
        pts[1]+=key(t,(1.96,0,0,0),(2.5,-.4,.2,.1),(3.6,-1.7,.3,.2),(4.33,-2.,.4,.3))
        for i,control in enumerate([
            [(2.34,11.4,8.4,.5),(3.,10,9,1.3),(3.65,7.8,9,1.8),(4.33,6.7,8.8,1.7)],
            [(2.34,15,9.4,3.2),(3.,12,11,4.3),(3.65,8.5,11.3,5.1),(4.33,7.,10.4,5.8)],
            [(2.34,18.9,10.1,4.95),(3.,14.7,12.,7.4),(3.65,10.,12.5,8.8),(4.33,7.9,12.3,9.2)],
            [(2.34,22.6,9.3,5.4),(3.,18,10.1,8.45),(3.65,12.,9.85,10.3),(4.33,6.,11.4,12.)],
            [(2.34,25.25,7.15,5.4),(3.,20.2,7.5,8.4),(3.65,10.1,7.05,8.9),(4.33,3.,10.,11.)]],2):
            pts[i]=key(t,(1.96,*q[i]),*control)
        p=chain(pts[:8],L[:7])
        v=unit(key(t,(1.96,*unit(q[8]-q[7])),(2.21,.56,-.30,.76),(2.5,.4,-.33,.88),
            (3.63,.43,-.33,.88),(4.,.78,-.32,.56),(4.33,.3,-.5,.79)))
    return np.vstack([p,p[7]+v*L[7]])
def direction(b,k):return unit(b[k][1]-b[k][0])
def pose(t):
    p=arm(t);bones={'Base':R['Base']}
    cast=step(1.40,1.96,t);clutch=step(1.96,2.25,t)
    for j,c in enumerate('ABCDE'):
        s=1 if c=='A' else -1
        ac=c in 'AE'
        pref=c+'.'
        m=pref+'Mouth'
        b=R[m][0]
        bones[m]=V([b,b+lengths[m]*unit(mix(direction(R,m),direction(F,m),step(2.41,3.44,t)))])
        stop=step(4.29,4.98,t) if ac else step(3.55+.10*abs(j-2),4.8+.06*abs(j-2),t)
        x=R[pref+'Axis1'][0]
        for i in range(1,9):
            name=pref+'Axis'+str(i)
            if ac:
                v=unit(p[i]-p[i-1])*V([1,s,1])
                v=unit(mix(v,direction(F,name),stop))
            else:
                u=step(3.46+.085*abs(j-2)+.026*i,4.57+.065*abs(j-2)+.034*i,t)
                radial=unit(R[name][0]*V([1.,1.,0.]))
                start=direction(R,name)
                a=math.atan2(start[2],start@radial)
                # The belly of the fold opens outwards before it rises.
                finish=radians([0,80,80,85,106,120,136,153,167][i])
                angle=mix(a,finish,u)
                v=cos(angle)*radial+V([0,0,sin(angle)])
            z=x+v*lengths[name];bones[name]=V([x,z]);x=z
        for side in ['L','R']:
            inner=(side=='R')==(s==1)
            for i in range(2,8):
                pt=bones[pref+'Axis'+str(i)][1]
                for end in (['Pad'] if i<5 else ['Pad','Edge']):
                    n=pref+side+str(i)+'.'+end
                    v=direction(R,n)
                    if ac:
                        v=unit(mix(v,direction(Q,n),cast))
                        if inner and i==7:
                            theta=radians(-34 if end=='Pad' else -9)
                            v=unit(mix(v,V([0,-s*cos(theta),sin(theta)]),clutch))
                        if inner and i==6:
                            theta=radians(-36 if end=='Pad' else -19)
                            v=unit(mix(v,V([-.46,-s*cos(theta),sin(theta)]),clutch))
                        if inner and i==6:
                            yaw=step(3.20,3.8,t)
                            v=unit(mix(v,V([-.39,-s*.44,-.805]),yaw))
                        if inner and i<=5:
                            yaw=radians([0,0,39,43,43,51][i])
                            pitch=radians([0,0,22,25,18,-7][i])
                            v=unit(mix(v,V([-sin(yaw)*cos(pitch),-s*cos(yaw)*cos(pitch),sin(pitch)]),step(2.13,3.57,t)))
                        if not inner:
                            a=radians([0,0,8,14,22,38,53,60][i]+(23 if end=='Edge' else 0))
                            v=unit(mix(v,V([.12,s*cos(a),sin(a)]),clutch))
                        if inner and i>=5:
                            tmp=V([.19,-s*.21,-.96])
                            w=step(3.954 if i==7 else 3.72,4.18,t)
                            v=unit(mix(v,tmp,w))
                            v=unit(mix(v,V([.6,-s*.53,-.42]),step(4.17,4.38,t)))
                    v=unit(mix(v,direction(F,n),stop))
                    u=pt+v*lengths[n];bones[n]=V([pt,u]);pt=u
    return bones
def grip(b):
    h=b['A.R7.Edge'][1]
    return V([h[0],0.,h[2]+sqrt(max(0,3.5**2-h[1]**2))])
def torso(t,b):
    v=grip(b)-roll(t)
    if t<1.96:
        cx=float(key(t,(0,41),(.31,36),(.65,31),(1.,27.52),(1.24,27.10),(1.96,27.10))[0])
        z=5.5+.29*sin(t*4*pi+.3)**2*(1-step(.90,1.21,t))+.18*sin(12*t)*(1-step(1.25,1.5,t))
        return V([cx,0.,z])
    if t<3.96:return V([v[0],0,max(v[2],5.5)])
    return key(t,(3.96,3.88,0,8.51),(4.15,2.45,0,7.27),(4.34,.9,0,4.58),(4.59,.18,0,1.6),(4.94,0,0,-1.7),(5.24,0,0,-2.36))
def gap(a):
    x,y,z=a.T
    r=np.hypot(x,y)
    q=.5-.5*np.cos(5*(np.arctan2(y,x)-pi/5))
    r*=1+.255*q**2*np.clip((r-8)/8,0,1)
    return z-np.interp(r,*np.array(ref['floor']).T)
def check():
    worst=(9,None)
    for i in range(325):
        t=i/60;b=pose(t);c=torso(t,b)
        arr=np.array([b[n] for n in names])
        ends=[(b[n][j],b[m][k]) for line in wires for (n,j),(m,k) in zip(line,line[1:])]
        a=np.concatenate([arr,V(ends)])
        pp=mix(a[:,0,None,:],a[:,1,None,:],np.linspace(0,1,16)[None,:,None])
        g=gap(pp.reshape(-1,3)).reshape(len(a),-1)
        w=g.argmin()//16
        worst=min(worst,(g.min(),(t,names[w] if w<len(names) else 'wire'+str(w-len(names)))))
        if i%15==0 or g.min()<-1 and i%4==0:
            print('%4.2f'%t,'gap %.2f'%g.min(),names[w] if w<len(names) else 'wire'+str(w-len(names)), 'C',c.round(2),'rim',b['A.R7.Edge'][1].round(1))
    print(worst)
if __name__=='__main__':load(Path(sys.argv[1]));check()

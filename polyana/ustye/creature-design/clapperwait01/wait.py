"""Late ambush, cm. Only the proxy rodent construction is shared with the earlier shot."""
import math,sys,json
from pathlib import Path
import numpy as np
from scipy.integrate import cumulative_trapezoid
from functools import lru_cache
from math import cos,sin,pi,sqrt,radians
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'clappervolume01'),str(here.parent/'clappermotion01')]
from forms import creature,loft,merge,ellipsoid,X,Y,Z
from motion import V,key,step,unit,mix
N=360
def smooth(v):
    x=np.clip(v,0,1);return x*x*(3-2*x)
def shape(a):
    return 24.9-1.10*np.cos(5*a)+.46*np.cos(7*a+.2)+.32*np.sin(3*a)+.18*np.sin(12*a)
def floor(x,y):
    return .14*np.sin(.22*x+.13*y)*np.sin(.41*y-.21*x)+.07*np.cos(.36*x-.17*y)
def height(x,y):
    r=np.hypot(x,y);a=np.arctan2(y,x)
    v=(1.34+.42*np.cos(r*.375+.12)+.18*np.sin(.41*y-.13*x)+.09*np.sin(.91*y+.23*x))
    return floor(x,y)+(.66+.34*smooth(r/9))*v*smooth((shape(a)+.2-r)/6.7)
def cavity(x,y):
    r=np.hypot(x,y);a=np.arctan2(y,x)
    d=shape(a)+.22-r
    return floor(x,y)-5.25*smooth(d/2.5)-8.32*smooth((d-1)/17)
def stone():
    a=np.linspace(0,2*pi,280,endpoint=False);R=shape(a)
    radius=np.concatenate((np.linspace(.01,1.,32)[:,None]*(R-2.7),R+np.linspace(-2.51,.5,20)[:,None],
          np.linspace(0,1,17)[1:,None]*(45-R-.5)+R+.5,np.broadcast_to(np.linspace(47,145,27)[:,None],(27,len(R)))))
    x=radius*np.cos(a);y=radius*np.sin(a);z=cavity(x,y)
    p=np.stack([x,y,z],axis=-1)
    n,k=p.shape[:2];i,j=np.indices((n-1,k));a=i*k+j;b=i*k+(j+1)%k
    faces=np.stack([a,a+k,b+k,b],axis=-1).reshape(-1,4).tolist()+[list(range(k))]
    return p.reshape(-1,3),faces,['rock']*len(faces)
def throat(t):
    open=step(3.55,3.98,t)
    radius=.21+6.84*open
    h=height(0,0)+.65*open
    a=np.arange(80)*2*pi/80;vec=np.stack([np.cos(a),np.sin(a),a*0],axis=-1)
    r=radius
    rings=[(.1,-13.1),(8.2,-13.1),(10.2,-9.6),(10.12,-4.75),(8.65,-1.65),(8.18,-.07),
           (7.86,.42),(7.63,.69),(7.51,.9)]
    pts=[vec*x+Z*z for x,z in rings]
    for u in np.linspace(.05,1,14):
        x=7.51*(1-u)+r*u
        base=height(x*vec[:,0],x*vec[:,1])
        z=mix(base,h+.33*sin(u*pi),open)
        pts.append(vec*x+z[:,None]*Z)
    for x,z in [(r*.99,h-.43),(r*.99,h-1.25),(r*.97,-4.5),(r*.98,-8),(r*.94,-12.55),(.12,-12.88)]:
        pts.append(vec*x+Z*z)
    mats=['base']*5+['skin']*17+['lip','lip','plum','plum','dark','dark']
    return loft(np.stack(pts),np.repeat(V(mats)[:,None],80,axis=1))
def times(t,j):
    # The first fold is well behind the hind feet. Then a travelling curl lifts the rim.
    if j in [0,4]:delay=(j==4)*.03;vals=(3.32,3.62,3.57,4.14,4.04,4.87)
    elif j in [1,3]:delay=(j==3)*.033;vals=(3.57,3.86,3.82,4.24,4.12,4.81)
    else:delay=0;vals=(3.70,3.99,3.96,4.35,4.23,4.86)
    a,b,c,d,e,f=vals
    return step(a,b,t-delay),step(c,d,t-delay),step(e,f,t-delay)
def lobe(j,t):
    toss,hug,seal=times(t,j)
    # A family of meridians. The rock face becomes the inside of the folded cup.
    nu,k=35,48
    u=np.linspace(0,1,nu)[:,None]
    a=np.arange(k)[None,:]*2*pi/k
    side=np.sign(np.cos(a))*np.abs(np.cos(a))**.45
    level=(1.-np.sign(np.sin(a))*abs(np.sin(a))**.53)*.5
    base=(j*2+1)*pi/5
    theta=base+side*(pi/5-.004)
    theta=theta+.023*np.sin(7*u+2*theta)+.017*np.cos(13*u+3*theta)
    end=shape(theta[-1])-.06
    ri=6.7;length=end-ri
    r0=ri+length*u
    D=np.stack([np.cos(theta),np.sin(theta),np.zeros_like(theta)],-1)
    rrest=r0.copy()
    # Broad root, light rim, rounded leading edge.
    outer=smooth((u-.82)/.18)
    thick=(3.86-1.28*u-1.68*outer)*(.94+.06*np.cos(4*pi*u))
    # Raise and curl the outer edge, roll towards the open mouth, close the dome.
    alpha0=smooth((u-.61)/.34)*radians(98)+radians(4)*u
    alpha1=np.radians(np.interp(u,[0,.25,.5,.75,1],[39,61,83,106,131]))
    alpha2=np.radians(np.interp(u,[0,.25,.52,.78,1],[66,89,109,137,168]))
    alpha=mix(mix(toss*alpha0,alpha1,hug),alpha2,seal)
    settle=step(4.85,4.97,t)*(1-step(4.97,5.25,t))
    alpha+=settle*.037*u
    opening=step(3.56,4.02,t)
    start=ri+1.15*opening
    span=mix(length,18.75,seal)
    rad=start+span*cumulative_trapezoid(np.cos(alpha),u[:,0],axis=0,initial=0)
    z=span*cumulative_trapezoid(np.sin(alpha),u[:,0],axis=0,initial=0)
    z+=mix(height(rrest*D[...,0],rrest*D[...,1]),1.25+opening*.98+.18*np.cos(pi*side),hug)
    # Close the apex but leave a shallow crease along adjacent flanks.
    rad+=seal*smooth((u-.61)/.39)*(.46-rad[-1])
    rad+=.2*seal*side**2
    z+=.95*hug*(1-seal)*u**2
    # Tuck below the top crust at both ends and on the two side walls.
    top=rad.copy()
    rad=rad+level*thick*np.sin(alpha)
    z=z-level*thick*np.cos(alpha)
    z-=.085*(1-hug)*side**8
    rad-=.32*smooth((u-.95)/.05)*level*(1-seal)
    # Avoid burying the unfurling leading edge in the rim of the bed.
    rad=np.minimum(rad,shape(theta)-.047+.5*hug)
    p=D*rad[...,None]+Z*z[...,None]
    p[...,2]=np.maximum(p[...,2],cavity(p[...,0],p[...,1])+.027)
    i,jj=np.indices((nu-1,k));b=(jj+.5)*2*pi/k;U=(i+.5)/(nu-1)
    mats=np.where(np.sin(b)>.08,'skin',np.where(np.sin(b)>-.29,'lip','base'))
    mats=np.where((U>.81)&(np.sin(b)<-.28),'pad',mats)
    v,f,c=loft(p,mats)
    # The edge spans an arc, so bridge the two skins locally instead of capping with a fan.
    f=f[:-2];c=c[:-2]
    for end,colour in [(0,'base'),(nu-1,'lip')]:
        for n in range(k//2):
            row=[n,n+1,(k-1-n)%k,(k-n)%k]
            ids=list(dict.fromkeys(end*k+q for q in row))
            f.append(ids[::-1] if end==0 else ids);c.append(colour)
    return v,f,c
def position(t):
    return float(key(t,(0,46.6),(.27,42.4),(.85,32.6),(1.30,27.12),(1.66,27.08),
            (2.05,22.0),(2.47,16.0),(2.91,9.95),(3.36,9.88),(3.54,10.02),
            (3.72,8.35),(3.94,5.37),(4.18,2.38),(4.48,.24),(4.88,.04),(6,.04))[0])
def tread(t,fore,s):
    late=fore==(s==1)
    x=46.6;dz=0
    for start,duration,n in [(0,1.30,4),(1.66,1.25,3)]:
        L=duration/n
        for i in range(n):
            t0=start+(i+(.42 if late else 0))*L
            dest=position(min(start+duration,t0+.73*L))
            if i==n-1:dest=position(start+duration)
            w=step(t0,t0+.53*L,t)
            x=mix(x,dest,w)
            dz+=1.03*sin(w*pi)
    x+=(-2.78-1.10*(1-step(10,11.4,x))) if fore else 7.98
    y=s*(1.9 if fore else 2.72)
    return V([x,y,height(x-.68,y)+dz+.30])
def rat(t):
    x=position(t)
    movement=1-step(1.11,1.29,t)+step(1.63,1.83,t)*(1-step(2.78,2.94,t))
    bob=.13*movement*sin(2*pi*t*5.2)
    ang=(height(x+8,2.71)-height(x-2.8,1.9))/10.8
    ang+=.023*sin(17*t)*movement
    z=5.53+height(x-2.8,1.9)+2.25*ang+bob+.07*cos(t*7.)
    swing=step(3.34,3.53,t)
    ang=mix(ang,radians(key(t,(3.34,0),(3.55,-4),(3.72,13),(3.95,39),
            (4.17,64),(4.42,83),(4.8,90),(6,90))[0]),swing)
    z=mix(z,float(key(t,(3.32,6.64),(3.57,7.27),(3.74,7.66),(3.98,7.2),(4.17,6.45),
            (4.48,2.43),(4.78,-1.54),(5.14,-2.86),(5.55,-3.02),(6,-3.02))[0]),swing)
    C=V([x,0.,z])
    d=V([cos(ang),0,sin(ang)]);up=V([-sin(ang),0,cos(ang)])
    sniff=radians(key(t,(0,20),(.31,29),(.66,19),(1.1,25),(1.36,36),(1.51,30),(1.65,35),
        (1.92,21),(2.15,27),(2.48,21),(2.72,26),(3.05,37),(3.18,33),(3.34,37),
        (3.53,4),(3.68,16),(3.95,23),(4.3,4),(4.5,0))[0])
    head=ang+sniff;nose=V([cos(head),0,sin(head)])
    P=C+8.15*d;S=C-1.95*d;neck=C-4.25*d+.18*up
    r={}
    def add(n,a,b):r[n]=V([a,b])
    add('Thorax',C,P);add('Chest',C,S);add('Head',neck,neck-4.55*nose)
    for s in [-1,1]:
        side='L' if s>0 else 'R'
        for fore in [True,False]:
            n=('Fore' if fore else 'Hind')+side
            h=(S if fore else P)+Y*s*(1.95 if fore else 2.55)
            l1,l2=(3.16,3.36) if fore else (3.72,3.90)
            target=tread(t,fore,s)
            th=3.55+.021*s if fore else 3.64+.023*s
            w=step(th,th+.16,t)
            wave=sin((t-th)*24+s*1.52)*(1-step(4.06,4.48,t))
            if fore:free=h+(-1.75+1.26*wave)*d-(3.26+.71*wave)*up
            else:free=h+(.94+1.74*wave)*d-(4.31+.8*wave)*up
            free=mix(free,h-1.28*d-(1.4 if fore else 2.2)*up,step(4.02,4.46,t))
            foot=mix(target,free,w)
            if not fore:
                # The toe rises with the closing rim, then folds forward beneath the haunch.
                pad=t-(0.0 if s==1 else .03)
                foot+=key(pad,(3.32,0.,0.,0.),(3.55,0,0,.20),(3.62,-.13,0,.48),
                    (3.69,-.58,0,1.2),(3.74,-.89,0,1.13),(3.80,-.61,0,.49),
                    (3.9,-2.46,0,.65),(3.96,-2.96,0,.53),(4.03,-1.80,0,.29),
                    (4.11,-.66,0,.16),(4.23,0,0,0))
            else:
                foot[2]+=.43*step(3.71,3.8,t)*(1-step(3.83,3.93,t))
            axis=unit(foot-h);dist=np.linalg.norm(foot-h)
            if dist>l1+l2-.005:
                dist=l1+l2-.005;foot=h+axis*dist
            base=(l1*l1+dist*dist-l2*l2)/(2*dist)
            guide=(1 if fore else -1)*d+.045*s*Y
            bend=unit(guide-axis*(guide@axis))
            K=h+base*axis+sqrt(max(0,l1*l1-base*base))*bend
            add(n+'Upper',h,K);add(n+'Lower',K,foot)
            toeang=mix(.11,ang+.46+.38*wave,w)
            add(n+'Paw',foot,foot-V([cos(toeang),0,sin(toeang)])*(1.12 if fore else 1.2))
    tail=P+2.55*d;add('Rump',P,tail)
    for i in range(10):
        w=i/9;flick=sin(9*t-5*w)*.55+sin(5*t-4*w)*.18
        elevate=ang+radians(-36+35*w+8*sin(10*t-4*w))
        elevate=mix(elevate,radians(28+9*sin(17*t-3*w)),step(3.30,3.56,t))
        elevate=mix(elevate,radians(81+12*sin(14*t+w*2)),step(3.75,4.42,t))
        elevate+=radians(130)*w**1.5*step(4.34,5.19,t)
        direction=unit(V([cos(elevate),flick*(.33+w*.78),sin(elevate)]))
        branch=step(3.66,3.91,t)*(1-step(4.13,4.27,t))
        direction=unit(mix(direction,V([.08,.055,1.]),branch))
        end=tail+1.06*direction
        if t<3.73:
            limit=height(*end[:2])+.39-.24*w
            if end[2]<limit:
                dz=np.clip((limit-tail[2])/1.06,-.99,.99)
                direction=unit(direction*[1,1,0])*sqrt(1-dz*dz)+Z*dz
                end=tail+1.06*direction
        add('Tail%02d'%i,tail,end);tail=end
    return r

def realism(b,j,t,path,radii):
    v=b[0]
    # The split at the entry side admits the trailing tail as the hindquarters turn.
    if j in [0,4]:
        P=v.reshape(35,48,3);u=np.linspace(0,1,35)[:,None]
        side=np.sin(1)*np.exp(-.6*P[:,:,1]**2)
        P[:,:,1]+=(1 if j==0 else -1)*(.68+.36*step(3.63,3.83,t)*(1-step(4.13,4.32,t)))*side*smooth((u-.56)/.3)*step(3.35,3.54,t)*(1-step(4.62,5.02,t))
        push=step(3.44,3.7,t)*(1-step(4.0,4.24,t))
        P[:,:,0]-=push*.77*np.exp(-(P[:,:,1]/6)**2)*smooth((u-.53)/.4)
        if 3.4<t<4.4:
            for _ in range(2):
                vec=v[:,None]-path[None]
                ll=np.linalg.norm(vec,axis=-1)
                ii=(ll-radii[None,:]).argmin(1)
                q=np.arange(len(v));dist=ll[q,ii]
                v+=vec[q,ii]*np.maximum((radii[ii]-.015-dist)/np.maximum(.001,dist),0)[:,None]
    return b
def cloud_basis():
    rng=np.random.default_rng(411)
    # Small irregular tetrahedra, sampled from the upper faces of each moving shell.
    n=430
    j=rng.integers(0,5,n)
    i=rng.integers(16,33,n)
    k=rng.integers(4,21,n)
    size=rng.uniform(.028,.114,n)
    size[::6]*=1.6
    direction=rng.normal(size=(n,4,3))*.22+V([[1,-.8,-.4],[-1,-1,-.42],[0,1,-.31],[0,0,.84]])
    direction*=size[:,None,None]
    velocity=np.stack([rng.uniform(-1,1,n)*34,rng.uniform(-1,1,n)*34,rng.uniform(24,92,n)],axis=-1)
    theta=(2*j+1)*pi/5
    velocity[:,:2]+=np.column_stack([np.cos(theta),np.sin(theta)])*rng.uniform(6,40,n)[:,None]
    start=np.select([j==0,j==4,j==1,j==3],[3.32,3.35,3.57,3.603],default=3.70)
    launch=start+.08+rng.uniform(.005,.11,n)+.18*(32-i)/16
    return j,i,k,direction,velocity,launch
def grit(stack):
    j,i,k,form,velocity,launch=cloud_basis()
    n=len(j)
    frames=V([a.reshape(N,35,48,3)for a in stack])
    id=np.rint(launch*60).astype(int)
    start=frames[j,id,i,k].astype(float)
    start[:,2]+=.042
    speed=(start-frames[j,id-2,i,k])*30
    velocity+=speed*V([.46,.46,.74])
    velocity[:,2]=np.minimum(162.,velocity[:,2])
    accel=np.where(np.arange(n)%5==0,860.,385.)
    drag=np.where(np.arange(n)%5==0,1.14,3.2)
    times=np.maximum(np.arange(N)[:,None]/60-id[None,:]/60,0.)
    dt=(1-np.exp(-drag*times))/drag
    pos=start+velocity*dt[:,:,None]
    pos[:,:,2]+=accel/drag*(dt-times)
    surface=floor(pos[:,:,0],pos[:,:,1])-.12
    size=1-smooth((surface+2-pos[:,:,2])/2)
    base=frames[j[None,:],np.arange(N)[:,None],i[None,:],k[None,:]]+.022*Z
    pos=np.where((times>0)[:,:,None],pos,base)
    size=np.where(times>0,size,1.)
    phase=times*10.;cr=np.cos(phase)[:,:,None];sn=np.sin(phase)[:,:,None]
    obj=np.broadcast_to(form,(N,n,4,3)).copy()
    obj[:,:,:,0]=cr*form[:,:,0]-sn*form[:,:,2]
    obj[:,:,:,2]=sn*form[:,:,0]+cr*form[:,:,2]
    pos[:,:,2]=np.maximum(pos[:,:,2],-15.)
    obj=pos[:,:,None,:]+obj*np.maximum(size[:,:,None,None],.001)
    f=np.array([[0,1,2],[0,3,1],[1,3,2],[2,3,0]])+np.arange(n)[:,None,None]*4
    return obj.reshape(N,-1,3),f.reshape(-1,3).tolist(),np.repeat(np.where(np.arange(n)%3==0,'sand','grit'),4).tolist()
def group(t):
    r=rat(t);m,path,y,z,up=creature(r)
    v=m[0]
    if t<3.86:
        moving=step(3.55,3.86,t)
        # Compliant paws and tail. The support profile continues across the closed seams.
        v[:,2]=np.maximum(v[:,2],height(v[:,0],v[:,1])+.007-moving*6)
    obj={'Mouse':m,'Throat':throat(t)}
    for j,c in enumerate('ABCDE'):obj[c]=realism(lobe(j,t),j,t,path,y)
    return obj,r
def save(out):
    poses={};topo={};bones=[]
    for i in range(N):
        obj,r=group(i/60)
        bones.append(list(r.values()))
        for k,(v,f,c) in obj.items():
            assert np.isfinite(v).all() and len(f)==len(c)
            poses.setdefault(k,[]).append(v.astype('f'))
            if not i:topo[k]=[f,c]
    poses={k:np.stack(a)for k,a in poses.items()}
    dots,faces,mats=grit([poses[c] for c in 'ABCDE'])
    poses['Grit']=dots.astype('f');topo['Grit']=[faces,mats]
    bed=stone()
    np.savez(out/'Bed.npz',p=bed[0],limbs=np.array(bones),names=list(r))
    topo['Stone']=[bed[1],bed[2]]
    np.savez(out/'Wait.npz',**poses)
    (out/'Faces.json').write_text(json.dumps(topo),encoding='utf8')
    print({k:len(v[0]) for k,v in poses.items()})
if __name__=='__main__':save(Path(sys.argv[-1]))

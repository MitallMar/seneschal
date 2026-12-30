"""Light skeletal guide for the 20 cm prey. No source models or skin."""
import math
import numpy as np
from motion import V,key,step,unit,mix,torso,pi,sin,cos,radians,sqrt
Y=V([0.,1.,0.]);Z=V([0.,0.,1.])
def forward(a):return V([cos(a),0,sin(a)])
def up(a):return V([-sin(a),0,cos(a)])
def footstep(t,fore,s):
    late=fore==(s==1)
    slots=[(.10,.29),(.45,.65),(.83,1.05)] if late else [(-.08,.12),(.28,.47),(.64,.83),(1.,1.18)]
    points=[40.1,34.9,29.8,27.1] if late else [43.25,37.7,32.15,27.9,27.1]
    z=0;x=points[0]
    for (a,b),dest in zip(slots,points[1:]):
        z+=1.02*sin(pi*step(a,b,t));x=mix(x,dest,step(a,b,t))
    return V([x+(-2.78 if fore else 7.98),s*(1.9 if fore else 2.72),z+.21])
def rat(t,b):
    C=torso(t,b)
    ang=radians(key(t,(0,-2),(.38,2),(.62,-1),(1.2,1.3),(1.95,0),(2.14,-4),(2.45,-16),
            (2.76,-25),(3.04,-18),(3.34,-10),(3.57,8),(3.85,34),(4.1,55),(4.4,79),(4.69,88),(5.4,90))[0])
    X=forward(ang);U=up(ang)
    snout=ang+radians(key(t,(0,21),(.6,25),(1.02,19),(1.29,37),(1.49,26),(1.77,34),(1.95,32),
       (2.22,2),(2.54,-8),(2.84,4),(3.09,-3),(3.4,16),(3.85,24),(4.35,6),(4.63,0))[0])
    skull=forward(snout)
    P=C+8.15*X
    shoulder=C-1.95*X
    neck=C-4.25*X+.18*U
    bones={}
    def add(n,a,b):bones[n]=V([a,b])
    add('Thorax',C,P);add('Chest',C,shoulder);add('Neck',shoulder,neck);add('Head',neck,neck-4.55*skull)
    add('Sternum',C,C-3.5*U)
    for s in [-1,1]:
        side='L' if s>0 else 'R'
        ear=neck-skull*.7+up(snout)*1.57+s*Y*1.29
        add('Ear'+side,ear,ear+1.16*unit(up(snout)*1.04+skull*.51))
        for fore in [True,False]:
            n=('Fore' if fore else 'Hind')+side
            A=shoulder if fore else P
            h=A+Y*s*(1.95 if fore else 2.55)
            add(n+'Socket',A,h)
            a=2.98 if fore else 3.72
            l=3.24 if fore else 3.90
            target=footstep(t,fore,s)
            th=2.092 if fore else 2.68+.037*s
            u=step(th,th+(.255 if fore else .27),t)
            struggle=1-step(3.83,4.52,t)
            wave=sin((t-th)*(22 if fore else 17)+s*1.62)*struggle
            if fore:
                free=h+(-2.45+.89*wave)*X-(3.34+.87*wave)*U+Y*s*(.1+.36*wave)
                tuck=h-1.32*X-1.5*U
            else:
                free=h+(.94+1.75*wave)*X-(4.72+.87*wave)*U+Y*s*(.29-.33*wave)
                tuck=h-1.28*X-2.7*U
            free=mix(free,tuck,step(3.72,4.53,t))
            if t<3.6:free[2]=max(.22,free[2])
            foot=mix(target,free,u)
            axis=unit(foot-h);dist=np.linalg.norm(foot-h)
            if dist>a+l-.008:
                dist=a+l-.008;foot=h+axis*dist
            base=(a*a+dist*dist-l*l)/(2*dist)
            guide=(1 if fore else -1)*X+.05*s*Y
            bend=unit(guide-axis*(guide@axis))
            K=h+base*axis+sqrt(max(0,a*a-base*base))*bend
            add(n+'Upper',h,K);add(n+'Lower',K,foot)
            toeang=mix(.17,ang+.46+.38*wave,u)
            if t<3.42:toeang=min(toeang,math.asin(min(1.,(foot[2]-.005)/(1.12 if fore else 1.2))))
            add(n+'Paw',foot,foot-forward(toeang)*(1.12 if fore else 1.2))
    tail=P+2.55*X
    add('Rump',P,tail)
    for i in range(10):
        w=i/9; flick=sin(10*t-5*w)*.45+sin(5*t-4*w)*.26
        elevate=ang+radians(mix(-33+31*w,-7+12*w,step(2.55,3.45,t))+17*sin(13*t-4*w)*step(2.17,2.7,t))
        direction=unit(forward(elevate)+Y*flick*(.26+w*.86))
        if t>3.9:
            a=step(3.9,4.95,t)
            direction=unit(mix(direction,forward(radians(90+2.1*sin(17*t+i)))+Y*.05*sin(14*t+w*2),a))
        if tail[2]+direction[2]*1.06<.24:
            direction=unit(V([direction[0],direction[1],max(-.08,.24-tail[2])]))
        end=tail+1.06*direction
        add('Tail%02d'%i,tail,end);tail=end
    return bones
def rings(b):
    # Display curves follow the same joint positions in Blender and in the film.
    C,P=b['Thorax'];X=unit(P-C);U=np.cross(X,Y)
    neck,nose=b['Head'];K=unit(neck-nose);H=np.cross(K,Y)
    theta=np.linspace(0,2*pi,29)[:,None]
    def ring(x,a,b):return x+a*np.sin(theta)+b*np.cos(theta)
    out=[ring(C,3.50*Y,3.50*U),ring(C+2.7*X,3.22*Y,3.22*U),
         ring(P,3.49*Y,3.13*U),ring(neck-1.16*K,2.49*Y,2.38*H)]
    for s in [-1,1]:
        ear=b['Ear'+('L' if s>0 else 'R')]
        out+=[ring(ear.mean(0),.79*K,.76*H),V([nose,neck-1.16*K+s*Y*2.49,neck+Y*s*2.19,C+Y*s*3.5,P+s*3.49*Y,b['Rump'][1]])]
        out+=[V([nose,neck-1.16*K+s*H*2.38,C+s*3.5*U,C+2.7*X+s*3.22*U,P+s*3.13*U,b['Rump'][1]])]
    return out

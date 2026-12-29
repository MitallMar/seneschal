"""M5 / Petlya. Closed cross sections, named skin patches, articulated tusks."""
from math import pi,cos,sin
import numpy as np
from spine import pose, unit, smooth, dimensions, BANDS, PAD, N, L, STEP, tusk, tusk_r

def linear(h):
    x=np.array(list(bytes.fromhex(h)),dtype=float)/255
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)

INK={k:linear(v) for k,v in dict(back='255056',edge='367574',slate='477472',fold='173337',
    belly='d2b985',breast='ebd5a5',socket='914e42',lip='aa6960',seal='62352f',
    root='895024',amber='c9883d',horn='ecba69',sun='ffdfa0',tip='fff0c1',
    nail='db9b4e',knuckle='315753',ridge='577c6e').items()}

def mix(a,b,x):
    return a+(b-a)*np.clip(x,0.,1.)

def joint(i):
    return f'Coil_{i:02}'

def basis(tangent,x):
    z=unit(np.cross(x,tangent))
    return np.stack((unit(np.cross(tangent,z)),tangent,z),axis=-1)

class Shell:
    def __init__(self):
        self.v=[]; self.faces=[]; self.uv=[];self.weights=[];self.colors=[];self.parts={}
    def point(self,p,col,w):
        i=len(self.v);self.v.append(tuple(p))
        self.colors.append((*np.clip(col,0.,1.),1.))
        self.weights.append({k:float(v) for k,v in w.items() if v>1e-8})
        return i
    def grid(self,name,start,n,vs,tile=(0,1.)):
        rows=len(vs)
        assert len(self.v)-start==rows*n
        self.parts[name]=(start,len(self.v),n)
        for k in range(rows-1):
            for j in range(n):
                a=start+n*k+j;b=start+n*k+(j+1)%n
                self.faces.append((a,a+n,b+n,b))
                u=tile[0]+(tile[1]-tile[0])*j/n
                h=tile[0]+(tile[1]-tile[0])*(j+1)/n
                self.uv.extend([(u,vs[k]),(u,vs[k+1]),(h,vs[k+1]),(h,vs[k])])
        for k in [0,rows-1]:
            row=list(range(start+k*n,start+(k+1)*n))
            if k:row.reverse()
            self.faces.append(tuple(row))
            self.uv.extend([(.5,.996)]*n)
    def tube(self,name,centers,rad,color,weights,ref,n=16,squeeze=1.,zone=(.925,.995)):
        start=len(self.v)
        centers=np.asarray(centers)
        tang=unit(np.gradient(centers,axis=0))
        M=basis(tang,np.broadcast_to(np.array(ref),tang.shape))
        f=np.linspace(0,1,len(centers))
        for i,t in enumerate(f):
            for j in range(n):
                a=2*pi*j/n
                r=rad(t)*(1+.018*sin(3*a+5*t)+.010*cos(5*a+2*t))
                p=centers[i]+M[i]@np.array([r*cos(a),0,r*squeeze*sin(a)])
                self.point(p,color(t,a),weights(t))
        self.grid(name,start,n,zone[0]+f*(zone[1]-zone[0]))
    def body(self,p,F):
        start=len(self.v); n=32
        # The raised collars and their undercuts are on the same closed surface.
        s=np.unique(np.round(np.r_[np.linspace(0,L,417),BANDS[:,None].ravel()],6))
        s=s[np.min(abs(s[:,None]-BANDS),axis=-1)>.032]
        s=np.sort(np.r_[s,(BANDS[:,None]+np.array([-.031,-.025,-.019,-.012,0,.012,.019,.025,.031])).ravel()])
        self.s=s
        for d in s:
            i=min(int(d/STEP),N-1); k=d/STEP-i
            center=(1-k)*p[i]+k*p[i+1]
            w={joint(i):1-k,joint(i+1):k}
            lo,r,hi=dimensions(d)
            axis=(1-k)*F[i]+k*F[i+1]
            axes=basis(unit(axis[:,1]),axis[:,0])
            gap=np.min(abs(d-BANDS))
            for j in range(n):
                a=2*pi*j/n
                x,z=cos(a),sin(a)
                soft=float(smooth((gap-.022)/.019))
                phase=2*pi*(d/.040+.09*sin(a*3+12*d)+.075*sin(3.1*d))
                wrinkle=(.00132*sin(phase)+.00042*cos(2*phase))
                belly=float(smooth((-z-.49)/.29))
                b=float(smooth((-z-.59)/.16))
                body=INK['back']*(.84+.10*cos(38*d+2*a)+.11*sin(6*a-18*d))
                body=mix(body,INK['edge'],.25+.17*sin(a*7+d*9)+.07*sin(55*d))
                body*=.88+.12*sin(phase)+.05*sin(2*phase)
                body=mix(body,INK['fold'],.55*(1.-soft))
                body=mix(body,mix(INK['belly'],INK['breast'],.4+.34*cos(phase)),b)
                ivory=mix(INK['root'],INK['horn'],float(smooth((.025-gap)/.013)))
                ivory=mix(ivory,INK['sun'],.23+.14*sin(7*a+d*12))
                ivory*=.92+.10*cos(4*a+5*d)
                shell=float(smooth((.024-gap)/.008))*(1.-b)
                col=mix(body,ivory,shell)
                rx=r+soft*wrinkle
                rz=hi+soft*wrinkle if z>0 else lo
                # Low ventral tread so the collars keep clear of the floor.
                if z<0:
                    rz+=belly*.0005*min(0,sin(phase))
                pos=center+axes[:,0]*(rx*x)+axes[:,2]*(rz*z)
                self.point(pos,col,w)
        self.grid('trunk',start,n,.006+s*(.89/L))

    def face(self,p,F):
        head=p[-1];axis=F[-1];w=joint(N)
        for sign,label in [(-1,'A'),(1,'B')]:
            jaw='Horn_'+label; t=np.linspace(0,1,18)
            # Deep rust sockets envelop the fork, their anterior lips follow the horns.
            c=np.array([head+axis@np.array([sign*(.019+.026*u),-.061+.123*u,0.]) for u in t])
            def sock(u):
                return .032+.011*sin(u*pi)+.0035*sin(u*9*pi)-.008*(1-u)**5+.006*u**4
            self.tube('socket_'+label,c,sock,
                      lambda u,a:mix(mix(INK['back'],INK['socket'],smooth((u-.17)/.48)),
                      INK['lip'],.34*smooth((u-.40)/.4))*(.85+.22*sin(u*9*pi)+.085*cos(a*3-u)),
                      lambda u:{w:1.-.88*smooth((u-.50)/.49),jaw:.88*smooth((u-.50)/.49)},axis[:,2],20,1.02)
            t=np.linspace(0,1,36)
            c=head+tusk(t,sign,0.)@axis.T
            def shade(u,a):
                golden=mix(INK['amber'],INK['horn'],smooth(u/.37))
                ivory=mix(golden,INK['tip'],smooth((u-.58)/.4))
                return ivory*(.87+.10*sin(a*4+u*3)+.04*sin(42*u+.68*sin(a*8)))
            self.tube('jaw_'+label,c,lambda u:tusk_r(u)*(1+.026*sin(54*u)*(1-u)),
                      shade,lambda u:{jaw:1.},axis[:,2],20,1.07)
    def anchor(self):
        # The four opposing lobes clutch one small undercut. All are parented to the same heel.
        center=PAD+np.array([.032,-.004,-.008])
        t=np.linspace(0,1,21)
        c=center+np.column_stack((.163*(t-.555),np.zeros_like(t),.010*np.sin(pi*t)))
        wt=lambda u:{'Heel':1.}
        self.tube('pad',c,lambda u:.009+.062*sin(pi*u)**.54+.0016*sin(8*pi*u),
                  lambda u,a:mix(INK['back'],INK['knuckle'],.54+.24*sin(a*3+12*u)+.18*sin(u*8*pi)),wt,[0.,1.,0.],24,.72)
        for j in range(4):
            a=pi*.167+j*pi/2
            D=np.array([cos(a),sin(a),0.])
            ref=np.array([-sin(a),cos(a),0.])
            t=np.linspace(0,1,15)
            c=center+np.outer(.022+.063*t,D)+np.outer(.010+.010*np.sin(t*pi)-.021*t,[0.,0.,1.])
            self.tube(f'grip{j}',c,lambda u:.021+.008*sin(u*pi)+.0015*sin(6*u*pi),
                lambda u,a:mix(INK['knuckle'],INK['ridge'],.31+.20*sin(u*6*pi))*(.85+.11*cos(a*3+u)),wt,ref)
            t=np.linspace(0,1,18)
            c=center+np.outer(.082+.020*np.sin(pi*t)-.026*t*t,D)+np.outer(-.011-.054*t+.0015*np.sin(t*pi),[0.,0.,1.])
            self.tube(f'hook{j}',c,lambda u:.0185*(1.-u**1.7)+.0008,
                lambda u,a:mix(INK['nail'],INK['sun'],u)*(.91+.09*sin(3*a)),wt,ref,16)
    def build(self):
        p,F,_=pose('M5_Cinch',0)
        self.body(p,F);self.face(p,F);self.anchor()
        return self

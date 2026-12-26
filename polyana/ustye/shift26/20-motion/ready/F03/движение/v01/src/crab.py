"""F01 + F03. Coordinates in metres. X- is the animal's right, Y- anterior."""
from math import sin, cos, pi, tau, sqrt
from mathutils import Vector as V, Matrix as M, Quaternion as Q

def smooth(x):
    x=max(0,min(1,x))
    return x*x*(3-2*x)
def wave(t,points):
    for (a,wa),(b,wb) in zip(points,points[1:]):
        if t<=b: return wa+(wb-wa)*smooth((t-a)/(b-a))
    return points[-1][1]
def xf(pos,rot=None):
    return M.Translation(V(pos)) @ (rot.to_matrix().to_4x4() if rot else M.Identity(4))
def around(c,rot):
    return xf(c,rot) @ xf(-V(c))
def point(a,b,u,v):
    return xf(u,(b-a).rotation_difference(v-u)) @ xf(-a)
def hinge(a,b,l1,l2,pole):
    ray=b-a
    length=ray.length
    if not abs(l1-l2)<length<l1+l2: raise ValueError(f'hinge length {length} vs {l1} + {l2}')
    direction=ray.normalized()
    d=(l1*l1-l2*l2+length*length)/(2*length)
    up=(pole-direction*pole.dot(direction)).normalized()
    return a+d*direction+sqrt(max(0,l1*l1-d*d))*up

class Crab:
    anchors=[(.71,-.39),(.82,-.14),(.80,.18),(.65,.42)]
    def __init__(self,id):
        self.id=id
        self.hook=id=='F03'
        self.clips={id+'_Sidestep':30,id+'_Brake':12,id+('_Snatch' if self.hook else '_Sweep'):48}
        self.bones={'root':(V((0,0,0)),V((0,.12,0)),None),'body':(V((0,0,.24)),V((0,.15,.24)),'root')}
        self.legs={}
        self.arms={}
        for s,side in [(-1,'R'),(1,'L')]:
            for i,(x,y) in enumerate(self.anchors):
                key=side+str(i+1)
                a=V((s*[.264,.287,.285,.255][i],[-.171,-.061,.071,.172][i],.198))
                d=V((s*x,y,0))
                c=V((s*(x-(.024 if i==0 else .052)),y*(.735 if i==0 else .898),.137))
                pole=V((.28*s,[.166,.084,.05,.13][i],1))
                l1=(c-a).length*.54+.071
                l2=(c-a).length*.46+.067
                b=hinge(a,c,l1,l2,pole)
                self.legs[key]=(a,b,c,d,pole,((i+(s>0))%2)*.5)
                for name,p,r,par in [('merus',a,b,'body'),('propus',b,c,'merus.'+key),('tip',c,d,'propus.'+key)]:
                    self.bones[name+'.'+key]=(p,r,par)
            a=V((s*.19,-.206,.202))
            b=V((s*.48,-.32,.24))
            c=V((s*.505,-.506,.156 if s<0 else .222))
            d=V((s*.265 if s<0 else s*.315,-.677 if s<0 else -.622,.115 if s<0 else .194))
            e=V((s*.473,-.535,.184 if s<0 else .247))
            f=V((s*.277 if s<0 else s*.319,-.67 if s<0 else -.625,.176 if s<0 else .231))
            if self.hook and side=='R':
                c=V((-.61,-.37,.66))
                d=V((-.45,-.52,.74))
                self.reach=V((.16,-.15,0)).normalized()
                self.axis=V((self.reach.y,-self.reach.x,0))
                self.up=V((0,0,1))
                e=c+.021*self.reach
                pinch=d-.008*self.up
                length=(pinch-e).length
                f=e+self.reach*length
                self.latch=(f-e).angle(pinch-e)
                self.tag=d-.004*self.up
            self.arms[side]=(a,b,c,d,e,f)
            for name,p,r,par in [('arm',a,b,'body'),('wrist',b,c,'arm.'+side),('palm',c,d,'wrist.'+side),('finger',e,f,'palm.'+side)]:
                self.bones[name+'.'+side]=(p,r,par)
    def translation(self,clip,t):
        if clip.endswith('Sidestep'):return V((-.32*t,0,0))
        if clip.endswith('Brake'):return V((-.32*(.30-1/30)*(1.5*t-.5*t**3),0,0))
        return V((0,0,0))
    def pose(self,clip,t):
        brake=clip.endswith('Brake')
        step=clip.endswith('Sidestep') or brake
        power=1-smooth(t) if brake else 1
        clock=.4*t if brake else t
        anticipation=wave(t,[(0,0),(.36,1),(.48,1),(.63,0),(1,0)]) if not step else 0
        thrust=wave(t,[(0,0),(.45,0),(.655,1),(.73,1),(1,0)]) if not step else 0
        bob=.010*power*sin(2*tau*clock) if step else .013*anticipation-.027*thrust
        body=xf((0,-.036*thrust,bob))
        poses={'root':M.Identity(4),'body':body}
        stance=[]
        for k,(a,b,c,d,pole,phase) in self.legs.items():
            f=(t+phase+1/30)%1
            g=max(0,(f-.60)/.4)
            x=.32*(f-.3-smooth(g)) if step else 0
            lift=.096*sin(pi*g)**2 if step else 0
            if brake:
                shift=-self.translation(clip,t).x
                p=max(0,(12*t-2)/10)
                x=.32*(phase+1/30-.30)+shift
                lift=0
                if phase:
                    x-=.16*smooth(p)
                    lift=.078*sin(pi*p)**2
            if lift<1e-6: stance.append(k)
            da=body@a
            dc=c+V((x,0,lift))
            db=hinge(da,dc,(a-b).length,(c-b).length,pole)
            poses['merus.'+k]=point(a,b,da,db)
            poses['propus.'+k]=point(b,c,db,dc)
            poses['tip.'+k]=xf((x,0,lift))
        for side,(a,b,c,d,e,f) in self.arms.items():
            s=-1 if side=='R' else 1
            if step:
                alpha=-s*power*(.12+.05*cos(clock*tau))
                beta=.04*power*sin(clock*tau)
                pitch=0
                gape=.04*power*(1+sin(clock*tau))
            elif side=='R':
                alpha=.16*anticipation+.158*thrust
                beta=-.94*anticipation+.51*thrust
                pitch=-.245*anticipation+.048*thrust
                gape=.27*anticipation
            else:
                alpha=-.17*thrust
                beta=.35*thrust
                pitch=-.17*thrust
                gape=.12*anticipation
            arm=body @ around(a,Q((0,0,1),alpha))
            wrist=arm @ around(b,Q((0,0,1),beta) @ Q((1,0,0),pitch))
            palm=wrist @ around(c,Q((0,0,1),-.12*anticipation if side=='R' else 0))
            finger=palm @ around(e,Q((1,0,0),-gape))
            if self.hook and side=='R':
                if step:
                    finger=palm
                else:
                    # Reach, settle on the loop, sweep back toward the wall, release.
                    reach=wave(t,[(0,0),(6/48,-.14),(16/48,1),(24/48,1),(35/48,0),(1,0)])
                    drag=wave(t,[(0,0),(24/48,0),(35/48,1),(39/48,1),(1,0)])
                    lock=wave(t,[(0,0),(16/48,0),(21/48,1),(35/48,1),(39/48,0),(1,0)])
                    arm=body @ around(a,Q((0,0,1),.23*reach+.16*drag))
                    wrist=arm @ around(b,Q((0,1,0),.24*reach-.69*drag) @ Q((1,0,0),.48*reach+.11*drag))
                    palm=wrist @ around(c,Q((0,0,1),-.18*reach+.13*drag))
                    finger=palm @ around(e,Q(self.axis,self.latch*lock))
            poses.update({'arm.'+side:arm,'wrist.'+side:wrist,'palm.'+side:palm,'finger.'+side:finger})
        return poses,stance

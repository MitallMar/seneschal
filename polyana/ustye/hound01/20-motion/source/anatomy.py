"""M2-1 deform model in Blender coordinates. One unit = one metre. Z up, +Y forward."""
import json
from pathlib import Path
from math import *
from mathutils import Vector as V, Quaternion as Q, Matrix as M
from types import SimpleNamespace

DIR=Path(__file__).resolve().parent
FPS=60
LEGS=('FL','FR','HL','HR')
R={k:V(v) for k,v in json.loads((DIR/'rest.json').read_text()).items()}
def v(x=0,y=0,z=0): return V((x,y,z))
def X(a): return Q((1,0,0),radians(a))
def Y(a): return Q((0,1,0),radians(a))
def Z(a): return Q((0,0,1),radians(a))
def side(key): return -1 if key[-1]=='L' else 1
def mirror(p,s): return v(abs(p.x)*s,p.y,p.z)
def spt(name,s): return mirror(R[name],s)
def clamp(t,a=0,b=1):return min(b,max(a,t))
def smooth(t):
    t=clamp(t)
    return t*t*(3-2*t)
def fade(t,a,b):return smooth((t-a)/(b-a))
def shift(r): return v(0,r,0)
def blend(a,b,t):return a+(b-a)*t
def ball(leg):return spt(leg[0].lower()+'ball',side(leg))
def gd(p): return [round(x,7) for x in (p.x,p.z,-p.y)]

# Bones can slide on the trunk and rotate in anatomical space. The paws are
# separate end effectors. This prevents changes of body pitch from moving the pads.
def layout():
    B={'Root':(v(),v(0,.15),None)}
    def center(name,a,b,parent): B[name]=(R[a],R[b],parent)
    center('Pelvis','pelvis','lumbar','Root')
    center('Lumbar','lumbar','ribs','Pelvis')
    center('Ribs','ribs','chest','Lumbar')
    center('Chest','chest','neck','Ribs')
    center('Neck','neck','head','Chest')
    center('Head','head','nose','Neck')
    center('Jaw','jaw','chin','Head')
    for i in range(4): center('Tail'+str(i),'tail'+str(i),'tail'+str(i+1),'Tail'+str(i-1) if i else 'Pelvis')
    for l in 'LR':
        s=side(l)
        def pair(n,a,b,parent):
            B[n+l]=(spt(a,s),spt(b,s),parent)
        p=spt('ear',s)
        B['Ear'+l]=(p,p+v(.025*s,-.08,.063),'Head')
        pair('Scap','scap','shoulder','Chest')
        pair('Arm','shoulder','elbow','Scap'+l)
        pair('Radius','elbow','wrist','Arm'+l)
        pair('Carpus','wrist','fball','Radius'+l)
        pair('PawF','fball','ftoe','Carpus'+l)
        pair('Thigh','hip','knee','Pelvis')
        pair('Shin','knee','hock','Thigh'+l)
        pair('Tarsus','hock','hball','Shin'+l)
        pair('PawH','hball','htoe','Tarsus'+l)
    return B

class Goal:
    def __init__(self,pos,ori=None,ground=False):
        self.p=pos
        self.q=ori or Q()
        self.g=ground

class Frame:
    def __init__(self):
        # local offsets and angles are metres and degrees, all zero in neutral.
        self.root=v()
        self.yaw=self.bank=self.tilt=self.twist=self.hip_turn=self.bend=0
        self.hip=v()
        self.front=v()
        self.neck=self.look=self.head=self.aim=self.roll=self.open=0
        self.tail=self.wag=self.delay=self.wave=self.ears=self.flick=0
        self.slide={leg:0 for leg in LEGS}
        self.goals={leg:Goal(ball(leg),ground=True) for leg in LEGS}
        self.extent={}
        self.collapse=0
        self.support=[]
    def world(self,p):return self.root+Z(self.yaw)@p
    def local(self,p):return Z(-self.yaw)@(p-self.root)
    def pose(self):
        B=layout()
        table={}
        def put(name,p,q):
            table[name]=(p,q)
            return p+q@(B[name][1]-B[name][0])
        def on(name,p):return table[name][0]+table[name][1]@(p-B[name][0])
        def span(name,p,t,base=Q()):
            ab=base@(B[name][1]-B[name][0])
            return put(name,p,ab.rotation_difference(t-p)@base)
        put('Root',v(),Q())
        hip=R['pelvis']+self.hip
        chest=R['chest']+self.front
        mid=hip.lerp(chest,.35)+R['lumbar']-R['pelvis'].lerp(R['chest'],.35)+v(0,0,self.bend)
        ribs=hip.lerp(chest,5/7)+R['ribs']-R['pelvis'].lerp(R['chest'],5/7)+v(0,0,self.bend*.83)
        span('Pelvis',hip,mid,Z(self.hip_turn)@Y(self.tilt))
        span('Lumbar',mid,ribs,Y((self.tilt+self.bank)*.5))
        span('Ribs',ribs,chest,Y(self.bank))
        spine_pitch=degrees(atan2(chest.z-hip.z,chest.y-hip.y)-atan2(.054,.7))
        q=Z(self.twist)@Y(self.bank)@X(spine_pitch*.44+self.neck*.3)
        neck=put('Chest',chest,q)
        h=put('Neck',neck,Z(self.look)@Y(.5*self.bank+.25*self.roll)@X(self.neck))
        hq=Z(self.aim)@Y(self.roll)@X(self.head-9)
        put('Head',h,hq)
        put('Jaw',on('Head',R['jaw']),hq@X(-self.open))
        for l in 'LR':
            p=on('Head',spt('ear',side(l)))
            put('Ear'+l,p,hq@X(self.ears+side(l)*self.flick)@Y(side(l)*self.ears*.27))
        p=on('Pelvis',R['tail0'])
        for i in range(4):
            q=Z(self.wag+self.delay*i/3)@Y(self.tilt*.65)@X(self.tail+self.wave*i/3)
            p=put('Tail'+str(i),p,q)
        for leg,goal in self.goals.items():
            f=leg[0]=='F'
            l=leg[-1]
            sg=side(l)
            names=('Arm','Radius','Carpus') if f else ('Thigh','Shin','Tarsus')
            upper,lower,heel=[n+l for n in names]
            joint='shoulder' if f else 'hip'
            base='Chest' if f else 'Pelvis'
            u=on(base,spt(joint,sg))
            # The scapula rides over the rib cage while the pelvis turns.
            rel=goal.p-ball(leg)
            swing=clamp(rel.y,-.45,.45)
            u+=v((.008 if f else .004)*sg*abs(swing)+.1*rel.x,(.185 if f else .095)*swing+self.slide[leg],.017*abs(swing))
            fold=fade(rel.z,0,.12)
            if f:
                withdrawal=fade(rel.y,.05,-.265)*fold
                u+=v(0,-.055*withdrawal,.058*withdrawal)
            qa=goal.q
            toe=goal.p
            put('Paw'+leg,toe,qa)
            # Fold the carpus on lift, extend the hock before rear push-off.
            lift=clamp(rel.z/(.24 if f else .25))
            pitch=swing*(69 if f else 94)+lift*(-31 if f else -16)
            if f:
                # The last third of a reach unfolds through the wrist.
                pitch=blend(pitch,40,fade(rel.y,.27,.68))
                pitch=max(pitch-20*withdrawal,-68)
            else:
                pitch+=fold*fade(line.z,-.69,-.38)*37
            line=toe-u
            hp=B[heel][1]-B[heel][0]
            orient=Q((0,1,0),clamp(-line.x*1.24,-.39,.39))@X(pitch)
            hv=orient@hp
            a=(B[upper][1]-B[upper][0]).length
            b=(B[lower][1]-B[lower][0]).length
            # A soft reach limit: uncurl the heel first, then slide the girdle.
            tension=fade((line-hv).length,a+b-.109,a+b-.005)
            hv=hv.lerp(line.normalized()*hp.length,.87*tension).normalized()*hp.length
            distal=toe-hv
            ray=distal-u
            extra=max(0,ray.length-(a+b-.009))
            self.extent[leg]=extra
            if extra>0: u+=ray.normalized()*extra
            if f:span('Scap'+l,on('Chest',spt('scap',sg)),u)
            ray=distal-u
            d=max(abs(a-b)+.002,ray.length)
            axis=ray.normalized()
            rest_ray=(B[heel][0]-B[upper][0]).normalized()
            bend=B[lower][0]-B[upper][0]
            pole=(bend-rest_ray*rest_ray.dot(bend)).normalized()
            perp=(pole-axis*axis.dot(pole)).normalized()
            x=(a*a-b*b+d*d)/(2*d)
            k=u+axis*x+perp*sqrt(max(a*a-x*x,0))
            span(upper,u,k)
            span(lower,k,distal)
            span(heel,distal,toe)
        self.bind=B
        self.result=table
        self.mapped=on
        return table

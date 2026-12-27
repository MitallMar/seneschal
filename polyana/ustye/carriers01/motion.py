"""Family driver. Blender metres, looking down -Y, R on -X. External motion is never baked twice."""
import json,sys,math
from pathlib import Path
from math import sin,cos,pi,tau,sqrt
from mathutils import Vector as V, Matrix as M, Quaternion as Q

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"shift26/20-motion/ready/F01/движение/v02/src"
sys.path.insert(0,str(BASE))
from crab import hinge,point,xf,around,smooth,wave
from surface import X,Y,Z
HZ=30
I=M.Identity(4)
def read(f):
    return json.loads(Path(f).read_text(encoding="utf-8-sig"))
def write(f,obj):
    Path(f).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")
def mix(t,a,b):
    return smooth((t-a)/(b-a))
def lerp(a,b,t):
    return a+(b-a)*t
def pose_at(src,dst,q):
    return xf(dst,q)@xf(-src)
def world_axes(x,y,z):
    return Q(Z,math.radians(z))@Q(Y,math.radians(y))@Q(X,math.radians(x))
def path_frame(delta,yaw):
    return xf(V(delta),Q(Z,yaw))

class Family:
    def __init__(self,profile,source):
        self.spec=profile
        self.id=profile["key"]
        self.w=profile["width"]
        self.h=profile["height"]
        self.home=V((0,0,self.h*.48))
        self.legs={}
        self.arms={}
        self.bones={"root":(V((0,0,0)),V((0,.15,0)),None),
                    "body":(self.home,self.home+Y*.23,"root")}
        self.donor=read(source)
        self.stride=profile["stride"]
        self.step=profile["step"]
        self.brake=int(self.step*.4)
        assert self.brake==self.step*.4
        self.clips={}
        self.events={}
        self.bias={}
        self.clip("Idle",profile["idle"])
        for side in "RL":
            self.clip("Step"+side,self.step)
            self.clip("Brake"+side,self.brake)
        for s,side in [(-1,"R"),(1,"L")]:
            for i,(ax,ay,az,hx,hy,hz,dx,dy,knee) in enumerate(profile["leg"]):
                k=side+str(i+1)
                foot=self.donor["feet"]["tip."+k]
                self.bias[k]=foot["phase_offset"]
                a=V((s*ax,ay,az))
                d=V((s*dx,dy,0))
                c=V((s*hx,hy,hz))
                pole=V((s*.18,[.08,.04,.05,.10][i],1.))
                b0=a.lerp(c,.52)
                pre=V((b0.x,b0.y,knee))
                b=hinge(a,c,(pre-a).length,(pre-c).length,pole)
                self.legs[k]=(a,b,c,d,pole)
                for n,p,q,parent in [("merus",a,b,"body"),("propus",b,c,"merus."+k),("tip",c,d,"propus."+k)]:
                    self.bones[n+"."+k]=(p,q,parent)
            a,b,c,d,e,f=self.origin(side)
            self.arms[side]=(a,b,c,d,e,f)
            for n,p,q,parent in [("arm",a,b,"body"),("wrist",b,c,"arm."+side),
                                 ("palm",c,d,"wrist."+side),("finger",e,f,"palm."+side)]:
                self.bones[n+"."+side]=(p,q,parent)
        self.actions()
        self.verify_phase()
        assert len(self.bones)==34

    def clip(self,suffix,n,events=()):
        name=self.id+"_"+suffix
        self.clips[name]=n
        self.events[name]=dict(events)

    def verify_phase(self):
        # Check the continuous extension of the foot trajectories at every F01 key.
        err=0.
        for clip,values in self.donor["actions"].items():
            for j,row in enumerate(values):
                for name,v in row.items():
                    dx,lift,_=self.phase(name[4:],j/(len(values)-1),clip.endswith("Brake"),"R",.32,.096,.078)
                    err=max(err,(V(v)-V((dx,0,lift))).length)
        assert err<.000005,err
        self.source_error=err*1000

    def phase(self,k,u,braking,leading,dist,h1,h2):
        s=1 if leading=="R" else -1
        key=k if s==1 else ("R" if k[0]=="L" else "L")+k[1]
        bias=self.bias[key]
        if braking:
            v=max(0,(12*u-2)/10) if bias>.5 else 0
            x=dist*(bias-.30+4/15*(1.5*u-.5*u**3)-.5*smooth(v))
            return s*x,h2*sin(pi*v)**2,not (0<v<1)
        f=(u+bias+1.e-10)%1
        v=max(0,(f-.6)/.4)
        return s*dist*(f-.3-smooth(v)),h1*sin(pi*v)**2,v<=1.e-8 or v>=1.-1.e-8

    def step_phase(self,k,u,clip):
        return self.phase(k,u,"Brake" in clip,clip[-1],self.stride,*self.spec["lift"])

    def path(self,clip,u):
        dx=0.
        if self.walk(clip):
            dx=self.stride*(-1 if clip.endswith("R") else 1)
            dx*=u if "Step" in clip else (4/15)*(1.5*u-.5*u**3)
        return V((dx,0,0)),0.

    def walk(self,clip):
        return "Step" in clip or "Brake" in clip

    def foot(self,k,clip,u):
        if not self.walk(clip):
            return V((0,0,0)),True
        x,z,stay=self.step_phase(k,u,clip)
        return V((x,0,z)),stay

    def attitude(self,clip,u):
        if self.walk(clip):
            brake="Brake" in clip
            t=.4*u if brake else u
            fade=1-smooth(u) if brake else 1.
            s=1 if clip[-1]=="R" else -1
            q=world_axes(.7*fade*sin(tau*2*t),s*2*fade*sin(tau*t),s*1.35*fade*sin(tau*t))
            shift=V((s*.019*sin(tau*t),.011*sin(2*tau*t),.018*sin(tau*2*t)))*fade
            return pose_at(self.home,self.home+shift,q),fade*sin(tau*t)
        if clip.endswith("Idle"):
            breath=sin(tau*u)
            delta=V((.003*breath,.007*breath,.011*breath))
            return pose_at(self.home,self.home+delta,world_axes(-.6*breath,.5*breath,0)),.38*breath
        return I.copy(),0.

    def pose(self,clip,u):
        body,swing=self.attitude(clip,u)
        motion={"root":I.copy(),"body":body}
        contacts=[]
        for k,(a,b,c,d,pole) in self.legs.items():
            ds,down=self.foot(k,clip,u)
            aa=body@a
            cc=c+ds
            bb=hinge(aa,cc,(b-a).length,(b-c).length,pole)
            assert (bb-aa).cross(cc-aa).length>.025
            motion["merus."+k]=point(a,b,aa,bb)
            motion["propus."+k]=point(b,c,bb,cc)
            motion["tip."+k]=xf(ds)
            if down:
                contacts.append("tip."+k)
        for side,(a,b,c,d,e,f) in self.arms.items():
            aa=body@a
            cc,rot,grip,pole=self.tool(side,clip,u,body,swing)
            bb=hinge(aa,cc,(b-a).length,(b-c).length,pole)
            assert (bb-aa).cross(cc-aa).length>.025
            palm=pose_at(c,cc,rot)
            motion["arm."+side]=point(a,b,aa,bb)
            motion["wrist."+side]=point(b,c,bb,cc)
            motion["palm."+side]=palm
            motion["finger."+side]=palm@around(e,grip)
        return motion,contacts

    def chains(self):
        pairs=[["Idle","Idle"]]
        for side in "RL":
            move,stop="Step"+side,"Brake"+side
            pairs.extend([(move,move),(move,stop),(stop,"Idle")])
        for k in self.clips:
            name=k.split("_")[1]
            if not self.walk(k) and name!="Idle":
                pairs.extend([("Idle",name),(name,"Idle"),("BrakeR",name),("BrakeL",name)])
        return [[self.id+"_"+s for s in pair] for pair in pairs]

def animal(key,folder):
    import importlib
    klass=importlib.import_module(key.lower()).Creature
    return klass(read(HERE/(key+".json")),folder/"source/step.json")

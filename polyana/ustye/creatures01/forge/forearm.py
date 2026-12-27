"""M3 adapter. Build all IK targets in world metres. Motion arrays are deformation matrices."""
import numpy as np
from .actions import (EYE, UP, B2G, apply, act, unit, hinge, hold_point, intervals, keys, path, pose,
                      ramp, rotate, segment, smooth, stages, transfers)
from .card import joins
from .io_core import require

X,Y = EYE[:2]
PI = np.pi


def mirrored(vec, side):
    return np.asarray(vec)*[side,1,1]


def plane(a,b,c):
    return unit(np.cross(b-a,c-a))


class Forearm:
    def __init__(self, spec):
        self.spec = spec
        s = spec["size"]
        self.scale = np.array([s["girth"],s["length"]/3.12,s["height"]/1.72])
        self.bones, self.limbs = {}, {}
        for name,(parent,head,tail,kind,deg) in spec["joints"].items():
            self.add(name,parent,self.scale*head,self.scale*tail,kind,deg)
        if "tail_tip" in self.bones:
            require(self.bones["tail_tip"]["parent"]=="tail" and
                    self.bones["tail"]["tail"]==self.bones["tail_tip"]["head"],"distal tail attachment")
        for k,cohort in spec["contacts"].items():
            row = spec["limbs"][k[1:]]
            side = 1 if k.startswith("L") else -1
            base = mirrored(row["base"],side)*self.scale
            sole = mirrored(row["sole"],side)*self.scale*[s["stance"],1,1]
            ankle = sole+row["ankle"]*self.scale
            pole = mirrored(row["pole"],side)
            lengths = np.array(row["lengths"])*(0.71*self.scale[2]+.29*self.scale[0])
            flex = row["flex"]
            elbow = hinge(base,ankle,*lengths,pole,flex)
            self.limbs[k] = (base,elbow,ankle,sole,pole,side,lengths,row,cohort)
            self.add("upper."+k,row["parent"],base,elbow,"ball",88)
            self.add("lower."+k,"upper."+k,elbow,ankle,"flex",100)
            self.add("foot."+k,"lower."+k,ankle,sole,"plant",117)
        tool = spec["tool"]
        self.points = {"edge":self.scale*tool["edge"]}
        if tool["type"]=="bowl":
            self.points["seat"] = self.scale*tool["seat"]
            for side,label in [(-1,"R"),(1,"L")]:
                self.points["tusk."+label] = self.scale*mirrored(tool["horn"],side)
        else:
            require(tool["type"]=="wedge", "tool")
        require(tool["bone"] in self.bones, "tool owner")

    def add(self, name,parent,a,b,kind,angle):
        require((parent is None or parent in self.bones) and name not in self.bones, "bone tree")
        self.bones[name] = dict(parent=parent,head=a.tolist(),tail=b.tolist(),axis=unit(b-a).tolist(),
                                dof=kind,max_deg=angle)

    def home(self, name):
        return np.array(self.bones[name]["head"])

    def sample(self, name, stride=1):
        cfg = self.spec
        n,start,end = cfg["clips"][name]
        f = np.arange(n*stride+1,dtype=float)/stride
        u = f/n
        special = name==cfg["action"]["clip"]
        event = cfg["action"]["events"] if special else {}
        l = cfg["trigger"]
        scale = self.scale
        eye = np.broadcast_to(np.eye(4),(len(u),4,4)).copy()
        route = eye.copy()
        yaw = 0*u
        # The charge begins and ends with the shoulders and forefeet set wide.
        drive = name=="Drive"
        motion = cfg["travel"].get(name)
        brace = (smooth((u-.05)/.84) if name=="Brace" else 1.-smooth((u-.70)/.3)
                 if special else (1. if drive else 0.)+0*u)
        rest = (np.sin(2*PI*u)*np.sin(PI*u)**2 if name=="Idle" else u*0)
        roll = bounce = lean = sway = u*0
        if motion:
            count = motion["swings"]
            require(n%count==0, "integer keys per swing")
            tick = u*count
            shift = np.array([0.,-motion.get("advance",0.),0.])
            angle = np.deg2rad(motion.get("turn",0.))
            ease = motion["ease"]
            v = ramp(tick,count,ease)
            route = path(v,shift,angle)
            yaw = v*angle
            strength = smooth(tick)*smooth(count-tick)
            sign = -1 if angle>0 else 1
            roll = .035*sign*np.sin(PI*tick)*strength
            sway = (.025 if drive else .046)*sign*np.sin(PI*tick+.3)*strength
            bounce = (.042 if drive else .026)*np.sin(2*PI*tick-.7)*strength
            lean = (.046 if drive else .018)*strength
        high = press = shock = 0*u
        if special and name=="Strike":
            high = keys(f, [(0,0),(event["wind"],1),(event["hit"],0),(n,0)])
            press = keys(f, [(0,0),(22,-.28),(43,1),(55,.72),(68,1.08),(80,.8),(95,-.35),(n,0)])
            shock = keys(f, [(0,0),(43,0),(46,1),(52,-.4),(62,.27),(70,0),(n,0)])
        if special and name=="Lift":
            high = keys(f, [(0,0),(53,0),(80,1),(87,.94),(107,.33),(n,0)])
            press = keys(f, [(0,0),(28,.87),(39,1),(53,1.1),(80,-.48),(92,-.22),(118,0),(n,0)])
        offset = np.stack((sway,.076*brace+.047*high-l["press"]*press-lean,
                           .018*rest-.058*brace+bounce-.04*press+.076*high-.011*shock),axis=1)*scale
        hips = self.home("hips")
        hip_r = rotate(Y,-roll*.7)@rotate(UP,-.42*roll)@rotate(X,-.042*high+.02*brace)
        m = {"root":eye,"hips":pose(hip_r,hips,hips+offset)}
        spine = self.home("chest")
        chest_r = rotate(X,.015*brace+.25*lean-.088*high+.016*shock)@rotate(Y,roll)@rotate(UP,roll*.37)
        m["chest"] = pose(chest_r,spine,apply(m["hips"],spine))
        pivot = self.home("wedge")
        head_pitch = l["tilt"]*brace-.019*rest-.24*high+.017*press
        if special and name=="Lift":
            head_pitch = keys(f,[(0,l["tilt"]),(28,.158),(39,.149),(53,.151),(80,-.52),
                                 (87,-.47),(107,-.17),(n,0)])
        head_r = rotate(X,head_pitch)@rotate(UP,.022*rest)@rotate(Y,roll*.58)
        neck = apply(m["chest"],pivot)
        if special and name=="Strike":
            # The wedge stays down as weight travels forward, before the pull back.
            tip = self.points["edge"]
            goal = np.array([0,-1.815,.053])*scale
            hold = smooth((f-24)/19)*(1-smooth((f-80)/15))
            constrained = hold_point(head_r,tip,goal)
            neck = neck+(apply(constrained,pivot)-neck)*hold[:,None]
        m["wedge"] = pose(head_r,pivot,neck)
        jaw = self.home("jaw")
        m["jaw"] = m["wedge"] @ pose(rotate(X,.013*rest+.017*high),jaw,jaw)
        tail = self.home("tail")
        m["tail"] = m["hips"] @ pose(rotate(UP,.29*rest+4*roll)@rotate(X,-.18*brace-.24*high),tail,tail)
        if "tail_tip" in self.bones:
            tip=self.home("tail_tip")
            flex=np.deg2rad(self.bones["tail_tip"]["max_deg"])*(.40*rest+5*roll-.28*high)
            m["tail_tip"]=m["tail"] @ pose(rotate(UP,flex),tip,tip)
        on = {}
        for k,(a,b,c,d,pole,side,lengths,row,cohort) in self.limbs.items():
            first = k[1:]=="1"
            planted = np.ones(len(f),bool)
            delta = eye.copy()
            spread = (l["spread"]*scale[0]*side) if first else 0.
            if motion:
                group = (1-cohort if angle>0 else cohort)
                delta,planted,_ = transfers(tick,count,group,d,shift,angle,motion["rise"]*scale[2],ease=ease)
                if drive:
                    delta[:,:3,3] += act(delta[:,:3,:3],X*spread)
            elif first and (name=="Brace" or special):
                t = np.clip((u-.10-.36*cohort)/.34,0,1) if not special else np.clip((u-.71-.142*cohort)/.14,0,1)
                delta[:,0,3] = spread*(smooth(t) if not special else 1-smooth(t))
                delta[:,2,3] = (.066 if not special else .045)*np.sin(t*PI)**2
                planted = (t<1e-8)|(t>1-1e-8)
            on["foot."+k] = planted
            A = apply(m[row["parent"]],a)
            C = apply(delta,c)
            flex = pole+brace[:,None]*([side*.32,0,-.17] if first else np.zeros(3))
            B = hinge(A,C,*lengths,flex,row["flex"])
            rest_p, p = plane(a,b,c),plane(A,B,C)
            m["upper."+k] = segment(a,b,A,B,rest_p,p)
            m["lower."+k] = segment(b,c,B,C,rest_p,p)
            m["foot."+k] = delta
        return np.stack([m[k] for k in self.bones],1),route,yaw,on

    def build(self):
        spec = self.spec
        fps, hz = spec["rate"]["bake"],spec["rate"]["measure"]
        meta = dict(spec=spec, bones=self.bones, points={k:v.tolist() for k,v in self.points.items()},clips={})
        poses = {}
        for name,(n,start,end) in spec["clips"].items():
            mats,route,yaw,masks = self.sample(name,hz//fps)
            poses[name] = mats[::hz//fps].copy()
            ts = np.arange(len(route))/hz
            xyz = route[:,:3,3]@B2G.T
            roots = np.stack([xyz[:,0],xyz[:,2],yaw],1)
            events = spec["action"]["events"] if name==spec["action"]["clip"] else {}
            meta["clips"][name] = {"from":start,"to":end,"frames":n,"duration":n/fps,"events":events,
                "root":np.round(roots,9).tolist(), "contacts":{k:stages(v,ts) for k,v in masks.items()}}
        meta["joins"] = joins(meta["clips"])
        return meta,poses

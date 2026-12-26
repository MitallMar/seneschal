"""All profiles share joint names. Values in landmarks.json are thousandths of stature."""
import json, math
from pathlib import Path
import numpy as np
from mathutils import Matrix as M,Vector as V,Quaternion as Q
DATA=json.loads((Path(__file__).parent/'landmarks.json').read_text('utf8'))
SIDES={-1:'.R',1:'.L'}
DIGITS='Thumb Index Middle Ring Pinky'.split()
def frame(w,e,s):
    z=(e-w).normalized()
    y=(V((-s,0,0))-z*(-s*z.x)).normalized()
    x=s*y.cross(z)
    return M((x,y,z)).transposed()
class Person:
    def __init__(self,name,edition=2):
        self.edition=edition
        self.name=name
        self.d=d=DATA[name]
        self.h=h=d['height']
        self.joints={}
        self.bones={}
        def joint(k,a):
            self.joints[k]=V(a)*(h/1000)
            return self.joints[k]
        def bone(key,head,tail,parent=None):
            if isinstance(head,str):head=self.joints[head]
            if isinstance(tail,str):tail=self.joints[tail]
            assert parent is None or parent in self.bones
            self.bones[key]=(head,tail,parent)
        ny,nz,hz=d['neck']
        joint('floor',[0,0,0])
        joint('hips',[0,d['hip'][1],d['hip'][2]])
        joint('back',[0,16,608])
        joint('ribs',[0,20,692])
        joint('sternum',[0,ny,767])
        joint('neck',[0,ny,nz]);joint('skull',[0,ny-12,hz])
        bone('Root','floor',V((0,-.08*h,0)))
        bone('Pelvis','hips','back','Root')
        bone('Spine','back','ribs','Pelvis')
        bone('Ribs','ribs','sternum','Spine')
        bone('Chest','sternum','neck','Ribs')
        bone('Neck','neck','skull','Chest')
        bone('Head','skull',V((0,0,.992*h)),'Neck')
        for s,t in SIDES.items():
            def add(name,a):return joint(name+t,(s*a[0],*a[1:]))
            sh,e,w,hp,k,a=[add(k,d[k]) for k in ('shoulder','elbow','wrist','hip','knee','heel')]
            c=add('collar',[25,ny-14,nz-43]);toe=add('ball',[d['heel'][0]+9,-52,22])
            bone('Thigh'+t,hp,k,'Pelvis')
            bone('Shin'+t,k,a,'Thigh'+t)
            bone('Foot'+t,a,toe,'Shin'+t)
            bone('Toe'+t,toe,toe+V((s*.005,-.05,-.009))*h,'Foot'+t)
            bone('Clavicle'+t,c,sh,'Chest')
            bone('UpperArm'+t,sh,e,'Clavicle'+t)
            bone('Forearm'+t,e,w,'UpperArm'+t)
            if edition>=2:bone('Elbow'+t,e,e.lerp(w,.19),'UpperArm'+t)
            bone('Turn'+t,e.lerp(w,.38),w,'Forearm'+t)
            middle=add('knuckle',d['fingers'][2][:3])
            bone('Hand'+t,w,middle,'Turn'+t)
            bone('Sleeve'+t,w,w.lerp(e,.4),'Turn'+t)
            centre=V(d['fingers'][2][:3]);centre.x*=s
            grip=centre*(h/1000)+V((-s*28,-3,-5))*(h/1810)
            bone('Grip'+t,grip,grip+V((0,-.03*h,0)),'Hand'+t)
            for i,coords in enumerate(d['fingers']):
                q=[V((s*coords[j],coords[j+1],coords[j+2]))*(h/1000) for j in (0,3,6)]
                q.insert(2,q[1].lerp(q[2],.54))
                parent='Hand'+t
                for j in range(3):
                    name=DIGITS[i]+str(j+1)+t
                    bone(name,q[j],q[j+1],parent)
                    parent=name
    def arm(self,s):
        return [self.joints[n+SIDES[s]] for n in ('shoulder','elbow','wrist')]
    def mount(self,s):
        sh,e,w=self.arm(s)
        m=frame(w,e,s).to_4x4()
        m.translation=w*.001
        return m
    def spec(self):
        return dict(body=self.name,id='DI-%04d@p2/master'%self.d['id'],height_mm=self.h,
            axes='mm / +Z up / face -Y / left +X',
            joints={k:list(v) for k,v in self.joints.items()},
            bones={k:dict(head=list(a),tail=list(b),parent=p) for k,(a,b,p) in self.bones.items()},
            mounts_m={t:np.array(self.mount(s)).tolist() for s,t in SIDES.items()})

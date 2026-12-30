"""Articulated M4. Internal positions in mm, glTF +Y up, +Z forward, left +X."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import vanes as v
from vanes import normal,fade,homogeneous,MIRROR,ROOT,PIVOT,ZERO

LEGS={
    'Fore':[(91,-46,88),(120,-92,104),(137,-132,119),(135,-154,125),(112,-154,154)],
    'Mid': [(126,-42,-43),(175,-88,-53),(192,-132,-62),(192,-155,-56),(167,-155,-18)],
    'Rear':[(85,-45,-202),(123,-91,-249),(136,-132,-274),(136,-155,-268),(138,-154,-241)]
}
JOINTS=['Coxa','Shin','Tarsus','Hook']
CENTRAL={
    'Root':(None,(0,-168,0),(0,-168,-72)),
    'Thorax':('Root',(0,0,0),(0,0,112)),
    'Neck':('Thorax',(0,1,111),(0,3,150)),
    'Head':('Neck',(0,3,150),(0,0,247)),
    'Abdomen':('Thorax',(0,-42,-157),(0,-74,-22)),
    'Belly':('Abdomen',(0,-74,-22),(0,-96,105)),
    'Sheath':('Belly',(0,-96,105),(0,-108,202)),
    'Sting':('Sheath',(0,-108,202),(0,-149,260)),
}
CLIPS={'Unfurl':216,'Guard':156,'Left':216,'Right':216}
RATE=60

def reflect(side):
    return MIRROR if side=='.R' else np.eye(3)

def orient(start,end):
    y=normal(end-start)
    up=np.array([0.,1.,0.]) if abs(y[1])<.94 else np.array([0.,0.,1.])
    x=normal(np.cross(y,up));z=np.cross(x,y)
    return np.stack((x,y,z),axis=-1)

def inverse(m):
    q=m[...,:3,:3].swapaxes(-1,-2)
    return homogeneous(q,-(q@m[...,:3,3:])[...,0])

def axis(x=0,y=0,z=0):
    a=np.stack(np.broadcast_arrays(x,y,z),axis=-1)
    return Rotation.from_euler('XYZ',a.reshape(-1,3),degrees=True).as_matrix().reshape(a.shape[:-1]+(3,3))

def bell(t,c,r):
    return np.exp(-((t-c)/r)**2)

def crest(t,c,r):
    return np.where(abs(t-c)<r, .5+.5*np.cos((t-c)*np.pi/r),0.)

def cycle(a):
    s=np.linspace(0,1,len(a))
    return a-((1-s)*a[0]+s*a[-1])

class Rig:
    def __init__(self,src):
        self.fan=fan=v.Fan(src)
        self.cover_rest=v.lid_motion(fan.motion[0,ZERO,0])
        self.cap_bind=self.cover_rest@homogeneous(np.eye(3),-PIVOT)
        self.names=[];self.parent=[];self.p=[];self.tip=[];self.kind=[]
        for label,(prev,p,tip) in CENTRAL.items():
            self.add(label,prev,p,tip,'Axis')
        for side in ['.L','.R']:
            S=reflect(side)
            def add(name,prev,p,tip,kind):
                self.add(name+side,prev,S@np.asarray(p),S@np.asarray(tip),kind)
            add('Jaw','Head',(63,-43,185),(25,-60,254),'Bite')
            for pos,points in LEGS.items():
                prev='Thorax'
                for j,part in enumerate(JOINTS):
                    label=pos+'.'+part
                    add(label,prev,points[j],points[j+1],'Legs')
                    prev=label+side
            add('Cover','Thorax',self.cover_rest[:3,3],self.cap_bind[:3,:3]@[68,123,-176]+self.cap_bind[:3,3],'Case')
            add('Wing','Thorax',ROOT,fan.centres[fan.labels.index('Median.01')],'Wing')
            for ray in v.NAMES:
                children=[i for i,label in enumerate(fan.labels) if label.startswith(ray+'.')]
                group='Veins' if ray in ('Spear','Median','Hind') else 'Folds'
                prev=ray+'.00'+side
                add(ray+'.00','Wing'+side,ROOT,fan.centres[children[0]],group)
                for k,i in enumerate(children):
                    p=fan.centres[i]
                    if k+1<len(children):tip=fan.centres[children[k+1]]
                    else:tip=p+normal(p-fan.centres[children[k-1]])*9.
                    add(fan.labels[i],prev,p,tip,group)
                    prev=fan.labels[i]+side
        self.p=np.array(self.p);self.tip=np.array(self.tip)
        self.parent=np.array(self.parent)
        self.frame=homogeneous(np.array([orient(a,b) for a,b in zip(self.p,self.tip)]),self.p)
        self.bind=inverse(self.frame)
        self.local=self.relative(self.frame)
        self.map={k:i for i,k in enumerate(self.names)}
        self.sides=np.array([self.map.get(name[:-2]+('.L' if name.endswith('.R') else '.R'),i)
            if name.endswith(('.L','.R')) else i for i,name in enumerate(self.names)])
        assert np.all(self.sides[self.sides]==np.arange(len(self.names)))
        assert np.max(abs(self.p[self.sides]-self.p@MIRROR))<1.e-7

    def add(self,label,prev,p,tip,kind):
        assert label not in self.names
        self.names.append(label);self.parent.append(-1 if not prev else self.names.index(prev))
        self.p.append(np.array(p,dtype=float));self.tip.append(np.array(tip,dtype=float))
        self.kind.append(kind)

    def relative(self,m):
        out=m.copy()
        out[...,1:,:,:]=inverse(m[...,self.parent[1:],:,:])@m[...,1:,:,:]
        return out

    def motion(self,name):
        count=CLIPS[name]+1
        t=np.linspace(0,1,count);d=self.fan
        hold=name=='Guard'
        I=np.eye(4);world=np.broadcast_to(I,(count,len(self.names),4,4)).copy()
        def local(key,r,off=0):
            j=self.map[key];p=self.p[j]
            a=homogeneous(r,p+off-r@p)
            world[:,j]=world[:,self.parent[j]]@a
        def attach(key,A):
            world[:,self.map[key]]=world[:,self.map['Thorax']]@A
        if hold:
            glance=crest(t,.28,.25)-.72*crest(t,.69,.27)
            bite=crest(t,.41,.202)+.52*crest(t,.701,.12)
            recoil=crest(t,.53,.215)
            local('Thorax',axis(2.6*glance,4*glance,-3*glance),
                np.stack([4*glance,7*recoil,6*bite],axis=1))
            local('Neck',axis(-.8*glance,1.3*glance,1.1*bite))
            local('Head',axis(1.7*bite,3.8*glance,1.8*glance))
            local('Abdomen',axis(1.5*recoil))
            local('Belly',axis(2.0*recoil))
            local('Sheath',axis(5.5*recoil))
            local('Sting',axis(13*recoil,5*glance))
        else:
            lid,lift,press,free=d.motion[0].T
            follow=cycle(crest(t,.42,.15)-.56*crest(t,.622,.14))
            wave=np.sin(t*4*np.pi)
            roll=2.2*np.sin(t*np.pi*2)*free-1.6*cycle(lift-d.motion[1,:,1])
            local('Thorax',axis(cycle(3.1*press-6.2*lift-2.6*free+.5*wave),0,roll),
                  np.stack([0*t,cycle(-13*press+17*lift+7*free+2*wave),0*t],axis=1))
            local('Neck',axis(-.9*follow))
            local('Head',axis(2.1*follow,-1.2*wave,.9*free))
            local('Abdomen',axis(.72*follow+.4*wave))
            local('Belly',axis(1.5*follow-.48*wave))
            local('Sheath',axis(2.1*free+2.0*follow))
            local('Sting',axis(5.6*free-4*follow))
            bite=.27*crest(t,.35,.17)+.18*crest(t,.82,.16)
        for k,side in enumerate(['.L','.R']):
            S=reflect(side)
            def pair(key,r):
                local(key+side,S@r@S)
            pair('Jaw',axis(1.8*bite,11*bite,-2*bite))
            for n,pos in enumerate(LEGS):
                if hold:
                    action=crest(t,.324+.065*n+.038*k,.23)+.71*crest(t,.72-.03*n+.02*k,.155)
                    fanout=action*[1.15,.85,.58][n]
                else:
                    s=t-.021*n-.012*k
                    action=fade(s,.20,.43)-fade(s,.63,.914)
                    fanout=action-.41*crest(s,.132,.102)+.25*crest(s,.55,.09)
                pair(pos+'.Coxa',axis([6.,1.,-5.][n]*fanout,2*fanout,6*fanout))
                pair(pos+'.Shin',axis([-13.,-8.,6.][n]*action,1.5*action,8.5*action))
                pair(pos+'.Tarsus',axis([9.,10.,10.][n]*fanout,0,-13*fanout))
                pair(pos+'.Hook',axis(-17*action,6*action,8*action))
            active=name in ('Unfurl','Left' if not k else 'Right')
            ids=np.arange(count) if active else np.zeros(count,int)
            # Fixed rest endpoints make all exported test actions interchangeable.
            ids[-1]=0
            aa=d.motion[k,ids,0]
            m=v.lid_motion(aa)
            def refl(A):
                H=np.diag([-1.,1.,1.,1.]) if k else I
                return H@A@H
            attach('Cover'+side,refl(m@inverse(self.cover_rest)))
            poses=d.matrices[ids+k*217]
            for i,label in enumerate(d.labels):
                attach(label+side,refl(poses[:,i]))
                if label.endswith('.01'):
                    u=d.frames[ids+k*217,i,:3,3]-ROOT
                    r=v.basis(u)@v.basis(d.centres[i]-ROOT).T
                    attach(label[:-1]+'0'+side,refl(homogeneous(r,ROOT-r@ROOT)))
        assert np.max(abs(world[0]-world[-1]))<1.e-7
        return world

    def keys(self,name):
        world=self.motion(name)
        return self.relative(world@self.frame)

if __name__=='__main__':
    root=Path(sys.argv[1])
    rig=Rig(root/'source')
    print('bones',len(rig.names))
    for clip in CLIPS:
        q=rig.keys(clip)
        change=np.max(abs(q[:,:,:3,3]-rig.local[:,:3,3]),axis=(0,2))
        print(clip,'moving origins',[(rig.names[i],round(change[i],4)) for i in np.flatnonzero(change>.0001)][:12],
            'loop',np.max(abs(q[0]-q[-1])))

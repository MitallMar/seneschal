"""Retain each authored glTF byte stream. Animation math in Blender metres and Z-up."""
from pathlib import Path
import math,sys,copy,json,struct
import numpy as np
from scipy.spatial.transform import Rotation as R
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'kosohod01'))
from core import read,write,digest,source,decode,buf,bones,ROT,tr,mv,norm,unit
KEYS=('K01','K02','K03','K04')
SCALE=dict(zip(KEYS,[1.5,1.38,1.,1.]))
ID=dict(zip(KEYS,['DI-0004@slate01','DI-0005@ford01','DI-0006@motion01','DI-0007@motion01']))
TITLES=dict(zip(KEYS,['Осыпник','Перевозчик','Колун','Створник']))
X,Y,Z=np.eye(3)
I=np.eye(4)
pi=np.pi

def m4(q,p):
    x=np.broadcast_shapes(np.shape(q)[:-2],np.shape(p)[:-1])
    out=np.broadcast_to(I,(*x,4,4)).copy()
    out[...,:3,:3]=q
    out[...,:3,3]=p
    return out

C=m4(ROT,np.zeros(3))
def transform(m,p):
    return mv(m[...,:3,:3],p)+m[...,:3,3]

def turn(axis,degrees):
    deg=np.asarray(degrees)
    return R.from_rotvec((np.deg2rad(deg)[...,None]*axis).reshape(-1,3)).as_matrix().reshape(*deg.shape,3,3)

def orient(x=0,y=0,z=0):
    return turn(Z,z)@turn(Y,y)@turn(X,x)

def rotate(a,q,d=X*0):
    return m4(q,a+d-mv(q,a))

def ease(x):
    t=np.clip(x,0.,1.)
    return t*t*(3.-2.*t)

def ramp(frame,start,end):
    return ease((frame-start)/(end-start))

def curve(t,*landmarks):
    v=np.full_like(t,float(landmarks[0][1]),dtype=float)
    for (a,y),(b,z) in zip(landmarks,landmarks[1:]):v+=(z-y)*ramp(t,a,b)
    return v

def align(v,w):
    v,w=unit(v),unit(w)
    cr=np.cross(v,w)
    a=np.arctan2(norm(cr),np.sum(v*w,-1))
    assert np.max(a)<3.13
    return R.from_rotvec(unit(cr)*a[...,None]).as_matrix()

def segment(a,b,aa,bb):
    q=align(b-a,bb-aa)
    return m4(q,aa-mv(q,a))

def bend(a,b,c,aa,cc,pole=None):
    u=unit(cc-aa)
    d=norm(cc-aa)
    h1,h2=norm(a-b),norm(b-c)
    assert np.min(d)>abs(h1-h2) and np.max(d)<h1+h2,('reach',d.min(),d.max(),h1+h2,a)
    x=(d*d+h1*h1-h2*h2)/(2*d)
    if pole is None:pole=(b-a)-unit(c-a)*(unit(c-a)@(b-a))
    v=unit(pole-u*(u*pole).sum(-1,keepdims=True))
    return aa+x[...,None]*u+np.sqrt(h1*h1-x*x)[...,None]*v

def local_keys(g,raw,ani):
    ids=g['skins'][0]['joints']
    count=max(g['accessors'][s['input']]['count'] for s in ani['samplers'])
    out=np.tile(I,(count,len(ids),1,1))
    assert len(ani['channels'])==102
    for ch in ani['channels']:
        j=ids.index(ch['target']['node'])
        k=ch['target']['path']
        sampler=ani['samplers'][ch['sampler']]
        assert sampler.get('interpolation','LINEAR') in ('LINEAR','STEP')
        x=buf(g,raw,sampler['output']).astype(float)
        if len(x)!=count:
            assert np.max(abs(x-x[:1]))<.00001
            x=x[:1]
        if k=='rotation':out[:,j,:3,:3]=R.from_quat(x).as_matrix()
        elif k=='translation':out[:,j,:3,3]=x
        else:assert np.max(abs(1-x))<.00001
    return out

class Rig:
    def __init__(self,work,key):
        self.work,self.key,self.scale=work,key,SCALE[key]
        self.path=source(work,key)
        g,raw=decode(self.path)
        self.g,self.raw=g,raw
        names,self.parent=bones(g)
        self.names=names
        self.j=names.index
        assert all(i>p for i,p in enumerate(self.parent))
        inv=tr(buf(g,raw,g['skins'][0]['inverseBindMatrices']).reshape(-1,4,4)).astype(float)
        self.bind=C.T@np.linalg.inv(inv)
        self.head=self.bind[:,:3,3]
        self.feet=read(source(work,key,'feet'))
        self.tips={k:self.head[self.j(k)]+self.bind[self.j(k),:3,:3]@v['local'] for k,v in self.feet.items()}
        for name,pt in self.tips.items():assert abs(pt[2])<.000001
        self.old={}
        for ani in g['animations']:
            loc=local_keys(g,raw,ani)
            self.old[ani['name']]=C.T@self.to_global(loc)@inv@C
        self.neutral=np.tile(I,(34,1,1))
        self.legs={}
        self.arms={}
        for side in 'RL':
            for k in range(1,5):
                label=side+str(k)
                self.legs[label]=[names.index(b+'.'+label) for b in ['merus','propus','tip']]
            self.arms[side]=[names.index(b+'.'+side) for b in ['arm','wrist','palm','finger']]
        chunks=[]
        for prim in g['meshes'][0]['primitives']:
            a=prim['attributes']
            v=buf(g,raw,a['POSITION'])@ROT
            joints=buf(g,raw,a['JOINTS_0'])
            weights=buf(g,raw,a['WEIGHTS_0'])
            assert np.max(abs(weights[:,0]-1))<.000001 or np.max(weights[:,0])==65535
            f=buf(g,raw,prim['indices']).reshape(-1,3)
            chunks.append((v,joints[:,0].astype(int),f))
        (self.v,self.owner,self.faces),=chunks
        assert (self.owner[self.faces]==self.owner[self.faces[:,0:1]]).all()
        self.verts={j:np.unique(self.v[self.owner==j],axis=0) for j in range(1,34)}
        self.alias={s.split('_')[-1]:s for s in self.old}
        if 'Sidestep' in self.alias:self.alias.update(StepR=self.alias['Sidestep'],BrakeR=self.alias['Brake'])

    def to_global(self,local):
        out=local.copy()
        for i,j in enumerate(self.parent):
            if j!=-1:out[:,i]=out[:,j]@out[:,i]
        return out

    def to_local(self,poses):
        g=C@poses@self.bind
        out=g.copy()
        out[:,1:]=np.linalg.inv(g[:,self.parent[1:]])@g[:,1:]
        return out

    def clip(self,suffix):
        return self.old[self.alias[suffix]]

    def centers(self,v):
        return transform(v,self.head)

    def mesh(self,pose):
        return transform(pose[self.owner],self.v)

    def apply_legs(self,motion,goals,spread=None):
        for leg,(thigh,shin,tip) in self.legs.items():
            a,b,c=self.head[[thigh,shin,tip]]
            aa=transform(motion[:,1],a)
            foot=goals[leg]
            cc=transform(foot,c)
            sign=-1. if leg[0]=='R' else 1.
            h=int(leg[1])-1
            pole=np.array([.28*sign,[.166,.084,.05,.13][h],1.]) if self.key in ('K01','K02') else np.array([.18*sign,[.08,.04,.05,.10][h],1.])
            if spread is not None:pole=pole+spread[:,None]*Y*[-.035,.112,.026,0][h]
            bb=bend(a,b,c,aa,cc,pole)
            motion[:,thigh]=segment(a,b,aa,bb)
            motion[:,shin]=segment(b,c,bb,cc)
            motion[:,tip]=foot
        return motion

    def write(self,additions,dst):
        g=copy.deepcopy(self.g)
        data=bytearray(self.raw)
        def block(x,kind):
            x=np.ascontiguousarray(x,dtype='<f4')
            assert np.isfinite(x).all()
            data.extend(bytes(-len(data)%4))
            entry=dict(bufferView=len(g['bufferViews']),componentType=5126,count=len(x),type=kind)
            g['bufferViews'].append(dict(buffer=0,byteOffset=len(data),byteLength=x.nbytes))
            if kind=='SCALAR':entry.update(min=[float(x.min())],max=[float(x.max())])
            data.extend(x.tobytes())
            g['accessors'].append(entry)
            return len(g['accessors'])-1
        for label,poses in additions.items():
            assert label not in self.old
            loc=self.to_local(poses)
            assert np.max(abs(poses[:,0]-I))<.00001
            ani=dict(name=label,channels=[],samplers=[])
            time=block(np.arange(len(poses))/30.,'SCALAR')
            for j,node in enumerate(g['skins'][0]['joints']):
                q=R.from_matrix(loc[:,j,:3,:3]).as_quat()
                q[1:]*=np.cumprod(np.where((q[1:]*q[:-1]).sum(-1,keepdims=True)<0,-1.,1.),axis=0)
                for prop,z,kind in [('rotation',q,'VEC4'),('translation',loc[:,j,:3,3],'VEC3'),('scale',np.ones((len(q),3)),'VEC3')]:
                    ani['channels'].append(dict(sampler=len(ani['samplers']),target=dict(node=node,path=prop)))
                    ani['samplers'].append(dict(input=time,output=block(z,kind),interpolation='LINEAR'))
            g['animations'].append(ani)
        g['buffers'][0]['byteLength']=len(data)
        h=json.dumps(g,separators=(',',':'),ensure_ascii=False,allow_nan=False).encode()
        h+=b' '*(-len(h)%4)
        blob=struct.pack('<4sIII4s',b'glTF',2,28+len(h)+len(data),len(h),b'JSON')+h+struct.pack('<I4s',len(data),b'BIN\0')+data
        dst.write_bytes(blob)
        g,b=decode(dst)
        assert b[:len(self.raw)]==self.raw
        for attr in ('nodes','skins','materials','meshes','images'):assert g[attr]==self.g[attr]
        for attr in ('animations','accessors','bufferViews'):assert g[attr][:len(self.g[attr])]==self.g[attr]

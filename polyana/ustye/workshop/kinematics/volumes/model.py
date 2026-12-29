"""Forward model and predeclared collision query. XYZ, metres, column vectors."""
from itertools import combinations
import numpy as np
from scipy.spatial.transform import Rotation
from fit import PARTS

LEVELS = ('small','inscribed','work','outer','large')
ZONES = ([f'{p}/{p}' for p in PARTS] + [f'body/{p}+' for p in PARTS[1:]]
         + [f'body/{p}-' for p in PARTS[1:]] + [f'{a}/{b}' for a,b in combinations(PARTS[1:],2)])
ZONE = np.full((5,5),-1)
for k,(a,b) in enumerate(combinations(range(1,5),2)):
    ZONE[a,b]=ZONE[b,a]=13+k
for k in range(5):
    ZONE[0,k]=ZONE[k,0]=4+k
    ZONE[k,k]=k


def zones(a,b,far_a,far_b):
    z = ZONE[a,b].copy()
    z[(a==0) & (b!=0) & far_b | (b==0) & (a!=0) & far_a] += 4
    return z


def chains():
    return [[root+s for root in names] for names in
            (['Arm','Radius','Carpus','PawF'],['Thigh','Shin','Tarsus','PawH']) for s in 'RL']


def norm(x):
    return np.linalg.norm(x,axis=-1)


class Model:
    def __init__(self,work):
        d = np.load(work/'bind.npz')
        self.names = d['names'].tolist()
        self.id = self.names.index
        self.parent,self.inv = d['parent'],d['inv']
        self.bind = np.linalg.inv(self.inv)
        self.pos = self.bind[:,:3,3]
        self.chains = np.array([[self.id(b) for b in a] for a in chains()])
        self.cut = np.r_[-10,self.pos[self.chains[:,1],1]-.020]
        balls = np.load(work/'balls.npz')
        self.c,self.r,self.out,self.bone,self.part = [balls[k] for k in ('c','r','out','bone','part')]
        self.i,self.j = i,j = np.where(np.triu(self.bone[:,None]!=self.bone))
        self.neutral = norm(self.c[i]-self.c[j])
        far = self.c[:,1] < self.cut[self.part]
        self.zone = zones(self.part[i],self.part[j],far[i],far[j])
        radius = self.r[i]+self.r[j]
        self.local = (self.neutral-radius <= .020) & (self.zone<9)
        self.allow = .005+.25*np.minimum(self.r[i],self.r[j])
        # Reduced size keeps 90% of consecutive limb pairs touching in bind.
        scale = []
        for p in range(1,5):
            ix = np.where(self.part==p)[0]
            ix = ix[np.argsort(self.c[ix,1])]
            scale.extend(norm(np.diff(self.c[ix],axis=0))/(self.r[ix[1:]]+self.r[ix[:-1]]))
        self.small = float(np.quantile(scale,.90))
        # Open up from inscribed balls to the largest level with a 5 mm free gap.
        u = self.out-self.r
        ratio = (self.neutral-.005-radius)/np.maximum(u[i]+u[j],1e-12)
        self.t = float(min(1,ratio[~self.local].min()))
        assert 0<self.t<1 and 0<self.small<1
        self.radii = np.array([self.small*self.r,self.r,self.r+self.t*u,self.out,1.12*self.out])
        self.bound = self.radii[:,i]+self.radii[:,j]
        self.bound[:,self.local] = np.minimum(self.bound,self.neutral-self.allow)[:,self.local]
        assert (self.bound[2]<self.neutral).all()
        self.groups = [np.where(self.zone==k)[0] for k in range(len(ZONES))]
        assert all(g.size for g in self.groups)

    def centres(self,delta):
        m = delta[...,self.bone,:,:]
        return (m[...,:3,:3] @ self.c[...,None])[...,0]+m[...,:3,3]

    def predict(self,delta):
        c = self.centres(delta)
        dist = norm(c[...,self.i,:]-c[...,self.j,:])
        return self.bound-dist[...,None,:]

    def summary(self,delta):
        values = self.predict(delta)
        pair = np.stack([g[values[...,g].argmax(-1)] for g in self.groups],axis=-1)
        return np.take_along_axis(values,pair,axis=-1),pair

    def turn(self,angles):
        """Rotations in bind-world axes inherited by descendants, in degrees."""
        length = max((np.size(v) for v in angles.values()),default=1)
        m = np.tile(np.eye(4),(length,len(self.names),1,1))
        for k,name in enumerate(self.names):
            if self.parent[k]>=0:
                m[:,k] = m[:,self.parent[k]]
            for axis in 'xyz':
                if (name,axis) not in angles:
                    continue
                a = np.broadcast_to(angles[name,axis],(length,))
                rot = Rotation.from_euler(axis,a[:,None],degrees=True).as_matrix()
                p = self.pos[k]
                h = np.tile(np.eye(4),(length,1,1))
                h[:,:3,:3] = rot
                h[:,:3,3] = p-rot@p
                m[:,k] = m[:,k]@h
        return m

    def joints(self,delta):
        return (delta@self.bind)[...,:3,3]

    def reach(self,joints):
        limbs = joints[...,self.chains,:]
        lens = norm(np.diff(self.pos[self.chains],axis=1))
        dist = norm(limbs[...,0,:]-limbs[...,-1,:])
        lower = np.maximum(0,2*lens.max(1)-lens.sum(1))
        upper = lens.sum(1)
        return np.minimum(dist-lower,upper-dist),norm(np.diff(limbs,axis=-2))-lens

    def bend(self,joints):
        """Unsigned deflection between successive segments. Zero is straight."""
        v = np.diff(joints[...,self.chains,:],axis=-2)
        a,b = v[...,:-1,:],v[...,1:,:]
        return np.degrees(np.arctan2(norm(np.cross(a,b)),(a*b).sum(-1)))

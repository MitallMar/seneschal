"""Ring surfaces shared by body adapters. Indexed manifold patches, independent UV charts."""
import numpy as np
from .actions import unit
from .io_core import require

PI = np.pi


def circle(n):
    return np.arange(n)*2*PI/n


def power(x, p):
    return np.sign(x)*np.abs(x)**p


def basis(axis, hint):
    normal = unit(axis)
    side = unit(np.cross(normal,hint))
    return side, np.cross(side,normal)


def weights(name):
    return {name:1.} if isinstance(name,str) else name


class Surface:
    def __init__(self,names):
        self.names = list(names)
        self.charts = []

    def loft(self,label,owner,kind,start,body,end,*,tone=None,priority=1.):
        """body runs from start to end with no duplicated seam. tone is per-corner brightness."""
        rings = np.array(body,float)
        m,n,_ = rings.shape
        require(m>=2 and n>=4 and np.isfinite(rings).all(), "bad ring")
        v = np.concatenate([np.array(start)[None],rings.reshape(-1,3),np.array(end)[None]])
        # UV split is per face corner, not a crack in the native skin.
        f,uv = [],[]
        for i in range(n):
            u0,u1 = i/n,(i+1)/n
            j = (i+1)%n
            f.append((0,i+1,j+1))
            uv.extend([((u0+u1)/2,0),(u0,1),(u1,1)])
            for k in range(m-1):
                a = 1+n*k
                f.append((a+i,a+n+i,a+n+j,a+j))
                uv.extend([(u0,k+1),(u0,k+2),(u1,k+2),(u1,k+1)])
            a = 1+n*(m-1)
            f.append((a+i,len(v)-1,a+j))
            uv.extend([(u0,m),((u0+u1)/2,m+1),(u1,m)])
        # Minimum radius at the ends can be smaller than in the middle.
        circumference = np.linalg.norm(np.roll(rings,1,1)-rings,axis=-1).sum(1)
        points = np.concatenate([np.broadcast_to(start,(1,n,3)),rings,np.broadcast_to(end,(1,n,3))])
        steps = np.linalg.norm(np.diff(points,axis=0),axis=-1).mean(1)
        arc = np.r_[0,np.cumsum(steps)]
        coord = np.array(uv)
        coord[:,1] = arc[coord[:,1].astype(int)]/arc[-1]
        w = np.zeros((len(v),len(self.names)),dtype=np.float32)
        for i,p in enumerate(v):
            for joint,amount in weights(owner(p) if callable(owner) else owner).items():
                w[i,self.names.index(joint)] = amount
        require(w.min()>=0 and np.abs(w.sum(1)-1.).max()<1e-5 and (w>0).sum(1).max()<=4,"skin weights")
        # Pin the Blender exporter's observed small-weight cutoff before any reference bake.
        w[w<1e-4]=0
        w/=w.sum(1,keepdims=True)
        tone = np.ones((m,n)) if tone is None else np.broadcast_to(tone,(m,n))
        self.charts.append(dict(label=label,kind=kind,v=v,w=w,faces=f,uv=coord,arc=arc/arc[-1],tone=tone,
                                metrics=np.array([circumference.mean(),arc[-1]])*priority))

    def sweep(self,label,owner,kind,a,b,profile,*,hint=(0,0,1),n=20,exponent=1.,warp=None,priority=1.):
        a,b = np.array(a),np.array(b)
        x,z = basis(b-a,hint)
        theta = circle(n)
        u,v = power(np.sin(theta),exponent),power(np.cos(theta),exponent)
        rings,tones = [],[]
        for j,(t,w,h,*extra) in enumerate(profile):
            dx,dz,val = (extra+[0,0,1])[:3]
            if len(extra)<3:
                val = 1.
            center = a+(b-a)*t
            radius = np.outer(w*u+dx,x)+np.outer(h*v+dz,z)
            ring = center+radius
            if warp:
                ring = warp(j,t,theta,ring,center)
            rings.append(ring)
            tones.append((.93+.09*v)*val)
        self.loft(label,owner,kind,a,rings,b,tone=tones,priority=priority)

    def oval(self,label,owner,kind,center,radii,*,n=14,m=8,exponent=.95,priority=1.):
        x,y,z = radii
        profile = []
        for angle in np.linspace(-PI/2,PI/2,m+2)[1:-1]:
            k = np.cos(angle)**exponent
            profile.append([.5+.5*power(np.sin(angle),exponent),x*k,z*k])
        self.sweep(label,owner,kind,center-np.array([0,y,0]),center+np.array([0,y,0]),
                   profile,n=n,exponent=exponent,priority=priority)

    def atlas(self,size,pad=8):
        def pack(scale):
            x=y=row=0
            tiles = []
            dims = [np.maximum(12,np.ceil(c["metrics"]*scale).astype(int)) for c in self.charts]
            for i in sorted(range(len(dims)),key=lambda i:-dims[i][1]):
                w,h = dims[i]+2*pad
                if w>size:
                    return None
                if x+w>size:
                    x=0
                    y+=row
                    row=0
                if y+h>size:
                    return None
                tiles.append((i,x+pad,y+pad,int(w-2*pad),int(h-2*pad)))
                x+=w
                row=max(row,h)
            return tiles
        low,high,best = 0,size,None
        for _ in range(20):
            k = (low+high)*.5
            fit = pack(k)
            if fit is not None:
                low,best=k,fit
            else:
                high=k
        require(best is not None,"atlas too small")
        for i,x,y,w,h in best:
            c=self.charts[i]
            c["tile"] = list(map(int,(x,y,w,h,pad)))
            c["atlas"]=(c["uv"]*[w-1,h-1]+[x+.5,y+.5])/size
            c["atlas"][:,1]=1.-c["atlas"][:,1]

    def assemble(self):
        pos,weights,indices,lengths,uv,patches = [],[],[],[],[],[]
        base=0
        for c in self.charts:
            pos.append(c["v"])
            weights.append(c["w"])
            for f in c["faces"]:
                indices.extend(k+base for k in f)
                lengths.append(len(f))
            uv.append(c["atlas"])
            patches.append(dict(name=c["label"],kind=c["kind"],start=base,count=len(c["v"]),tile=c["tile"]))
            base+=len(c["v"])
        return dict(vertices=np.concatenate(pos),weights=np.concatenate(weights),indices=np.array(indices),
                    sizes=np.array(lengths),uv=np.concatenate(uv)),patches

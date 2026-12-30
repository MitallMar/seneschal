"""Outer carapace, folded lining, flexible sockets and closed amber wing volumes."""
from dataclasses import dataclass
import numpy as np
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
import rig
from rig import ROOT,normal,fade,MIRROR
from vanes import case

@dataclass
class Surface:
    tag:str
    pos:np.ndarray
    tri:np.ndarray
    j:np.ndarray
    w:np.ndarray
    color:np.ndarray
    n:np.ndarray
    uv:object=None
    tangent:object=None
    mat:int=1

    def reflect(self,r):
        assert self.tag.endswith('.L')
        tan=None if self.tangent is None else self.tangent*np.array([-1,1,1,-1.])
        return Surface(self.tag[:-1]+'R',self.pos@MIRROR,self.tri[:,::-1],r.sides[self.j],self.w,self.color,
            self.n@MIRROR,self.uv,tan,self.mat)

def rgb(h):
    x=np.array([int(h[i:i+2],16) for i in [0,2,4]],float)/255
    return np.where(x<=.04045,x/12.92,((x+.055)/1.055)**2.4)

def mix(first,last,t):
    return first+np.asarray(t)[...,None]*(last-first)

def vertex_normals(p,f):
    a,b,c=p[f].transpose(1,0,2)
    fn=normal(np.cross(b-a,c-a))
    n=np.zeros_like(p)
    for k in range(3):
        x,y,z=np.roll(p[f],-k,axis=1).transpose(1,0,2)
        theta=np.arccos(np.clip(np.einsum('ij,ij->i',normal(y-x),normal(z-x)),-1.,1.))
        np.add.at(n,f[:,k],fn*theta[:,None])
    zero=np.linalg.norm(n,axis=1)<1.e-10
    if np.any(zero):
        n[f.ravel()]=np.where(zero[f.ravel(),None],np.repeat(fn,3,axis=0),n[f.ravel()])
    assert np.min(np.linalg.norm(n,axis=1))>0.
    return normal(n)

def secure_rim(raw,faces,floor=.0017):
    """Provide roundoff margin to very thin cut triangles before rigid rotation.
    Displace welded points with the least squared step for each linearised height.
    All units mm. No cuts, edge changes or UV reassignments here.
    """
    p,inv=np.unique(raw[:,:3],axis=0,return_inverse=True)
    orig=p.copy()
    f=inv[faces]
    for _ in range(12):
        a=p[f];b=np.roll(a,-1,axis=1)-a
        k=np.linalg.norm(b,axis=2).argmax(1)
        x,y,z=f[np.arange(len(f))[:,None],(k[:,None]+np.arange(3)[None])%3].T
        t=np.sum((p[z]-p[x])*(p[y]-p[x]),1)/np.sum((p[y]-p[x])**2,1)
        h=p[z]-p[x]-(p[y]-p[x])*t[:,None]
        d=np.linalg.norm(h,axis=1);mask=d<floor
        if not mask.any():break
        n=normal(h[mask])*(floor*1.08-d[mask,None])
        alpha=t[mask,None];n/=1.+alpha**2+(1.-alpha)**2
        for ind,offset in [(z,n),(x,-n*(1.-alpha)),(y,-n*alpha)]:
            np.add.at(p,ind[mask],offset)
    assert d.min()>=floor and np.linalg.norm(p-orig,axis=1).max()<.002
    raw[:,:3]=p[inv]


def shell_parts(src,r):
    casefile=np.load(src/'Case.npz')
    skin=np.load(src/'Skin.npz')
    v,f,w,g=[casefile[k] for k in ('v','f','w','g')]
    assert np.array_equal(v[:,:3],skin['p'][skin['i']])
    secure_rim(w,g)
    def split(raw,tri,cap):
        for outer in [True,False]:
            label='Cover' if cap else 'Body'
            ids,ix=np.unique(tri[(raw[tri[:,0],-1]>.5)==outer],return_inverse=True)
            data=raw[ids];x=data[:,:3].copy();t=ix.reshape(-1,3)
            if cap:
                j=np.zeros((len(x),4),int);j[:,0]=r.map['Cover.L']
                weights=np.zeros_like(j,float);weights[:,0]=1.
            else:
                j=skin['j'][skin['i'][ids]];weights=skin['w'][skin['i'][ids]]
            uv=tt=None
            if outer:
                col=data[:,12:15]
                nn=data[:,5:8]
                uv=data[:,3:5];tt=data[:,8:12]
            else:
                label+='Inside'
                nn=vertex_normals(x,t)
                a,y,z=x.T;u=abs(a)
                if cap:
                    ridge=np.clip(np.cos(.14*z+.08*y+.032*u),0,1)**4
                    h=.43+.19*np.sin(u*.146+z*.035)+.18*ridge
                    col=mix(rgb('24191d'),rgb('824125'),h)
                else:
                    # Muscle bands follow the length of the elytral pocket.
                    strand=np.sin(.21*u+.79*np.sin(.028*z)+.045*z)
                    fiber=np.sin(.45*u-.022*z)
                    plate=np.clip(np.sin(.113*z+.4*strand-.04*u),0.,1.)**4
                    col=mix(rgb('201b20'),rgb('744129'),.31+.14*strand+.05*fiber+.14*plate)
                    col=mix(col,rgb('b7743c'),fade(z,-245,60)*.15*plate*fade(u,8.,37))
                    col*=np.clip(.22+.78*fade(u,3.,30.),.2,1)[:,None]
            if cap:
                label+='.L'
                q=r.cap_bind
                x=x@q[:3,:3].T+q[:3,3]
                nn=nn@q[:3,:3].T
                if tt is not None:tt[:,:3]=tt[:,:3]@q[:3,:3].T
            yield Surface(label,x,t,j,weights,col,nn,uv,tt,0 if outer else 1)
    return list(split(v,f,False)),list(split(w,g,True))

def fan_skin(r):
    s=r.fan
    joints=np.array([r.map[k+'.L'] for k in s.labels])[s.j]
    joints[s.w==0]=0
    return Surface('Membrane.L',s.x,s.f,joints,s.w,s.color,vertex_normals(s.x,s.f),s.uv,None,2)

def pad(r,tag,second,station,m=21,n=32):
    v=[];col=[];w=[];f=[]
    for i in range(m):
        for l in range(n):
            point,color,value=station(i/(m-1),l*2*np.pi/n)
            v.append(point);col.append(color);w.append(value)
            if i:
                a=(i-1)*n+l;b=(i-1)*n+(l+1)%n
                f.extend([(a,b,b+n),(a,b+n,a+n)])
    for i in [0,m-1]:
        k=len(v);row=slice(i*n,(i+1)*n)
        v.append(np.mean(v[row],axis=0));col.append(np.mean(col[row],axis=0));w.append(float(np.mean(w[row])))
        for l in range(n):
            a=i*n+l;b=i*n+(l+1)%n
            f.append((k,a,b) if i else (k,b,a))
    p=np.asarray(v);f=np.array(f)
    a,b,c=p[f].transpose(1,0,2)
    if np.sum(np.cross(b-a,c-a)*a)<0:f=f[:,::-1]
    j=np.zeros((len(p),4),int);j[:,0]=r.map['Thorax'];j[:,1]=r.map[second+'.L']
    wt=np.zeros_like(j,float);wt[:,0]=1-np.array(w);wt[:,1]=w
    j[wt==0]=0
    return Surface(tag+'.L',p,f,j,wt,np.array(col),vertex_normals(p,f))

def tissues(r):
    def shoulder(t,a):
        # A low ridged mound goes from the deck to the moving wing root.
        u=.023+.952*t
        ribs=np.sin(18*u+1.15*np.sin(a*2)+.32*np.cos(5*a))
        rad=np.sin(np.pi*u)**.58*(1+.072*ribs+.031*np.cos(7*a+.5))
        point=np.array([47.+3*t+17*rad*np.cos(a),30+58*t,80-8*t+19*rad*np.sin(a)])
        col=mix(rgb('32191a'),rgb('ac582c'),.33+.21*t+.16*ribs+.06*np.cos(7*a))
        return point,col,.4*fade(t,.35,.96)
    def heel(t,a):
        # Soft attachment at the front of the cover. The rim moves with the plate.
        u=.018+.964*t
        wave=np.cos(17.6*u+.67*np.sin(a*3.))
        rad=np.sin(np.pi*u)**.41*(1+.081*wave)
        point=np.array([20+6*t+15*rad*np.cos(a),89+40*t,119-18*t+14*rad*np.sin(a)])
        col=mix(rgb('261b1c'),rgb('845431'),.42+.2*wave+.066*np.sin(8*a))
        return point,col,fade(t,.09,.92)
    def cuff(t,a):
        # Sleeve follows the first centimetres of the median vein.
        u=.013+.974*t
        wave=np.cos(25*u+np.sin(2*a))
        rad=np.sin(np.pi*u)**.61*(1+.079*wave)
        ax=normal(r.fan.centres[r.fan.labels.index('Median.01')]-ROOT)
        side=normal(np.cross(ax,[0.,1.,0.]))
        rise=np.cross(side,ax)
        point=ROOT+(34*t-7)*ax+rad*((10.5-3*t)*rise*np.cos(a)+(13-5*t)*side*np.sin(a))
        col=mix(rgb('432019'),rgb('d47c30'),.20+.40*t+.15*wave+.09*np.cos(5*a-2*u))
        return point,col,1.
    return [pad(r,'Shoulder','Wing',shoulder),pad(r,'Hinge','Cover',heel),pad(r,'Cuff','Wing',cuff)]

def assembly(src,r):
    body,side=shell_parts(src,r)
    side.extend(tissues(r)+[fan_skin(r)])
    return body+side+[a.reflect(r) for a in side]

if __name__=='__main__':
    root=Path(sys.argv[1])
    r=rig.Rig(root/'source')
    for s in assembly(root/'source',r):
        assert np.isfinite(s.n).all() and np.min(np.linalg.norm(s.n,axis=1))>.99
        print(s.tag,len(s.pos),len(s.tri),s.color.min().round(4),s.color.max().round(4),
            round(float(np.max(abs(1.-s.w.sum(1)))),8),flush=True)

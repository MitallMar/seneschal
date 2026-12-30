"""Skinned, closed vanes. Seven flexible lines per wing share a shoulder."""
from pathlib import Path
import numpy as np
from scipy.spatial.transform import Rotation
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
import casework as case
from casework import normal,fade,BASE
sys.path.insert(0,str(BASE/'workshop/kinematics/volumes'))
from surface import Tree
from forge.gltf import homogeneous,skin

MIRROR=np.diag([-1.,1.,1.])
PIVOT=np.array([20.,124.,111.])
ROOT=np.array([47.,78.,80.])
NAMES=['Leading','Spear','PleatA','Median','PleatB','Hind','Trailing']
KNOT=np.array([0,8,16,24,33,41,51,60,64])
ZERO=60

def basis(t):
    x=normal(t)
    z=normal(np.cross(x,[0.,1.,0.]))
    y=np.cross(z,x)
    return np.stack((x,y,z),axis=-1)

def lid_motion(a):
    s=fade(a,3.,23.)
    angles=np.stack([a,-12*s,24*s],axis=-1)
    mat=Rotation.from_euler('XYZ',angles,degrees=True).as_matrix()
    return homogeneous(mat,PIVOT+s[...,None]*np.array([4.,7.,-10.]))

def weights(uv):
    r,v=uv.T
    i=np.minimum((v*6).astype(int),5)
    j=np.clip(KNOT.searchsorted(r*64,side='right')-1,0,len(KNOT)-2)
    a=v*6-i
    b=(r*64-KNOT[j])/(KNOT[j+1]-KNOT[j])
    ids=np.column_stack([i,i,i+1,i+1])*len(KNOT)+np.column_stack([j,j+1,j,j+1])
    ids[ids%len(KNOT)==0]=0
    w=np.column_stack([(1-a)*(1-b),(1-a)*b,a*(1-b),a*b])
    match=ids[:,0]==ids[:,2]
    w[match,0]+=w[match,2];w[match,2]=0
    return ids,w

def layer(f,n):
    e=f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2)
    _,ix,c=np.unique(np.sort(e,axis=1),axis=0,return_index=True,return_counts=True)
    s,t=e[ix[c==1]].T
    return np.vstack([f,n+f[:,::-1],np.column_stack([t,s,s+n]),np.column_stack([t,s+n,t+n])])

def settle(raw,n=30):
    """Redistribute crosswise tension in the pleats. The main veins lead."""
    widths=np.linalg.norm(np.diff(raw,axis=1),axis=3)
    target=(np.min(widths,0)+np.max(widths,0))*.5
    targets=np.linalg.norm(np.diff(raw[ZERO],axis=1),axis=-1)
    g=raw.copy()
    # Share a correction between neighbours, with less movement on primary veins.
    wt=np.array([1.,.26,1.,.26,1.,.26,1.])[None,:,None,None]
    for _ in range(n):
        dif=np.diff(g,axis=1)
        pull=normal(dif)*(np.linalg.norm(dif,axis=-1)-target)[...,None]
        pull*=.64/(wt[:,:-1]+wt[:,1:])
        g[:,:-1]+=pull*wt[:,:-1]
        g[:,1:]-=pull*wt[:,1:]
        seg=np.diff(g,axis=2)
        pull=normal(seg)*(np.linalg.norm(seg,axis=-1)-targets)[...,None]*.44
        g[:,:,1:]-=pull
        g[:,:,1:-1]+=pull[:,:,1:]
        g+=(raw-g)*.075
    return g


class Fan:
    def __init__(self,src,variant='tension'):
        info=json.loads((src/'fan.json').read_text('utf8'))
        assert info['len']==368 and info['steps']==216
        self.motion=np.array(info['motion']).reshape(2,217,4)
        self.controls=np.fromfile(src/'stations.bin','<f8').reshape(2,217,7,65,3)
        self.reference=np.fromfile(src/'reference.bin','<f4').reshape(73,-1,3)
        uv=np.array(info['uv']).reshape(-1,2)
        f=np.array(info['faces']).reshape(-1,3)
        f=f[(uv[f][:,:,0]>=3/64.).all(1)]
        keep,tri=np.unique(f,return_inverse=True)
        self.keep=keep
        self.refid=keep
        self.reference=self.reference[:,keep]
        f=tri.reshape(-1,3)
        uv=uv[keep]
        self.n=len(uv)
        self.f=layer(f,self.n)
        self.uv=np.tile(uv,(2,1))
        j,w=weights(uv)
        idx=np.unique(j[w>1.e-10])
        self.station=idx
        self.labels=['Wing' if k==0 else '%s.%02d'%(NAMES[k//len(KNOT)],k%len(KNOT)) for k in idx]
        self.parents=[-1 if k==0 else (0 if k%len(KNOT)==1 else int(np.searchsorted(idx,k-1))) for k in idx]
        self.j=np.tile(np.searchsorted(idx,np.where(w<1.e-10,0,j)),(2,1))
        self.w=np.tile(w,(2,1))
        r,v=uv.T
        crest=np.exp(-(np.sin((3*v-.5)*np.pi)/.154)**2)
        taper=1.-.86*fade(r,.55,1.)
        self.h=.19+(.63*crest+.19)*taper
        self.color=np.tile(np.column_stack([.805-.24*crest,.63-.285*crest,.34-.229*crest]),(2,1))
        self.color*=np.tile(.51+.49*fade(r,.03,.35),2)[:,None]
        # At rest every vertex has a bilinear location between ribs. This makes
        # the two thickness layers independent of a device-specific morph target.
        raw=self.controls.reshape(-1,7,65,3)[:,:,KNOT]
        if variant=='tension':raw=settle(raw)
        seg=np.diff(raw,axis=2)
        b=basis(seg)
        if variant=='incoming':loc=np.concatenate([b[:,:,:1],b],axis=2)
        elif variant=='average':
            direction=np.concatenate([seg[:,:,:1],seg[:,:,1:]+seg[:,:,:-1],seg[:,:,-1:]],axis=2)
            loc=basis(direction)
        else:loc=np.concatenate([b,b[:,:,-1:]],axis=2)
        loc[:,:,0]=loc[:,3:4,0]
        self.source=raw.reshape(len(raw),-1,3)[:,idx]
        if variant!='common':
            # Fix the lengths of the segments in the actual armature.
            seg=normal(seg)*np.linalg.norm(seg[ZERO],axis=-1)[None,:,:,None]
            raw=np.concatenate([raw[:,:,:1],raw[:,:,:1]+np.cumsum(seg,axis=2)],axis=2)
        p=raw.reshape(len(raw),-1,3)[:,idx]
        ref=p[ZERO]
        self.centres=ref
        m=loc.reshape(len(raw),-1,3,3)[:,idx]
        dr=m@m[ZERO].transpose(0,2,1)
        if variant=='common':dr[:]=dr[:,:1]
        self.dr=dr
        self.frames=homogeneous(dr,p)
        self.bind=homogeneous(np.broadcast_to(np.eye(3),dr.shape[1:]),-ref)
        self.x0=(ref[self.j[:self.n]]*w[:,:,None]).sum(1)
        self.x=np.vstack([self.x0+[0,1,0]*self.h[:,None],self.x0-[0,1,0]*self.h[:,None]])
        if variant=='tension':
            # Don't leave a support chain in empty space beyond a cutout.
            # Past the scallop let each margin follow its last supported segment.
            cap=[4,8,5,7,5,6,4]
            dest=np.array([i-max(0,k%9-cap[k//9]) for i,k in enumerate(idx)])
            new,inv=np.unique(dest,return_inverse=True)
            self.j=inv[self.j]
            self.station=idx[new]
            self.labels=[self.labels[k] for k in new]
            self.parents=[-1 if k==0 else inv[self.parents[k]] for k in new]
            self.centres=ref[new]
            self.frames=self.frames[:,new]
            self.bind=self.bind[new]
            self.dr=self.dr[:,new]
            self.source=self.source[:,new]
            # Coalescing weights must not leave the same nonzero joint twice.
            for k in range(3):
                for l in range(k+1,4):
                    m=self.j[:,k]==self.j[:,l]
                    self.w[m,k]+=self.w[m,l]
                    self.w[m,l]=0
            self.j[self.w==0]=0
        self.matrices=self.frames@self.bind

    def points(self,k):
        return skin(self.x,self.j,self.w,self.matrices[k])

    def quality(self,root,step):
        n=self.n
        f=self.f[(self.f<n).all(1)]
        print('mesh',len(self.x),len(self.f),'bones',len(self.labels),'topology',case.topology(self.x,self.f),'rest',len(case.intersections(self.x,self.f)))
        print('stations',[(u,sum(e.startswith(u+'.') for e in self.labels)) for u in NAMES])
        t=Tree(root,self.x,self.f)
        hit={};err=[];thick=[];strains=[];cg={};lengths=[]
        edge=np.unique(np.sort(f[:,[[0,1],[1,2],[2,0]]].reshape(-1,2),axis=1),axis=0)
        e0=np.linalg.norm(np.diff(self.x0[edge],axis=1)[:,0],axis=1)
        for i in range(0,217,step):
            a=self.points(i)
            h=t.hits(a)
            if len(h):hit[i]=[len(h),h[0,-3:].round(3).tolist()]
            if i in (0,60,78,108,150,156):cg[i]=len(case.intersections(a,self.f))
            mid=(a[:n]+a[n:])*.5
            thick.append(np.min(np.linalg.norm(a[:n]-a[n:],axis=1)))
            if i%3==0:
                e=np.linalg.norm(mid-self.reference[i//3],axis=1)
                err.append([np.percentile(e,95),e.max()])
            lengths.append([np.linalg.norm(np.diff(np.vstack([ROOT,mid[self.keep//65==r]]),axis=0),axis=1).sum() for r in [16,48,80]])
            dist=np.linalg.norm(np.diff(mid[edge],axis=1)[:,0],axis=1)/e0
            strains.append(np.percentile(dist,[0,1,50,99,100]))
        t.close()
        print('self',len(hit),list(hit.items())[:2],list(hit.items())[-2:],'CGAL',cg,'thickness',min(thick))
        print('errors',np.max(err,axis=0),'length',np.min(lengths,axis=0),np.max(lengths,axis=0),'strain',np.min(strains,axis=0),np.max(strains,axis=0))
        return hit

if __name__=='__main__':
    root=Path(sys.argv[1])
    for name in sys.argv[2:]:
        print(name,flush=True)
        fan=Fan(root/'source',name)
        fan.quality(root,6)

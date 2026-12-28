"""Second pass over the quarrystone. Metres, not texture-space bump.
Sculta size, pivot and section retained. Perturbations are continuous within one stone."""
import sys,json,time,math,hashlib
import numpy as np
from pathlib import Path
from math import *
R,W=map(Path,sys.argv[1:3])
def norm(v):
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1.e-10)
def tooling(a,seed):
    # All axes use different combinations so that a straight arris wanders in two planes.
    x,y,z=a.T
    result=[]
    for i in [3,0,6]:
        w=seed+i
        d=.00226*np.sin(10.3*x-7.5*y+12.6*z+w)+.00161*np.sin(17.2*y+25*x-20.4*z+2.38*w)
        d+=.00117*np.sin(-29.5*y+41.3*z+39*x+w*.68)+.00086*np.sin(52.79*y+73.2*z-54*x-w*3.86)
        d+=.00036*np.sin(129*x+135*y-91*z-w*4.79)
        result.append(d)
    return np.stack(result,axis=1)
def cap(a,hole=True,coarse=False):
    """Preserve the 24-sided bore at the original 254 mm radius envelope.
    Blend each straight face into a hand-dressed shoulder, not a constant radius."""
    c=(a.max(0)+a.min(0))*.5
    xh,yh,zh=(a.max(0)-a.min(0))*.5
    seed=2.92 if c[0]>0 else 6.32
    if not hole:seed+=1.76
    # Extra samples at corners preserve both longer near-straight faces.
    ang=np.arange(0,2*pi,2*pi/(120 if coarse else 240))
    extra=[]
    for sx in [-1,1]:
        for sy in [-1,1]:
            corner=atan2(sy*(yh-.022),sx*(xh-.022))
            extra.extend(corner+np.arange(-6,7)*.0093)
    ang=np.sort(np.r_[ang,np.mod(extra,2*pi)])
    ang=ang[np.diff(np.r_[ang,ang[0]+2*pi])>.002]
    co=np.cos(ang);si=np.sin(ang)
    ax=np.abs(co);ay=np.abs(si)
    n=len(ang)
    edge=.042+.009*np.sin(ang*7+seed)+.005*np.sin(ang*14+seed*3.4)
    if not hole:edge*=.78
    major=.072+.009*np.cos(ang*3+seed)
    def shape(inset):
        a,b=xh-major,yh-major
        radius=np.maximum(.006,major-inset)
        # Minkowski sum of a rounded inner rectangle and the current edge radius.
        aa=xh-inset-radius;bb=yh-inset-radius
        rx=(xh-inset)/np.maximum(ax,1e-8)
        ry=(yh-inset)/np.maximum(ay,1e-8)
        dot=ax*aa+ay*bb
        l=dot+np.sqrt(np.maximum(0,dot*dot-aa*aa-bb*bb+radius*radius))
        return np.where(ay*rx<=bb,rx,np.where(ax*ry<=aa,ry,l))
    dphi=np.mod(ang,pi/12)-pi/24
    ri=.254*cos(pi/24)/np.cos(dphi) if hole else .106+0*ang
    # Use the actual hole radius from the Sculta donor.
    if hole:
        top=a[a[:,2]>c[2]+zh-.0002]-c
        rad=np.linalg.norm(top[:,:2],axis=1)
        assert np.allclose(rad[rad<.5],.254,atol=.00002)
    points=[]
    def section(r,z):points.append(np.stack([co*r,si*r,np.zeros(n)+z],axis=1))
    if hole:
        section(ri,-zh);section(ri,zh-.012);section(ri+.007,zh-.002)
    else:section(ri,zh)
    outer=shape(edge)
    for t in np.linspace(0,1,7 if coarse else 16):
        section((ri+.012)*(1-t)+outer*t,zh)
    for th in np.linspace(0,pi/2,4 if coarse else 6)[1:]:
        section(shape(edge*(1-sin(th))),zh-edge*(1-cos(th)))
    for t in np.linspace(0,1,4 if coarse else 9)[1:]:
        section(shape(0),(zh-edge)*(1-t)+(-zh+.024)*t)
    for th in np.linspace(0,pi/2,4)[1:]:
        section(shape(.024*(1-cos(th))),-zh+.024*(1-sin(th)))
    section(ri+.043,-zh)
    V=np.concatenate(points)
    x,y,z=V.T.copy()
    # Broad depressions left by a point chisel, plus local losses of the lip.
    damage=np.zeros(len(V))
    for k,(at,depth,s) in enumerate([(-.45,.017,.041),(-.317,.007,.084),(.203,.009,.052),(.525,.023,.057),(.09,.013,.024)]):
        pos=at*(1 if c[0]>0 else -.88)
        if not hole:pos=pos*.66+.1
        damage+=depth*np.exp(-((x-pos)/s)**2-((y+yh)/.086)**2-((z-zh)/.054)**2)
    for at,depth,s in [(-.45,.016,.06),(.343,.02,.09),(.15,.021,.039)]:
        damage+=depth*np.exp(-((y-at)/s)**2-((np.abs(x)-xh)/.07)**2-((z-zh)/.061)**2)
    mask=np.clip((np.hypot(x,y)-.368)*10,0,1) if hole else np.ones(len(V))
    offset=tooling(V+c,seed)
    offset[:,2]-=damage
    offset[:,0]-=.72*np.sign(x)*damage*(abs(x)>xh-.108)
    offset[:,1]+=.8*damage*(y<-yh+.117)
    V+=offset*mask[:,None]
    V+=c
    f=[]
    for j in range(len(points)):
        k=(j+1)%len(points)
        if not hole and k==0:break
        for i in range(n):
            a0=j*n+i;b0=j*n+(i+1)%n;c0=k*n+(i+1)%n;d0=k*n+i
            f.extend([(a0,d0,c0),(a0,c0,b0)])
    if not hole:
        base=len(V)
        V=np.concatenate([V,[c+[0,0,zh],c+[0,0,-zh]]])
        for i in range(n):
            j=(i+1)%n
            f.append((base,i,j));f.append((base+1,base-n+j,base-n+i))
    return V.astype('f'),np.asarray(f,'i')
def put_hubs(data,coarse=False):
    for i,(g,k) in enumerate(data['keys']):
        if g[:2]!='01' or k not in ('band','voussoir'):continue
        i=str(i)
        v,f,ids,cc=[data[key+i] for key in 'vfic']
        out=[];F=[];I=[];C=[];index=0
        for j in np.unique(ids):
            sel=ids==j
            subset=f[ids[f[:,0]]==j]-np.flatnonzero(sel)[0];p=v[sel]
            if k=='voussoir' or np.mean(p[:,2])>.34:p,subset=cap(p,k=='voussoir',coarse)
            out.append(p);F.append(index+subset);I.append(np.full(len(p),j,'i'));C.append(np.full(len(p),cc[sel][0],'f'))
            index+=len(p)
        for key,z in zip('vfic',[out,F,I,C]):data[key+i]=np.concatenate(z)
        for key in 'as':
            if key+i in data:data[key+i]=np.full(index,.79,'f')
def study():
    data=dict(np.load(W/'build'/'ready.npz'))
    put_hubs(data)
    np.savez(W/'build'/'trial.npz',**data)


def refine(a,f,ids,col,limit):
    """Conforming refinement of long edges. Bisecting the longest pair first
    keeps needle faces down on the very narrow bevels."""
    e=np.stack([f,np.roll(f,-1,axis=1)],axis=-1).reshape(-1,2)
    lo=np.minimum(e[:,0],e[:,1]);hi=np.maximum(e[:,0],e[:,1])
    d2=((a[lo]-a[hi])**2).sum(1)
    choose=d2>limit*limit
    if not choose.any():return a,f,ids,col
    key=lo[choose].astype('int64')*len(a)+hi[choose]
    keys,inv=np.unique(key,return_inverse=True)
    mid=np.full(len(e),-1,dtype='i')
    mid[choose]=inv.ravel()+len(a)
    mid=mid.reshape(-1,3)
    i,j=keys//len(a),keys%len(a)
    assert np.all(ids[i]==ids[j])
    p=(a[i]+a[j])*.5
    vv=np.concatenate([a,p])
    ii=np.concatenate([ids,ids[i]])
    cc=np.concatenate([col,(col[i]+col[j])*.5])
    marks=(mid>=0).sum(axis=1)
    pieces=[f[marks==0]]
    def tri(a,b,c):
        pieces.append(np.stack([a,b,c],axis=1))
    for k in range(3):
        m=(marks==1)&(mid[:,k]>=0)
        if m.any():
            u,v,w=np.roll(f[m],-k,axis=1).T
            l=mid[m,k];tri(u,l,w);tri(l,v,w)
        m=(marks==2)&(mid[:,k]<0)
        if m.any():
            u,v,w=np.roll(f[m],-k,axis=1).T
            _,r,l=np.roll(mid[m],-k,axis=1).T
            tri(l,r,w)
            a0=((vv[u]-vv[r])**2).sum(1)<((vv[l]-vv[v])**2).sum(1)
            tri(u[a0],v[a0],r[a0]);tri(u[a0],r[a0],l[a0])
            tri(u[~a0],v[~a0],l[~a0]);tri(l[~a0],v[~a0],r[~a0])
    m=marks==3
    if m.any():
        u,v,w=f[m].T;l,r,s=mid[m].T
        tri(u,l,s);tri(v,r,l);tri(w,s,r);tri(l,r,s)
    return vv,np.concatenate(pieces),ii,cc
def normals(a,f):
    ab=a[f[:,1]]-a[f[:,0]];ac=a[f[:,2]]-a[f[:,0]]
    delta=np.cross(ab,ac)
    n=norm(delta)
    wn=np.zeros_like(a);an=np.zeros_like(a)
    for i in range(3):
        aa=a[f[:,i]];bb=a[f[:,(i+1)%3]];cc=a[f[:,(i+2)%3]]
        angle=np.arccos(np.clip(np.sum(norm(bb-aa)*norm(cc-aa),axis=1),-.999999,.999999))
        np.add.at(wn,f[:,i],n*angle[:,None])
        np.add.at(an,f[:,i],delta*angle[:,None])
    return norm(wn),norm(an)
def dress(data,level=1):
    stat={};samples=[]
    for idx,(g,k) in enumerate(data['keys']):
        if k not in ('ash','band','pave','step','voussoir','trim','seal') or g.endswith('/ Kit'):continue
        if g[:2] in ('14','15','16','21','22') or (g[:2]=='01' and k in ('band','voussoir')):continue
        s=str(idx)
        a,f,ii,cc=[data[key+s] for key in 'vfic']
        a=a.astype('f')
        if k=='step' or (g[:2]=='19' and k=='trim'):limit=.176
        elif k in ('pave','trim','voussoir','band'):limit=.244
        else:limit=.331
        if g[:2]=='08' and k=='ash':limit=.416
        if level==0:limit*=2.6
        if level==2:limit*=.73
        for j in range(4 if level else 2):
            a,f,ii,cc=refine(a,f,ii,cc,limit)
        orig=a.copy()
        n,weighted=normals(a,f)
        small=ii.max()+1
        high=np.full((small,3),-1.e6,dtype='f')
        low=np.full((small,3),1.e6,dtype='f')
        np.maximum.at(high,ii,a);np.minimum.at(low,ii,a)
        sz=high-low
        # Treat scant metal-like strips differently from quarry blocks.
        thin=np.clip(sz.min(1)[ii]*7.45,.15,1.)
        # Pull the sharpest exposed edges inwards by a controlled additional
        # radius. Large planar areas only receive the small tooling relief.
        mindot=np.ones(len(a),'f')
        fn=norm(np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]))
        for j in range(3):
            np.minimum.at(mindot,f[:,j],np.sum(fn*n[f[:,j]],axis=1))
        exposed=np.clip((.974-mindot)*3.54,0.,1.)
        # Avoid moving the little slivers left by the shear cracks towards each other.
        wd=np.full(len(a),10.,'f')
        for j in range(3):
            p=f[:,j];q=f[:,(j+1)%3]
            dd=np.linalg.norm(a[p]-a[q],axis=1)
            np.minimum.at(wd,p,dd);np.minimum.at(wd,q,dd)
        edge=np.minimum(wd*.19,exposed*(.011 if k!='step' else .016)*thin)
        a-=n*edge[:,None]
        # Smooth displacement has a typical excursion of 5 mm, including along arrises.
        sculpt=tooling(orig,ii*5.122+idx*.31)
        sculpt*=thin[:,None]
        a+=sculpt
        # More wear near the middle of the step where boots would have hit it.
        if k=='step':
            m=(high[ii]+low[ii])*.5
            w=np.maximum(sz[ii,0],.1)
            center=np.exp(-((orig[:,0]-m[:,0])/(.322*w))**2)
            cap=np.clip(1.-(high[ii,2]-orig[:,2])/.087,0,1)
            front=np.clip(1.-(orig[:,1]-low[ii,1])/.195,0,1)
            wear=.012+.012*np.sin(1.42*ii)**2
            a[:,2]-=thin*cap*center*(.004+wear*front)
            a[:,1]+=thin*cap*center*front*.009
            cc*=1+.117*cap*center
        # Keep each face on the original side; attenuate local folds on skinny facets.
        for j in range(6):
            check=norm(np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]))
            flip=((check*fn).sum(axis=1)<.25)
            if not flip.any():break
            subset=np.unique(f[flip])
            a[subset]=(a[subset]+orig[subset])*.5
        assert np.isfinite(a).all()
        # With float32 at the rear wall, sub-micron slivers may collapse to one
        # representable coordinate during subdivision. Weld only within a single stone.
        edges=np.linalg.norm(a[f]-a[np.roll(f,1,axis=1)],axis=2)
        tiny=np.nonzero(edges<.000008)
        if len(tiny[0]):
            merge=np.arange(len(a))
            for j,q in zip(*tiny):
                l,r=sorted((f[j,q],f[j,q-1]))
                if ii[l]==ii[r]:merge[r]=l
            for _ in range(5):merge=merge[merge]
            f=merge[f]
            area=np.linalg.norm(np.cross(a[f[:,1]]-a[f[:,0]],a[f[:,2]]-a[f[:,0]]),axis=1)
            f=f[area>2.e-10]
            sel,inv=np.unique(f.ravel(),return_inverse=True)
            a,ii,cc=a[sel],ii[sel],cc[sel]
            f=inv.reshape(-1,3).astype('i')
        stat[g[:2]+k]=[len(a),len(f)]
        samples.append(sculpt)
        for key,z in zip('vfic',[a,f,ii,cc]):data[key+s]=z
    print('Tool relief per component, mm', np.round(1000*np.quantile(np.abs(np.concatenate(samples)),[.5,.9,.99,1]),3))
    return stat
def run():
    data=dict(np.load(W/'build'/'raw.npz'))
    put_hubs(data,'--low' in sys.argv)
    detail=0 if '--low' in sys.argv else 2 if '--hero' in sys.argv else 1
    stat=dress(data,detail)
    tris=sum(len(data['f'+str(j)]) for j in range(len(data['keys'])))
    print('Refined',len(stat),'groups',tris,'total triangles')
    np.savez(W/'build'/('low.npz' if detail==0 else 'refined.npz'),**data)
    (W/'qa'/f'wear-{detail}.json').write_text(json.dumps(stat))
if __name__=='__main__':run()

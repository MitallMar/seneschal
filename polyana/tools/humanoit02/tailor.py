"""Town clothing and headwear for the ten local Humanoit exports, coordinates in metres.
The surface generator emits only new garments and accessories. assemble.cjs binds the source head and hands.
"""
from pathlib import Path
import math,sys,struct,json
import numpy as np
from functools import lru_cache
from numpy import sin,cos,pi
def model(path):
 raw=path.read_bytes();m=struct.unpack_from('<I',raw,12)[0]
 g=json.loads(raw[20:20+m]);bin=memoryview(raw)[28+m:]
 def attr(i):
    a=g['accessors'][i];N={'VEC3':3,'VEC4':4,'VEC2':2,'SCALAR':1,'MAT4':16}[a['type']]
    T={5121:'<u1',5123:'<u2',5125:'<u4',5126:'<f4'}[a['componentType']]
    v=g['bufferViews'][a['bufferView']];off=v.get('byteOffset',0)+a.get('byteOffset',0)
    return np.frombuffer(bin,dtype=T,count=a['count']*N,offset=off).reshape(-1,N)
 return g,attr

def unit(v):
    v=np.asarray(v,float)
    return v/np.maximum(np.linalg.norm(v,axis=-1,keepdims=True),1e-12)

@lru_cache(maxsize=256)
def rgb(code):
    t=np.array([int(code.lstrip('#')[i:i+2],16)/255 for i in [0,2,4]])
    return np.where(t<=.04045,t/12.92,((t+.055)/1.055)**2.4)

def mix(a,b,t):return (1-t)*a+t*b
def ease(t):return np.clip(t,0,1)**2*(3-2*np.clip(t,0,1))
def norm(x):return float(np.linalg.norm(x))
def key(a):return a if isinstance(a,str) else 'custom'

class Part:
    def __init__(self):
        self.items=[];self.n=0;self.tris=[]
    def patch(self,p,col,skin,wrap=True,uv=None,flip=False):
        a,b=p.shape[:2]
        assert a>=2 and b>=2
        q=p.reshape(-1,3)
        idx=np.arange(len(q)).reshape(a,b)
        i=idx[:-1,:-1].ravel()
        tri=np.concatenate([np.stack((i,i+1,i+b+1),1),np.stack((i,i+b+1,i+b),1)])
        if flip:tri=tri[:,::-1]
        va,vb,vc=q[tri].transpose(1,0,2)
        normals=np.cross(vb-va,vc-va)
        ok=np.linalg.norm(normals,axis=1)>1.e-10
        tri=tri[ok];normals=unit(normals[ok])
        vn=np.zeros_like(q)
        for k in range(3):np.add.at(vn,tri[:,k],normals)
        if wrap:
            lo,hi=idx[:,0],idx[:,-1]
            vn[lo]=vn[hi]=vn[lo]+vn[hi]
        if uv is None:
            horiz=np.cumsum(np.linalg.norm(np.diff(p,axis=1,prepend=p[:,:1]),axis=2),axis=1)
            vert=np.cumsum(np.linalg.norm(np.diff(p,axis=0,prepend=p[:1]),axis=2),axis=0)
            uv=np.stack([horiz,vert],axis=2)*13.
        if isinstance(col,str):col=rgb(col)
        colors=np.ones((len(q),4));colors[:,:3]=np.broadcast_to(col,p.shape).reshape(-1,3).clip(0,1)
        if isinstance(skin,(int,np.integer)):
            joints=np.zeros((len(q),4),dtype=np.uint16)
            weights=np.zeros((len(q),4));joints[:,0]=int(skin);weights[:,0]=1.
        else:
            joints,weights=skin(q)
            assert np.allclose(weights.sum(axis=1),1.)
        # Repeated keys of a skinning profile can address the same bone twice.
        # Merge their weights and clear unused lanes before glTF encoding.
        for j in range(1,4):
            for i in range(j):
                dup=joints[:,i]==joints[:,j]
                weights[dup,i]+=weights[dup,j]
                weights[dup,j]=0.
        joints[weights==0]=0
        assert np.allclose(weights.sum(1),1) and np.min(weights)>=0.
        keep=np.unique(tri)
        assert np.all(np.linalg.norm(vn[keep],axis=1)>1.e-9)
        rev=np.zeros(len(q),dtype=np.uint32);rev[keep]=np.arange(len(keep))
        self.items.append([v[keep] for v in (q,unit(vn),uv.reshape(-1,2),colors,joints,weights)])
        self.tris.append(rev[tri]+self.n);self.n+=len(keep)
    def dump(self,f,name):
        arrays=[np.concatenate(group) for group in zip(*self.items)]
        tri=np.concatenate(self.tris)
        assert np.max(tri)<self.n and np.all(np.isfinite(arrays[0]))
        for i,v in enumerate(arrays):v.astype('<u2' if i==4 else '<f4').tofile(f)
        tri.astype('<u4').tofile(f)
        return dict(name=name,vertices=self.n,triangles=len(tri))

def weights_by(x,keys):
    keys=sorted(keys)
    ids=np.array([j for _,j in keys]);v=np.array([p for p,_ in keys])
    a=np.clip(np.searchsorted(v,x),1,len(v)-1)
    f=np.clip((x-v[a-1])/(v[a]-v[a-1]),0.,1.)
    jj=np.zeros((len(x),4),dtype=np.uint16);ww=np.zeros(jj.shape)
    jj[:,0]=ids[a-1];jj[:,1]=ids[a];ww[:,0]=1.-f;ww[:,1]=f
    return jj,ww

def loft(part,centres,rx,rz,col,skin,n=20,front=(0.,0.,1.),axis=(0.,1.,0.),warp=None,span=(-pi,pi),flip=False):
    c=np.asarray(centres,float)
    a=np.linspace(*span,n+1)[None,:]
    d=unit(np.gradient(c,axis=0)) if axis is None else unit(np.broadcast_to(axis,c.shape))
    x=unit(np.cross(d,front));z=unit(np.cross(x,d))
    assert np.min(np.linalg.norm(x,axis=1))>.94
    u=(np.broadcast_to(rx,(len(c),))[:,None]*sin(a))[:,:,None]*x[:,None,:]
    v=(np.broadcast_to(rz,(len(c),))[:,None]*cos(a))[:,:,None]*z[:,None,:]
    t=np.linspace(0,1,len(c))[:,None]
    p=c[:,None,:]+u+v
    if warp:p=warp(p,a,t,c[:,None,:])
    color=col(a,t,p) if callable(col) else col
    part.patch(p,color,skin,abs(span[1]-span[0]-2*pi)<1e-6,flip=flip)
    return p
def stack(part,rows,col,skin,n=26,**kw):
    # y, x-radius, z-radius, z-centre, optional x-centre
    return loft(part,[[r[4] if len(r)>4 else 0,r[0],r[3]] for r in rows],[r[1] for r in rows],[r[2] for r in rows],col,skin,n,**kw)
def bead(part,c,r,col,skin,n=10,m=7):
    angles=np.linspace(-1.54,1.54,m)
    x,y,z=np.broadcast_to(r,(3,))
    return stack(part,[(c[1]+y*sin(a),x*cos(a),z*cos(a),c[2],c[0]) for a in angles],col,skin,n)
def pipe(part,points,r,col,skin,n=8):
    pts=np.asarray(points)
    dr=unit(np.gradient(pts,axis=0))
    i=np.argmin(np.max(abs(dr),axis=0))
    tangent=np.eye(3)[i]
    return loft(part,pts,r,r,col,skin,n,front=tangent,axis=None)
def ellipse(x,y,z,rx,rz,n=26):
    a=np.linspace(-pi,pi,n+1)
    return np.stack([x+rx*sin(a),y+0*a,z+rz*cos(a)],1)
def band(part,c,a,b,h,col,skin,n=28):
    x,y,z=c
    k=min(.12*h,.0025)
    return stack(part,[(y+t,a+r,b+r,z,x) for t,r in [(-h*.5,-k),(-h*.5+k,0),(h*.5-k,0),(h*.5,-k)]],col,skin,n)

# Woollen body, undershirt, accent cloth, leather, embroidery, metal.
palette=[
 ('386054','eee1bb','9e4735','653421','dcb55b','cca558'),
 ('435159','c1b19a','703920','60341e','b38758','b7ada0'),
 ('315d46','c4b887','b5892c','724527','efd88e','bc9e53'),
 ('223e60','d6ceae','7b3340','523423','c8a05a','d9b869'),
 ('a1412e','cda967','263e51','493329','f0bb58','b78740'),
 ('602b4d','d0b488','147173','59301e','ecbb5e','edbe60'),
 ('62583d','aaa78d','576c42','46331d','b09968','8f8577'),
 ('aa5328','e9daba','425674','62361e','dcac5c','a48761'),
 ('254771','808687','bf862b','483326','d9b864','929da5'),
 ('23576c','d0ded4','8e3043','4b2930','efc773','cfac46')
]
def build(root,p,folder):
    ident=p['id'];k=int(ident[1:3])
    source,attr=model(root/'exports'/(ident+'.glb'))
    s=source['skins'][0]
    joints=[source['nodes'][i]['name'].replace('mixamorig','') for i in s['joints']]
    assert len(joints)==52 and joints[:6]==['Hips','Spine','Spine1','Spine2','Neck','Head']
    bones=np.linalg.inv(attr(s['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1))[:,:3,3].astype(float)
    joint=joints.index
    body=next(o['mesh'] for o in source['nodes'] if o.get('name')=='Fitted body')
    attrs=source['meshes'][body]['primitives'][0]['attributes']
    v=attr(attrs['POSITION']);js=attr(attrs['JOINTS_0']);ws=attr(attrs['WEIGHTS_0'])
    dominant=js[np.arange(len(v)),ws.argmax(1)]
    torso=v[np.isin(dominant,[0,1,2,3,6,27])]
    main,shirt,accent,hide,thread,gold=palette[k-1]
    wool=Part();trim=Part()
    woman=k in (1,3,6,8,10)
    height=float(v[:,1].max());sf=height/1.76
    hip=bones[0,1];waist=bones[2,1]-.018*sf;chest=bones[3,1]
    neck=bones[4,1];sh=bones[7,1];sw=bones[7,0];nz=bones[4,2]
    hipt=bones[joint('LeftUpLeg'),1]
    chestW=sw*(.96 if woman else .99)
    topW=sw+.027*sf
    pelvis=max(.157*sf,bones[joint('LeftUpLeg'),0]+.087*sf)
    def measure(y):
        r=torso[abs(torso[:,1]-y)<.024]
        assert len(r)>3
        return float(np.max(abs(r[:,0]))),float(np.min(r[:,2])),float(np.max(r[:,2]))
    w0,l0,r0=measure(waist)
    waistW=np.clip(w0+.012*sf,.131*sf,sw*.99)
    waistD=(r0-l0)/2+.008*sf;waistZ=(l0+r0)/2
    _,lo,hi=measure(chest-.06*sf)
    chestD=(hi-lo)/2+.008*sf;chestZ=(hi+lo)/2
    chestW=max(waistW+.008*sf,chestW)
    hipD=waistD+.016*sf;hipZ=waistZ-.012*sf
    nr=(.072 if woman else .091)*sf
    def trunk(q):
        return weights_by(q[:,1],[(hip,0),((hip+waist)/2,1),(waist+.05*sf,2),(chest,3),(neck-.032,3),(neck+.055,4)])
    def cloth(q):
        jj,ww=trunk(q)
        low=q[:,1]<(hip-.005)
        if low.any():
            blend=ease((hip-.005-q[low,1])/(.24*sf))
            side=ease(.5+q[low,0]/(.18*sf))
            jj[low]=[0,joint('LeftUpLeg'),joint('RightUpLeg'),0]
            ww[low]=np.stack([1-blend,blend*side,blend*(1-side),0*blend],1)
        return jj,ww
    # A shaped doublet with sloped shoulders. The neck and cuffs overlap the cut ends of the skin.
    rows=[
      (waist-.041,waistW+.013,waistD+.008,waistZ),
      (waist-.012,waistW+.005,waistD+.002,waistZ),
      (waist+.024,waistW+.002,waistD,waistZ),
      (waist+.058,waistW+.017,waistD+.011,waistZ),
      (mix(waist,chest,.58),.55*chestW+.45*waistW,.75*chestD+.25*waistD,chestZ),
      (chest-.042*sf,chestW,chestD,chestZ),
      (chest,chestW*1.013,chestD*.98,chestZ-.005),
      (sh-.016,topW,chestD*.90,chestZ-.009),
      (sh+.026,topW*.96,chestD*.82,nz+.012),
      (neck-.026,sw*.82,chestD*.70,nz+.006),
      (neck+.009,nr*.94,nr*.95,nz),
      (neck+.014,nr*.71,nr*.71,nz)]
    rows.sort()
    tunic=shirt if k in (1,2,7,8) else main
    sleeve=shirt if k in (1,2,3,7,8,9) else accent if k==10 else main
    def folds(s,t):
        return 1+.016*cos(s*10+t*3)+.011*sin(s*7-t*1.2)
    def bodice_warp(q,a,t,c):
        f=1+(folds(a,t)-1)*(.35+np.exp(-((t-.23)/.25)**2))
        return c+(q-c)*f[:,:,None]
    stack(wool,rows,tunic,trunk,40,warp=bodice_warp)
    def profile(y):
        return tuple(np.interp(y,[r[0] for r in rows],[r[i] for r in rows]) for i in [1,2,3])
    def front(y,x=0,offset=.006):
        w,d,z=profile(y)
        return [x,y,z+d*math.sqrt(max(.05,1-(x/w)**2))+offset]
    def front_patch(bottom,top,width,color,offset,centre=lambda y:0,under=trunk):
        y=np.linspace(bottom,top,18)[:,None]
        X=width(y)*np.linspace(-1,1,11)[None,:]+centre(y)
        q=np.array([[front(a[0],x,offset) for x in xs] for a,xs in zip(y,X)])
        wool.patch(q,color,under,False)
        return q
    outer=hide if k==2 else main
    if k in (1,2,7,8):
        tab=front_patch(waist,sh-.038*sf,lambda t: .77*waistW+(t-waist)*.022,outer,.011)
        for side in (-1,1):
            # Trace both sides of the actual tunic surface, from bib over shoulder to belt.
            D=.021*sf if k!=7 else .034*sf
            X0=min(.60*waistW,sw*.54)
            def along(y):
                return side*(mix(X0,sw*.56,ease((y-sh+.06)/.10)))
            sides=[]
            for u in (-1,0,1):
                seq=[]
                for face in (1,-1):
                    end=sh-.061 if face==1 else waist
                    levels=sorted(set([end]+[r[0] for r in rows if end<r[0]<neck-.012]+[neck-.012]))
                    if face<0: levels.reverse()
                    for y in levels:
                        w,d,z=profile(y)
                        xx=along(y)+u*D
                        if face<0:xx*=.38+.62*ease((y-waist)/(.30*sf))
                        zz=z+face*(d*math.sqrt(max(.02,1-(xx/w)**2))+.016)
                        seq.append([xx,y,zz])
                    if face==1:
                        seq.append([along(neck)+u*D,neck+.005,nz+.012])
                sides.append(seq)
            ribbon=np.stack(sides,axis=1)
            wool.patch(ribbon,outer,trunk,False)
            for seq in [ribbon[:,0],ribbon[:,2]]:
                pipe(trim,seq,.0026,thread,trunk,5)
            for y in [sh-.061,sh-.043]:
                bead(trim,front(y,along(y),.021),[.005,.005,.0035],gold,trunk,8,5)
        pipe(trim,tab[-1],.004,thread,trunk)
    if k in (1,3,5,6,8,10):
        y0=waist+.041;y1=(sh-.055 if k in (1,8) else chest+.02)
        for side in (-1,1):
            pts=[front(t,side*(.018+.016*(t-y0)/(y1-y0)),.016) for t in np.linspace(y0,y1,9)]
            pipe(trim,pts,.0037,thread,trunk,6)
            for j in range(5):
                ya=mix(y0,y1,j/5);yb=mix(y0,y1,(j+1)/5)
                pipe(trim,[front(ya,side*(.018+.0032*j),.018),front(yb,-side*(.021+.0032*j),.018)],.0024,thread,trunk,6)
    else:
        for t in np.linspace(waist+.046,sh-.07,6):
            bead(trim,front(t,.007,.018),[.007,.007,.005],gold,trunk,8,6)
    collarH=(.047 if k in (4,6,9,10) else .027)*sf
    stack(wool,[(neck-.039,nr*1.24,nr*1.16,nz+.012),(neck-.018,nr*1.34,nr*1.27,nz+.006),
                 (neck+.004,nr*1.05,nr*1.08,nz+.007),(neck+collarH,nr*1.07,nr*1.12,nz+.008),
                 (neck+collarH+.002,nr*.57,nr*.61,nz+.008)],accent if k in (3,4,5,6,7,10) else shirt,trunk,34)
    band(trim,[0,neck+collarH-.005,nz+.008],nr*1.085,nr*1.14,.007,thread,trunk)
    # Trousers, long boots and sleeves share joint centres with this specific skeleton.
    for side in ['Left','Right']:
        sign=1 if side=='Left' else -1
        arm,elbow,hand,thigh,knee,foot,toe=[joint(side+a) for a in ('Arm','ForeArm','Hand','UpLeg','Leg','Foot','ToeBase')]
        A,E,W,T,K,F,D=bones[[arm,elbow,hand,thigh,knee,foot,toe]]
        def sleeve_skin(q):
            a=unit(E-A);b=unit(W-E)
            w=(q-E)@unit(a+b)
            jj,ww=weights_by(w,[(-.086,arm),(.079,elbow)])
            f=ease(((q-A)@a+.029)/.118)
            jj[:,2]=3;ww[:,2]=1-f;ww[:,:2]*=f[:,None]
            return jj,ww
        def sleeve_pt(t):
            return mix(A,E,t) if t<=1 else mix(E,W,t-1)
        puff=1.27 if k in (1,6,8,10) else 1.0
        baseR=(.051 if woman else .066)*sf
        cuff=(.035 if woman else .044)*sf
        blueprint=[(-.22,.012*sf),(-.168,baseR*.70),(-.104,baseR*1.04),(-.016,baseR*1.22),(.10,baseR*1.27),(.28,baseR*1.21),
                  (.61,baseR*1.07),(.85,baseR*.98),(.94,baseR*1.08),(1.02,baseR*.95),
                  (1.14,baseR*1.14*puff),(1.29,baseR*1.17*puff),(1.48,baseR*1.06*puff),
                  (1.68,baseR*.99*puff),(1.78,baseR*.91*puff),(1.84,cuff*.94),(1.98,cuff*.96)]
        # Orient every section from the wrist toward the shoulder.
        cc=[sleeve_pt(t) for t,r in blueprint[::-1]];radius=[r for t,r in blueprint[::-1]]
        def sleeve_ruffle(q,a,t,c):
            return c+(q-c)*(1+(.05*sin(9*a+2*t)+.021*cos(5*a-t))*sin(pi*t)**.6)[:,:,None]
        loft(wool,cc,radius,radius,sleeve,sleeve_skin,18,axis=None,warp=sleeve_ruffle)
        def tube_band(t1,t2,r,color):
            pts=[sleeve_pt(t) for t in (t2,t2-.014,t1+.014,t1)]
            rr=np.array([.92,1,1,.95])*r
            loft(trim,pts,rr,rr,color,sleeve_skin,16,axis=None)
        tube_band(1.81,2.025,cuff*1.14,hide if k in (2,4,5,7,9) else main)
        for t in (1.84,1.98):tube_band(t-.019,t+.019,cuff*1.16,thread)
        if k in (2,5,7,9):
            tube_band(.44,.55,baseR*1.25,hide)
        if k==9:
            rr=baseR*1.48
            pts=[sleeve_pt(t) for t in (.44,.38,.20,.01,-.11,-.22)]
            radii=np.array([.94,1,.99,.97,.78,.08])*rr
            loft(trim,pts,radii,radii,gold,sleeve_skin,22,axis=None)
            tube_band(.38,.45,rr*1.04,thread)
        def leg_skin(q):
            return weights_by(q[:,1],[(F[1]-.02,foot),(F[1]+.065,knee),(K[1]-.09,knee),(K[1]+.09,thigh),(T[1]-.095,thigh),(T[1]+.055,0)])
        def legpoint(t):
            return mix(F,K,t) if t<=1 else mix(K,T,t-1)
        # Dark hose also cover the legs below the dresses.
        thighR=.074*sf if k==2 else .069*sf
        rset=[(.28,.047),(.60,.065),(.68,.066),(.75,.076),(.87,.073),(.95,.06),(1.03,.066),
             (1.20,.077),(1.50,thighR/sf),(1.81,thighR/sf*1.16),(2.04,thighR/sf*1.07),(2.18,.042)]
        pts=[legpoint(t) for t,r in rset];rr=np.array([r for t,r in rset])*sf
        loft(wool,pts,rr,rr*1.02,('354259' if k in (2,5,9) else '55473a'),leg_skin,20,axis=None)
        shin=.88 if k in (2,5,9) else .68
        rset=[(-.06,.052),(.02,.062),(.09,.058),(.13,.05),(.17,.057),(.25,.054),
               (shin-.12,.078),(shin-.01,.082),(shin,.081)]
        pts=[legpoint(t) for t,r in rset];rr=np.array([r for t,r in rset])*sf*(.91 if woman else 1)
        loft(trim,pts,rr,rr*1.08,hide,leg_skin,20)
        band(trim,legpoint(shin-.043),rr[-1]*1.09,rr[-1]*1.16,.045,hide,leg_skin,20)
        if k in (5,7,9):
            for t in np.linspace(.29,shin-.13,4):
                ra=np.interp(t,[v[0] for v in rset],rr)
                band(trim,legpoint(t),ra+.004,ra*1.08+.004,.012,thread if k==7 else '332520',leg_skin,18)
        fc=F.copy();fc[2]+=.055*sf;fc[0]+=(D[0]-F[0])*.48
        shoe=[(.004,.061,.14,.012),(.021,.065,.145,.012),(.04,.065,.145,.013),(.067,.060,.123,.006),
              (.090,.056,.095,-.011),(.112,.051,.064,-.037),(.140,.045,.052,-.049)]
        def footrow(seq):
            return [(y*sf,w*sf,d*sf,fc[2]+z*sf,fc[0]) for y,w,d,z in seq]
        stack(trim,footrow(shoe),hide,foot,20)
        stack(trim,footrow([(.001,.0005,.001,.012),(.001,.060,.141,.012),(.003,.067,.148,.012),(.023,.067,.148,.012),(.027,.063,.145,.012)]),'2f2220',foot,20)
    # Pleated lower garments and fitted heraldic panels.
    hem=([0,.164,.667,.232,.264,.645,.112,.593,.307,.541,.145][k])*sf
    flare=[0,.351,.222,.323,.285,.239,.382,.237,.322,.269,.352][k]*sf
    wave=(.016 if woman else .006)*sf
    reps=[0,24,11,18,16,12,28,12,16,14,22][k]
    def shell(y,s,pad=0):
        y,s=np.broadcast_arrays(y,s)
        h=np.clip((hip-y)/max(.05,hip-hem),0,1)
        t=ease((y-hip)/max(.06,waist-hip))
        w=pelvis+.030*sf+(flare-pelvis-.030*sf)*h**1.24
        z=hipZ-.014*h*h-.011*(1-h)*(1-t)
        d=hipD+.026*sf+(flare*.79-hipD-.026*sf)*h**1.2
        w=mix(w,waistW+.004,t)
        d=mix(d,waistD+.004,t)
        z=mix(z,waistZ,t)
        folds=wave*(.31+.69*h)*(1-t*.7)*(cos(reps*s+.27*sin(s*3)+.38*h)+.23*cos(2*reps*s)+.48*sin(6*s+h))
        return np.stack([(w+folds+pad)*sin(s),y,z+(d+folds+pad)*cos(s)],axis=-1)
    def drape(y0,y1,span,col,pad=0,n=52,m=12,shift=0.,wobble=.0):
        rr=np.linspace(0,1,m)[:,None]
        tt=np.linspace(*span,n+1)[None,:]
        ss=tt+shift*rr
        yy=mix(y0,y1,rr)+(wobble*sin(3*ss+.5)+wobble*.5*sin(7*ss))*(1-rr)
        q=shell(yy,ss,pad)
        cc=col(ss,rr,q) if callable(col) else col
        wool.patch(q,cc,cloth,abs(span[1]-span[0]-2*pi)<1e-6)
        return q
    def hemline(q,col,r=.004):
        pipe(trim,q,r,col,cloth,6)
    lower=accent if k in (3,6,8) else main
    n=reps*4
    skirt=drape(hem,waist+.012,(-pi,pi),lower,n=n,wobble=.007 if woman else .003)
    hemline(skirt[0],thread)
    stripe=drape(hem+.018,hem+.034,(-pi,pi),thread,.0025,n,2)
    if k in (1,2,8):
        col={1:'ded0a9',2:'764522',8:'a28557'}[k]
        a0=hem+([0,.086,-.191,0,0,0,0,0,-.045][k])*sf
        r=np.linspace(0,1,16)[:,None];angle=np.linspace(-.71,.71,34)[None,:]
        y=mix(a0,waist,r)+.071*(angle/.71)**6*(1-r)**6
        q=shell(y,angle,.012)
        if k in (2,8):q[:,:,2]+=(1-r)*.031
        wool.patch(q,col,cloth,False)
        for t in (q[:,0],q[:,-1],q[0]):hemline(t,thread,.0031)
        if k==1:
            for j in (1,2):hemline(q[j],'88503c',.0036)
        if k in (2,8):
            # Pocket, top seam and small rivets.
            pocket=q[8:13,7:26].copy()
            pocket[:,:,2]+=.009
            wool.patch(pocket,hide if k==2 else 'b79a71',cloth,False)
            for t in (pocket[-1],pocket[0]):hemline(t,thread,.003)
            for c in (pocket[-1,0],pocket[-1,-1]):bead(trim,c,.007,gold,cloth,7,5)
    if k in (3,4,6,9,10):
        panel={3:main,4:accent,6:main,9:accent,10:accent}[k]
        a=.49 if k==9 else .28 if k==4 else .61
        gp=drape(hem+.048,waist+.009,(-a,a),panel,.009,30,18)
        for seq in (gp[:,0],gp[:,-1],gp[0]):hemline(seq,thread,.004)
        if k in (4,6,10):
            for y in np.linspace(hem+.12,waist-.095,5):
                c=shell(np.array([y]),np.array([0]),.017)[0]
                bead(trim,c,[.008,.014,.005],gold,cloth,7,6)
        if k==9:
            tab=front_patch(waist,sh+.004,lambda t:.095+(t-waist)*.072,accent,.014)
            for seq in (tab[:,0],tab[:,-1],tab[-1]):pipe(trim,seq,.004,thread,trunk,6)
            centre=chest-.063
            for scale,colour,pad in [(1,'f3da8b',.024),(.66,main,.028)]:
                q=np.array([[front(centre+dy*scale,dx*scale,pad) for dx in [-w,w]] for dy,w in [(-.076,.002),(.012,.065),(.074,.002)]])
                trim.patch(q,colour,trunk,False)
    beltH=(.068 if k in (2,5,6,9) else .049)*sf
    by=waist+.006
    a=waistW+.030;b=waistD+.033
    band(trim,[0,by,waistZ],a,b,beltH,accent if k in (3,6,10) else hide,trunk,44)
    for dy in (-.39,.39):band(trim,[0,by+dy*beltH,waistZ],a+.001,b+.001,.004,thread,trunk,44)
    bz=waistZ+b+.004
    for side in (-1,1):
        for x,y,rx,ry in [(side*.033,0,.005,.024),(0,side*.022,.035,.005)]:
            bead(trim,[x,by+y,bz],[rx,ry,.005],gold,trunk,8,6)
        for dx in [.07,.105]:
            bead(trim,[dx*side,by,bz-.004+b*(np.sqrt(1-(dx/a)**2)-1)],[.005,.005,.006],gold,trunk,8,5)
    bead(trim,[.012,by,bz],[.022,.0045,.0045],gold,trunk,8,5)
    if k in (1,3,7,8,10):
        x=.144*sf*(1 if k not in (1,) else -1)
        z=max(waistZ+.112*sf,.111)
        bead(trim,[x,by-.082,z],[.063*sf,.074*sf,.044*sf],hide,cloth,16)
        bead(trim,[x,by-.047,z+.017],[.059*sf,.041*sf,.036*sf],'805135',cloth,14)
        bead(trim,[x,by-.054,z+.054],[.008,.009,.005],gold,cloth)
    # Each tool hangs off the pelvis, to avoid bending a rigid object like cloth.
    def oval(c,r,col,mat=trim,n=10):
        bead(mat,c,r,col,0,n,6)
    def rod(points,r,col,n=7):
        pipe(trim,points,r,col,0,n)
    def timber(c,size,col):
        # Rounded rectangular cross-section for books, tools and bags.
        x,h,z=size
        cx,cy,cz=c
        def square(q,a,t,o):
            return o+(q-o)/((sin(a)**6+cos(a)**6)**(1/6))[:,:,None]
        stack(trim,[(cy+h*t,x*w,z*w,cz,cx) for t,w in [(-1,.001),(-1,.90),(-.83,1),(.83,1),(1,.9),(1,.001)]],col,0,16,warp=square)
    def tie(x,z,drop=.110):
        y=by
        p=[(x,y+.025,z-.036),(x,y+.038,z-.002),(x,y+.028,z+.008),(x,y-drop,z+.008)]
        trim.patch(np.array(p)[:,None,:]+np.array([[-.013,0,0],[.013,0,0]])[None,:,:],hide,0,False)
        oval([x,y+.016,z+.01],[.005,.005,.004],gold)
    if k==1:
        # Embroidered ears of wheat on the linen apron.
        def ear(x,yt,pitch):
            def mark(r,dx=0):
                return shell(yt+r,x+pitch*r+dx,.018)
            pipe(trim,[mark(r) for r in np.linspace(0,.154,13)],.0026,'bb7a32',cloth,5)
            for i in range(4):
                for sign in (-1,1):
                    r=.068+i*.020
                    pipe(trim,[mark(r),mark(r+.012,.018*sign),mark(r+.031,.038*sign)],
                         [.0007,.0053,.0009],'bc7e34',cloth,6)
        ear(0,.339,0)
        ear(.062,.295,.82);ear(-.062,.295,-.82)
    if k==2:
        # Smith's hammer held by a loop on the right.
        x=-.16*sf;z=bz-.025
        tie(x,z)
        rod([[x+.068,by-.319,z+.037],[x,by-.051,z+.03],[x-.015,by+.012,z+.025]],[.015,.018,.019],'9f6439',10)
        timber([x,by-.076,z+.035],[.088,.032,.029],'4f514d')
        timber([x+.081,by-.076,z+.035],[.013,.035,.031],'96918a')
        timber([x-.087,by-.076,z+.035],[.011,.023,.022],'85817c')
        for y in np.linspace(.225,.285,3):
            band(trim,[x+(y-.055)*.25,by-y,z+.036],.017,.017,.007,hide,0,10)
    if k==3:
        for i,col in enumerate(('628d7c','a65e27','827642')):
            x=-.137+.063*i;z=bz+.002-.042*(i==0)
            tie(x,z,.075)
            y=by-.108+.012*i
            oval([x,y,z+.006],[.032,.04,.031],col,trim,14)
            band(trim,[x,y+.039,z+.006],.017,.017,.024,gold,0,12)
            band(trim,[x,y+.054,z+.006],.012,.012,.014,'835a37',0,10)
            band(trim,[x,y-.002,z+.006],.0325,.0325,.011,hide,0,14)
    if k==4:
        x=.117;z=bz-.001
        tie(x-.028,z);tie(x+.029,z)
        y=by-.148
        timber([x,y,z],[.079,.103,.022],'5f3422')
        timber([x,y,z+.011],[.073,.099,.017],'cbac70')
        timber([x,y,z+.035],[.079,.104,.007],'713839')
        timber([x-.065,y,z+.039],[.014,.104,.009],hide)
        for corner in (-1,1):
            for side in (-1,1):
                timber([x+side*.063,y+corner*.09,z+.045],[.012,.009,.003],gold)
        oval([x+.006,y,z+.048],[.027,.04,.004],gold)
        oval([x+.006,y,z+.052],[.019,.030,.003],main)
        timber([x+.066,y,z+.052],[.019,.013,.005],hide)
    if k==5:
        x=.112;z=bz+.013
        tie(x-.049,z);tie(x+.054,z-.021)
        y=by-.106
        timber([x,y,z],[.111,.085,.042],hide)
        timber([x,y+.029,z+.033],[.115,.05,.016],'815334')
        rod([[x-.109,y-.022,z+.048],[x+.11,y-.022,z+.048]],.0033,thread)
        for j in [-1,1]:
            timber([x+.068*j,y,z+.05],[.015,.072,.005],hide)
            oval([x+.068*j,y-.025,z+.054],[.009,.009,.004],gold)
        oval([x,y-.008,z+.056],[.022,.023,.005],'8f2f28')
        oval([x,y-.008,z+.061],[.009,.011,.003],gold)
    if k in (6,10):
        # Draped girdle chains.
        for j in range(2 if k==6 else 1):
            t=np.linspace(-1,1,31)
            pts=shell(by-.022-(.104+.043*j)*(1-t*t),t*.98,.032)
            pipe(trim,pts,.0038,thread,cloth,6)
            for point in pts[2:-2:2]:
                bead(trim,point,[.006,.009,.006],gold,cloth,7,5)
            if j or k==10:
                bead(trim,pts[15]-[0,.021,0],[.023,.032,.009],gold,cloth,12)
                bead(trim,pts[15]-[0,.021,-.007],[.016,.025,.006],accent if k==6 else main,cloth,10)
    if k==7:
        x=-.137*sf;z=bz-.027
        for j in range(4):
            t=np.linspace(0,2*pi,31)
            pts=np.stack([x+(.079-.013*j)*sin(t),by-.14+(.116-.014*j)*cos(t),z+.009*j+.011*sin(2*t)],1)
            rod(pts,.0087,'b7915b' if j%2 else 'bfa16c',6)
        timber([x,by-.037,z+.022],[.021,.055,.023],hide)
        oval([x,by-.021,z+.043],.007,gold)
        rod([[x+.063,by-.156,z+.012],[x+.068,by-.243,z+.003],[x+.025,by-.301,z+.018]],.0079,'b7915b')
    if k==8:
        # Throwing tools in the potter's apron pocket.
        for j in [-1,1]:
            y=by-.148;z=bz+.022
            rod([[j*.027,y-.074,z-.014],[j*.035,y-.023,z-.007],[j*.041,y+.014,z]],
                [.011,.012,.009],'7d4e2c')
            if j==1:
                pts=[[.041+.015*sin(t),y+.034+.021*cos(t),z] for t in np.linspace(-pi,pi,15)]
                rod(pts,.0035,'8d9593')
            else:
                oval([-.041,y+.021,z],[.018,.032,.007],'b98955')
    if k==9:
        x=.174;z=bz-.047
        tie(x,z)
        # Scabbard, guard, grip and pommel.
        def here(t):return [x-.15*t,by+t,z-.008*t]
        rod([here(t) for t in [-.663,-.629,-.124,-.082]],[.004,.021,.028,.028],hide,10)
        rod([here(-.671),here(-.624)],[.005,.022],gold,10)
        rod([here(-.104),here(-.074)],.03,thread,10)
        rod([here(-.077),here(.108)],.014,'332321',10)
        for t in np.linspace(-.04,.080,6):
            rod([here(t-.003),here(t+.003)],.0155,'aa8347')
        rod([[x-.084,by-.073,z],[x,by-.063,z],[x+.094,by-.038,z]],[.009,.014,.009],thread,9)
        oval(here(.115),[.023,.026,.023],thread)
        oval(here(.115),[.014,.017,.026],main)
    if k in (3,4,5,6,7,10):
        cape={3:main,4:main,5:accent,6:main,7:accent,10:accent}[k]
        length=([0,0,0,.185,.240,.15,.197,.155,0,0,.171][k])*sf
        drop=([0,0,0,.45,.37,.31,.215,.305,0,0,.445][k])*sf
        r=np.linspace(0,1,14)[:,None];a0=np.linspace(.062,2*pi-.062,64)[None,:]
        theta=a0+.31*sin(a0/2)*cos(a0/2)*(1-r)
        change=(1-cos(theta))*.5
        yy=neck+.029-length*(1-r)**1.39-drop*change*(1-r)**1.45
        cr=nr*.87+(topW+.085-nr*.87)*np.sqrt(1-r)+.012*sin(theta*13)*(1-r)
        dz=nr*.89+(chestD+.068-nr*.89)*np.sqrt(1-r)+.012*sin(theta*13)*(1-r)
        x=cr*sin(theta);z=mix(nz+.012,chestZ,.84*(1-r))+dz*cos(theta)
        q=np.stack([x,yy,z],axis=-1)
        # Keep the front open to show the closure.
        wool.patch(q,cape,trunk,False)
        for seq in [q[:,0],q[:,-1],q[0],q[1]]:pipe(trim,seq,.004 if seq.shape[0]<20 else .005,thread,trunk,6)
        cc=q[-5,0].copy()
        bead(trim,cc,[.027,.028,.011],gold,trunk,14)
        bead(trim,cc+[0,0,.008],[.016,.016,.009],accent,trunk)
    if k in (5,7,9):
        path=[front(mix(waist+.028,sh-.055,t),(.67-1.42*t)*min(waistW,sw),.034) for t in np.linspace(0,1,18)]
        strip=np.array([[q+np.array([sg*.023,sg*.014,0]) for sg in (-1,1)] for q in map(np.asarray,path)])
        trim.patch(strip,hide,trunk,False)
        for seq in (strip[:,0],strip[:,1]):pipe(trim,seq,.002,thread,trunk,5)
        bead(trim,np.array(path[9])+[0,0,.006],[.025,.022,.005],gold,trunk)

    # A head-space frame centred between the eyes makes small accessories portable.
    eye_mesh=next(o['mesh'] for o in source['nodes'] if o.get('name')=='Right eye')
    eye=attr(source['meshes'][eye_mesh]['primitives'][0]['attributes']['POSITION']).mean(0).astype(float)
    eye[0]=0
    ey,ez=eye[1:];hs=(height-ey)/.110
    def headpt(x,y,z):
        return np.array([0.,ey,ez])+np.array((x,y,z))*hs
    def hat(part,profiles,col,warp=None,n=36):
        return stack(part,[(ey+y*hs,a*hs,b*hs,ez+z*hs,x*hs) for y,a,b,z,x in profiles],col,5,n,warp=warp)
    def cord(coords,r,col=thread):
        pipe(trim,[headpt(*a) for a in coords],np.array(r)*hs,col,5,7)
    def circlet(y,a,d,z,r,col,tilt=0,drop=0):
        angles=np.linspace(-pi,pi,45)
        cord([[a*sin(t),y+tilt*sin(t)-drop*cos(t),z+d*cos(t)] for t in angles],r,col)
    def stone(x,y,z,r,col,part=trim):
        bead(part,headpt(x,y,z),hs*np.array(r),col,5,12,8)
    def plume(x,y,z,sign,shade):
        # Curving vane with a central rib and a few parted barbs.
        t=np.linspace(0,1,25)
        c=np.array([headpt(x+sign*(.134*q-.024*q*q),y+.170*q-.060*q*q,z+.055*q-.14*q*q) for q in t])
        w=np.sin(pi*t)**.76*(.024+.009*t)*hs
        w[[8,15,17,20]]*=.67
        wide=w[:,None]*np.array([.78,-.63*sign,0])[None,:]
        s=np.stack([c-wide,c+[0,0,.005],c+wide],axis=1)
        wool.patch(s,shade,5,False)
        pipe(trim,c+[0,0,.006],np.linspace(.0028,.0006,len(t)),thread,5,6)
    if k==1:
        ey+=.012*hs
        # A baker's tied linen kerchief. The long braid stays free behind it.
        def kerchief(q,t,r,c):
            q[:,:,1]+=.011*sin(t)*(.8-r)+.012*cos(t)*(1-r)
            q[:,:,2]+=.002*sin(8*t)*(1-r)
            return q
        hat(wool,[(.008,.097,.123,-.079,0),(.025,.098,.124,-.079,0),(.055,.105,.122,-.082,.002),
                  (.087,.102,.123,-.09,.003),(.117,.084,.11,-.102,.003),(.131,.057,.076,-.104,0),
                  (.135,.001,.001,-.105,0)],shirt,kerchief)
        hat(wool,[(.009,.098,.125,-.079,0),(.012,.102,.126,-.079,0),(.029,.103,.126,-.079,0),
                  (.032,.096,.119,-.079,0)],accent,kerchief)
        circlet(.019,.103,.126,-.079,.0024,thread,.005,-.01)
        stone(.063,.007,-.186,[.032,.023,.023],accent,wool)
        for i in [0,1]:
            hat(wool,[(-.124+i*.033,.013,.008,-.199-i*.011,.088+i*.03),(-.088,.022,.014,-.207-i*.013,.085+i*.026),
                      (-.037,.018,.013,-.19-i*.015,.077+i*.023),(.012,.012,.008,-.181,.06)],accent,n=12)
        ey-=.012*hs
    if k in (3,6,8):
        if k==3:
            circlet(.046,.108,.133,-.088,.0055,'92703d',0,.014)
            circlet(.051,.109,.133,-.089,.0025,thread,0,.014)
            for i,t in enumerate([-.94,-.66,-.42,.24,.46,.59,.79,1.02,1.22]):
                x=.111*sin(t);z=-.086+.135*cos(t);y=.047-.012*cos(t)
                stone(x,y,z,[.014,.007,.012],'60853a' if i%2 else 'b78d36')
                if i not in (0,3,7):
                    size=.010 if i!=6 else .016
                    for a in np.arange(5)*pi*.4:
                        stone(x+size*sin(a),y+size*cos(a),z+.009,[size*.72,size*.78,size*.60],shirt if i%3 else 'cc7146',wool)
                    stone(x,y,z+.016,size*.46,thread)
        else:
            def wrap(q,a,t,c):
                q[:,:,1]+=.012*sin(a)*cos(pi*t)-.014*cos(a)*(1-t)
                return q
            col=accent
            hat(wool,[(.035,.10,.126,-.086,0),(.037,.116,.14,-.086,0),
                      (.048,.118,.141,-.086,0),(.061,.115,.141,-.086,0),(.073,.111,.135,-.086,0),(.076,.097,.107,-.086,0)],col,wrap)
            circlet(.039,.117,.141,-.086,.002,thread,.007,.01)
            circlet(.065,.115,.139,-.086,.002,thread,-.007,.003)
            if k==6:
                stone(0,.037,.057,[.021,.025,.006],gold)
                stone(0,.037,.064,[.014,.018,.007],'862d42')
                stone(0,.008,.057,[.005,.009,.005],gold)
            else:
                stone(-.11,.037,-.031,[.027,.023,.032],col,wool)
                for i in [-1,1]:
                    hat(wool,[(-.057+i*.018,.007,.019,-.05+i*.039,-.126),(-.034,.014,.028,-.047+i*.030,-.132),
                              (.002,.013,.022,-.042+i*.018,-.133),(.042,.013,.013,-.036,-.104)],col,n=14)
    if k in (4,5,7,9,10):
        shift=.013*hs if k in (4,5,7,9,10) else 0
        ey+=shift
        def slant(q,a,t,c):
            q[:,:,1]-=.017*sin(a)*(1-t)**.7 if k in (5,10) else 0
            return q
        brim=gold if k==9 else hide if k==5 else accent
        col={4:accent,5:main,7:accent,9:gold,10:main}[k]
        rad=.108 if k==7 else .119
        depth=.133 if k==7 else .144
        if k==7:
            top=[(.077,.102,.133,-.087,0),(.105,.092,.122,-.101,0),
                 (.13,.074,.098,-.128,0),(.146,.038,.057,-.138,0),(.148,.003,.003,-.147,0)]
        elif k==9:
            top=[(.074,.118,.145,-.087,0),(.108,.105,.131,-.087,0),(.139,.077,.089,-.087,0),
                 (.157,.033,.036,-.087,0),(.171,.014,.014,-.087,0),(.176,.001,.001,-.087,0)]
        else:
            dx={4:-.01,5:.034,10:.046}[k]
            top=[(.082,.132,.155,-.093,dx*.42),(.107,.143,.162,-.094,dx),(.133,.118,.148,-.10,dx*1.14),
                 (.148,.081,.109,-.103,dx*1.1),(.152,.028,.057,-.103,dx),(.15,.001,.001,-.103,dx)]
        hat(trim if k==9 else wool,[(.026,rad*.92,depth*.92,-.087,0),(.035,rad,depth,-.087,0),
                (.064,rad,depth,-.087,0)]+top,col,slant)
        hat(trim if k in (5,9) else wool,[(.023,rad-.01,depth-.01,-.087,0),(.026,rad+.004,depth+.005,-.087,0),
                      (.057,rad+.005,depth+.005,-.087,0),(.063,rad-.001,depth-.002,-.087,0)],brim,slant)
        for h in (.029,.054):circlet(h,rad+.005,depth+.006,-.087,.0027,thread if k!=7 else main,-.009 if k in (5,10) else 0)
        if k==9:
            hat(trim,[(.023,.155,.184,-.086,0),(.030,.158,.185,-.086,0),(.058,.122,.15,-.086,0)],gold)
            circlet(.028,.158,.185,-.086,.004,hide)
            hat(trim,[(.045,.123,.151,-.087,0),(.049,.124,.152,-.087,0),(.069,.123,.15,-.087,0),(.071,.117,.145,-.087,0)],hide)
            for a in np.linspace(-pi,pi,18,endpoint=False):
                stone(.124*sin(a),.059,-.087+.152*cos(a),.004,thread)
            cord([[0,.067,.062],[0,.109,.046],[0,.139,.004],[0,.16,-.05],[0,.176,-.087]],.005,thread)
        if k in (5,10):
            plume(-.108,.059,.006,-1,shirt if k==5 else accent)
            if k==10:plume(-.116,.065,-.028,-1,shirt)
            stone(-.102,.058,.009,[.018,.021,.018],gold)
            stone(-.111,.059,.018,[.012,.013,.012],accent)
        ey-=shift
    if k in (1,3,6,8,10):
        for side in (-1,1):
            x=.084*side
            stone(x,-.041,-.052,.0052,gold)
            cord([[x+.012*sin(t),-.054+.014*cos(t),-.050] for t in np.linspace(0,2*pi,16)],.0019,gold)
            if k in (6,10):stone(x,-.074,-.05,[.0065,.012,.0065],accent if k==10 else gold)
    if k==4:
        # Small bronze spectacles.
        for side in (-1,1):
            x=.035*side
            cord([[x+.024*cos(t),-.008+.022*sin(t),.037-.004*cos(t)*side] for t in np.linspace(0,2*pi,28)],.00165,gold)
            cord([[.058*side,-.006,.033],[.075*side,-.001,.025],[.09*side,.003,-.055]],.0015,hide)
        cord([[-.011,-.008,.04],[0,0,.041],[.011,-.008,.04]],.0017,gold)

    if k in (2,4,7,9):
        hair=p['hair'];light={2:'634432',4:'d7d2c2',7:'8e7155',9:'664a30'}[k]
        # Sculpted beard follows the lateral jaw. Avoid covering the open mouth.
        if k!=9:
            a=np.linspace(-pi/2,pi/2,39)[None,:]
            t=np.linspace(0,1,13)[:,None]
            lift=(1.-cos(a))
            tip={2:.173,4:.179,7:.137}[k]
            width={2:.051,4:.014,7:.036}[k]
            top=-.079+.074*lift**.61
            base=-tip+(tip-.046)*lift**(.57 if k==4 else .94)+.004*sin(9*a)
            x=(mix(width,.069,t**.76)+.009*sin(t*pi))*sin(a)
            y=mix(base,top,t)
            z=mix(.022,.036,t)-(.065+.016*t)*lift+.015*sin(pi*t)
            z+=.0022*sin(a*29+2*t)+.0023*cos(a*14+t)
            q=eye+np.stack([x,y,z],2)*hs
            col=mix(rgb(hair),rgb(light),(.22+.12*cos(25*a+2*t)+.09*cos(7*a))[:,:,None])
            wool.patch(q,col,5,False)
            back=q.copy()
            back[:,:,2]-=hs*(.035-.014*lift)
            back[:,:,0]*=.69
            back[:,:,1]+=.008*hs
            wool.patch(back,hair,5,False,flip=True)
            for a0,b0 in [(q[0],back[0]),(q[-1],back[-1]),(q[:,0],back[:,0]),(q[:,-1],back[:,-1])]:
                wool.patch(np.stack([a0,b0]),hair,5,False)
            for j in range(2,38,3):
                pts=q[:9,j].copy()
                pts[:,2]+=.0007
                pts[0,1]-=.005+.005*cos(j*22)
                pipe(trim,pts,[.0007,.003,.004,.004,.003,.002,.0016,.001,.0005],hair,5,5)
        for side in (-1,1):
            t=np.linspace(0,1,11)
            y=-.058-(.015 if k in (4,9) else .024)*t**1.25
            if k in (4,9):y+=.021*t**6
            z=.034-.027*t**2+.005*t
            x=side*(.002+(.058 if k in (4,9) else .043)*t)
            q=eye+np.stack([x,y,z],axis=1)*hs
            rad=hs*(.003+.007*sin(pi*(t+.14)/1.2)**.8)
            rad[-1]=.0009
            loft(wool,q,rad,rad*.81,hair,5,10,axis=None)
            pipe(trim,q+np.array([0,.002,.006]),rad*.16,light,5,5)
    with (folder/(ident+'.town')).open('xb') as f:
        parts=[wool.dump(f,'Wool'),trim.dump(f,'Trim')]
    report=dict(id=ident,eye=eye.tolist(),height=height,parts=parts)
    (folder/(ident+'.json')).write_text(json.dumps(report,indent=2),encoding='utf8')
    print(ident,round(height*100,1),sum(q['triangles'] for q in parts),flush=True)

if __name__=='__main__':
    root=Path(sys.argv[1]);folder=root/sys.argv[2];folder.mkdir(exist_ok=True)
    for p in json.loads(Path(__file__).with_name('residents.json').read_text(encoding='utf8')):
        if not sys.argv[3:] or p['id'] in sys.argv[3:]:
            build(root,p,folder)

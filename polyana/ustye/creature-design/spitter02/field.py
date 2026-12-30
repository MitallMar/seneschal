"""One continuous hide. Locate zero crossings in a radial chart, not in a voxel remesh."""
import sys
from pathlib import Path
import numpy as np
from functools import lru_cache
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'spitter01'
sys.path.insert(0,str(OLD))
import shape as old
import ornament
from shape import X,Y,Z,TIP,bones,Part
T=np.pi*2
S=T/5
weathered=False
# Individual proportions, root angles, curvature and allometric fall-off.
LENGTHS=(.554,.524,.574,.53,.58)
AXES=np.radians([-11.,57.,132.,203.,276.])
CURVE=np.array([.042,-.067,.035,-.028,.051])
# Chart. The skin wraps one time. Nose points towards -Y.
V0=.075
V1=.35
V2=.984
def sat(x):return np.clip(x,0.,1.)
def sm(x):
    t=sat(x);return t*t*(3.-2.*t)
def union(a,b,k):
    return np.minimum(a,b)-(.25/k)*np.maximum(0.,k-np.abs(a-b))**2
def signed(x,y,z):
    # Disc and five tapering curved lobes. This is a sign field, not a metric SDF.
    d=np.sqrt(x*x+y*y+((z-.065)/.54)**2)-.246
    for j,(a,L) in enumerate(zip(AXES,LENGTHS)):
        u=x*np.cos(a)+y*np.sin(a)
        v=-x*np.sin(a)+y*np.cos(a)
        t=sat((u-.114)/(L-.114))
        c=.065
        v-=CURVE[j]*t*t+.012*np.sin(4.5*t+.8*j)*t
        r=.131-.079*t**1.45+.006*np.sin(3*t+j*.87)
        end=np.maximum(0.,u-L+.051)
        end+=np.minimum(0.,u-.087)
        scale=(1.03-.25*t) if weathered else (.80-.18*t)
        q=np.sqrt(v*v+end*end+((z-c)/scale)**2)-r
        d=union(d,q,.058)
    return d
def angle_grid(u):
    i=np.floor(u*5).astype('i')
    f=u*5-i
    t=f-.114*np.sin(T*f)
    a=np.take(AXES,i%5)
    b=np.take(AXES,(i+1)%5)
    return a+np.remainder(b-a,T)*t+T*np.floor(i/5)
def edge(a):
    x,y=np.cos(a),np.sin(a)
    low=np.full_like(x,.2);high=np.full_like(x,.72)
    for _ in range(23):
        mid=(low+high)*.5
        inside=signed(x*mid,y*mid,.065)<=0
        low=np.where(inside,mid,low);high=np.where(inside,high,mid)
    return .5*(low+high)
def armcoords(a,r):
    x=r*np.cos(a);y=r*np.sin(a)
    best=np.full_like(x,1e3)
    v_best,u_best=x*0,x*0
    for j,(theta,L) in enumerate(zip(AXES,LENGTHS)):
        u=x*np.cos(theta)+y*np.sin(theta)
        v=-x*np.sin(theta)+y*np.cos(theta)
        t=sat((u-.114)/(L-.114))
        v-=CURVE[j]*t*t+.012*np.sin(4.5*t+.8*j)*t
        radius=.131-.079*t**1.45+.006*np.sin(3*t+j*.87)
        dist=np.abs(v)/radius+np.maximum(0,-u)*30
        v_best=np.where(dist<best,v/radius,v_best)
        u_best=np.where(dist<best,t,u_best)
        best=np.minimum(best,dist)
    return u_best,v_best
def crown(a,r):
    x,y=np.cos(a)*r,np.sin(a)*r
    lo=np.full_like(x,.065);hi=np.full_like(x,.32)
    for _ in range(19):
        middle=(lo+hi)*.5
        inside=signed(x,y,middle)<=0
        lo=np.where(inside,middle,lo);hi=np.where(inside,hi,middle)
    return (lo+hi)*.5
def base_grid(n):
    u=np.arange(n)/n
    a=angle_grid(u)
    e=edge(a)
    rows=[]
    for r,z,v in [(e*.38,.000,0.009),(e*.71,.000,.025),(e*.87,.001,.038),(e*.956,.018,.052),(e*.989,.038,.064)]:
        rows.append((np.column_stack([r*np.cos(a),r*np.sin(a),np.full(n,z)]),v))
    # Sample the upper half with more rows around its tangent at the edge.
    for t in (0.,.062,.127,.20,.28,.36,.44,.52,.60,.68,.76,.84,.91,.96,1.):
        q=sm(t)
        r=e-(e-.184)*q
        x,y=np.cos(a)*r,np.sin(a)*r
        height=crown(a,r)
        v=V0+t*(V1-V0)
        along,across=armcoords(a,r)
        ridge=.014*np.exp(-(across/.30)**2)+.010*np.exp(-((abs(across)-.67)/.17)**2)
        ridge*=sm((r-.212)/.108)*sm((e-r)/.044)
        if weathered:
            seam=np.exp(-((abs(across)-.63)/.18)**2)
            tile=.5+.5*np.cos(r*153+np.sin(15*a)+.34*np.cos(18*a+64*t))
            ridge+=.018*seam*sm((r-.218)/.085)*sm((e-r)/.042)*tile
            ridge+=.006*np.sin(8*a+3*r)*sm((r-.24)/.11)*sm(t/.1)
        height+=ridge+.0025*np.sin(a*21+r*40)*sm(t/.18)
        # Thin rounded toe tips and a substantial shoulder rising into the body.
        collar=sm((t-.53)/.47)
        target=np.array([old.hide(.333,i) for i in u*T])
        weight=sm((t-.71)/.29)
        position=np.column_stack([x,y,height])
        position[:,2]=height*(1-collar)+(.333-(.47 if weathered else .55)*(1.-t))*collar
        position[:,:2]+=weight*(target[:,:2]-np.column_stack((.184*np.cos(a),.184*np.sin(a))))
        rows.append((position,v))
    return rows
def ridge_wave(theta,s):
    t=(s-.333)/(TIP-.333)
    mid=theta+.222-.50*np.sin(1.40*np.pi*t)-.22*t
    return 5*mid+.32*np.sin(3*theta+3*t)+.18*np.cos(8*theta-4*t)
def dorsal(s,a):
    cen,q,t=old.tube(s)
    r=old.hide(s,a)
    along=old.smooth((s-.333)/.12)*old.smooth((TIP-s)/.105)
    clearance=1.-.94*old.smooth((s-.45)/.15)*old.smooth((1.17-s)/.22)
    glint=1.-.90*old.smooth((-np.sin(a)-.12)/.74)*old.smooth((s-.74)/.23)
    k=ridge_wave(a,s)
    height=(.014*(.5+.5*np.cos(k))**1.9-.0043+.004*np.cos(2*k+.4)+.003*np.cos(11*a-4*s))
    if s>1.14:height+=.006*np.sin((s-1.10)*29+2*a)*np.cos(k)*.5
    if weathered:
        # Worn ridges on the same quilt. Local emergence, no detached cones.
        joint=1.-old.smooth((1.32-s)/.21)
        side=np.arccos(np.cos(k))
        lanes=np.exp(-((side-1.14)/.46)**2)
        ripple=.5+.5*np.cos(106*s+2.6*np.sin(a*6+s*7)+.63*np.cos(s*41))
        exposed=.69+.31*np.sin(19*s-5*a+.6*np.cos(4*a))
        height+=.020*lanes*ripple*exposed+.003*np.cos(21*a+29*s)
        height+=.004*np.cos(4*a+11*s)*np.cos(8*a-s)
        height+=.009*joint*np.exp(-((side-.48)/.7)**2)*exposed
        height-=.004*joint
    return r+height*along*clearance*glint*(np.cos(a)*X+np.sin(a)*q)
def body(n,levels):
    h=Part('Body')
    pole=h.point([0.,0.,.002],bones(0),.35)
    rows=[]
    for xyz,v in base_grid(n):
        row=[h.point(pt,bones(pt[2]),.72+.27*old.smooth(v/.17)) for pt in xyz]
        if not rows:h.end(row,pole,'body',v,.002,True)
        rows.append((row,v))
    angles=np.arange(n)*T/n
    for s in np.linspace(.333,TIP,levels+1)[1:]:
        row=[h.point(dorsal(s,a),bones(s),1.)for a in angles]
        rows.append((row,V1+(s-.333)/(TIP-.333)*(V2-V1)))
    for (row,v0),(tail,v1) in zip(rows,rows[1:]):h.bridge(row,tail,'body',v0,v1)
    prev=rows[-1][0]
    for k,(depth,r,z) in enumerate([(-.014,.171,0),(-.027,.163,.12),(-.029,.151,.19),(-.012,.137,.26),
            (.019,.133,.35),(.051,.124,.47),(.091,.111,.61),(.130,.098,.75),(.16,.078,.83),
            (.183,.053,.90),(.201,.022,.96)]):
        ring=[h.point(old.mouth(depth,r,a),{'Valve':1},1.-.86*old.smooth((z-.32)/.61))for a in angles]
        h.bridge(prev,ring,'throat',.005 if k==0 else zv,.04+.955*z)
        prev=ring;zv=.04+.955*z
    p=h.point(old.tube(TIP-.21)[0],{'Valve':1},.02)
    h.end(prev,p,'throat',zv,1.)
    return h.arrays()
def anatomy(path,draft=False,lite=False):
    data=old.load_data(path)
    skin=body(85 if lite else 120,69 if lite else 101) if weathered else body(80 if lite else 120,59 if lite else 93)
    parts=[skin]
    for side in (-1,1):
        parts.extend([old.hood(side,32 if lite else 56),old.pocket(side,data)])
    parts.extend(ornament.combs(lite))
    return parts

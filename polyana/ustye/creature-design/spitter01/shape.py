"""Anatomy in metres. +Z up, -Y towards the intruder. No Blender dependency."""
import math,sys,hashlib
import numpy as np
from pathlib import Path
from math import sin,cos,pi,radians,sqrt
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'bellows01'))
import sac
X=np.array([1.,0.,0.])
Y=np.array([0.,1.,0.])
Z=np.array([0.,0.,1.])
R=.325
ARC_Z=.88826
END_ANGLE=radians(109.)
END_ARC=ARC_Z+R*END_ANGLE
TIP=END_ARC+.259
P17=(0,145,161,174,213)
MORPHS=('Inflate','Gather','Empty','Unfold')
# Atlas rectangles in pixels in the final 2048-square image, v increasing from bottom.
ATLAS={'body':(0,0,1032,2048),'sac':(1032,0,2048,740),'sheath':(1032,740,2048,1040),
       'throat':(1032,1040,2048,1408),'armor':(1032,1408,1780,2048),
       'tooth':(1780,1408,2048,1728),'edge':(1780,1728,2048,2048)}
def unit(a):return a/np.linalg.norm(a)
def smooth(t):
    x=min(1.,max(0.,t))
    return (3-2*x)*x*x
def interp(a,b,t):return a+(b-a)*t
def tube(s):
    if s<ARC_Z:
        f=1.5*pi*min(1,s/ARC_Z)
        y=.050*smooth((s-.12)/.77)+.013*sin(f)*sin(f/1.5)**2
        return np.array([0,y,s]),Y,Z
    angle=min(END_ANGLE,(s-ARC_Z)/R)
    t=np.array([0.,-sin(angle),cos(angle)])
    q=np.array([0.,cos(angle),sin(angle)])
    p=np.array([0.,.050+R*(cos(angle)-1),ARC_Z+R*sin(angle)])
    return p+max(0.,s-END_ARC)*t,q,t
def root(a):
    angle=a+.018+.031*sin(3*a)+.048*sin(2*a)
    lobe=(.5+.5*cos(angle*5+1.24))**.68
    return lobe*(1+.063*sin(a*2-.5)+.038*sin(a*4+.4))
def hide(s,a):
    # The upper and lower surfaces form a single annulus from sole to throat.
    p,q,t=tube(s)
    r=np.interp(s,[.16,.22,.33,.48,.62,.75,.91,1.14,1.3,1.53,TIP],
                   [.255,.226,.194,.176,.146,.145,.164,.18,.185,.178,.166])
    u=s/1.75
    phi=a-1.42*sin((u-.04)*3.2)-1.12*u
    fold=.016*sin(5*phi+.38*cos(3*a-.7*s))+.007*sin(10*phi+1.4)+.004*cos(15*phi)
    fold+=.004*sin(7*a-4.8*s)+.002*cos(3*a+9*s)
    # A sweeping series of gathered transverse wrinkles on the inside of the bend.
    throat=smooth((s-.76)/.19)*smooth((TIP-s)/.27)
    crease=smooth((-sin(a)+.21)/.91)*throat
    waves=s*50+sin(2*a+4*s)+.6*sin(a*5)
    r+=fold*(1-.44*throat)*(1.-.6*smooth((s-TIP+.18)/.18))+crease*(.012*sin(waves)-.003*sin(2*waves+1.2))
    r+=smooth((s-1.6)/.15)*(.0055*cos(6*a-2*s)+.0035*sin(11*a+.5))
    if s<.32:r+=.056*root(a)*smooth((.32-s)/.16)
    return p+r*(X*cos(a)+q*sin(a))
def profile(s,a,add):
    p,q,t=tube(s)
    return hide(s,a)+add*(X*cos(a)+q*sin(a))
def blend(a,b,t):
    t=smooth(t)
    return {a:1.-t,b:t}
def bones(s):
    for pivot,w,left,right in [
        (.29,.15,'Root','Mantle'),(.90,.073,'Mantle','Flex'),
        (1.035,.10,'Flex','Bend'),(1.23,.11,'Bend','Arch'),
        (1.440,.10,'Arch','Crown')]:
        if s<pivot-w:return {left:1.}
        if s<=pivot+w:return blend(left,right,(s-pivot+w)/(2*w))
    return blend('Crown','Valve',(s-(TIP-.30))/.17)
def uv(area,u,v):
    x,y,a,b=ATLAS[area]
    return ((x+9+u*(a-x-18))/2048,(y+9+v*(b-y-18))/2048)
class Part:
    def __init__(self,name):
        self.name=name;self.v=[];self.w=[];self.f=[];self.uvs=[];self.hues=[];self.shapes={}
    def point(self,p,w,hue=1.):
        self.v.append(p);self.w.append({k:float(v) for k,v in w.items() if v>1.e-7})
        self.hues.append(hue)
        return len(self.v)-1
    def face(self,ids,area,coords,reverse=False):
        self.f.append(tuple(reversed(ids)) if reverse else tuple(ids))
        self.uvs.extend([uv(area,*q)for q in (reversed(coords) if reverse else coords)])
    def bridge(self,row,top,area,v0,v1,rev=False,circular=True):
        n=len(row) if circular else len(row)-1
        for j in range(n):
            l=(j+1)%len(row)
            self.face([row[j],row[l],top[l],top[j]],area,
                [(j/n,v0),((j+1)/n,v0),((j+1)/n,v1),(j/n,v1)],rev)
    def end(self,row,pole,area,v0,v1,rev=False):
        n=len(row)
        for j in range(n):
            self.face([row[j],row[(j+1)%n],pole],area,[(j/n,v0),((j+1)/n,v0),((j+.5)/n,v1)],rev)
    def arrays(self):
        self.v=np.array(self.v)
        return self

def make_body(n,draft,lite=False):
    h=Part('Body')
    pole=h.point([0,0,.002],bones(0),.38)
    angles=np.arange(n)*2*pi/n
    rows=[]
    # centre, valleys, rounded contact pads and taper back to the shaft
    for i,(r,l,z,cz) in enumerate([(.130,.065,.001,0),(.20,.183,.000,0),(.222,.234,.004,0),
                     (.244,.249,.033,.005),(.250,.254,.066,.013),(.246,.232,.098,.021),
                     (.240,.187,.134,.016),(.241,.111,.156,.014)]):
        row=[]
        for a in angles:
            w=root(a);rr=r+l*w
            pt=np.array([rr*cos(a),rr*sin(a),z+cz*cos(a*5+1.24)])
            row.append(h.point(pt,bones(z),.51+.45*smooth(i/5)+.05*w))
        if not rows:h.end(row,pole,'body',.025,.002,True)
        rows.append((row,.025+.018*i))
    for s in np.linspace(.175,TIP,40 if draft else (55 if lite else 89)):
        row=[h.point(hide(s,a),bones(s),.945+.055*cos(5*a-3*s)) for a in angles]
        rows.append((row,.167+.817*(s-.175)/(TIP-.175)))
    for (row,v0),(top,v1) in zip(rows,rows[1:]):h.bridge(row,top,'body',v0,v1)
    # The lip turns back into a deep taper. Keep the last strip rigid with the combs.
    prev=rows[-1][0]
    for k,(depth,r,z) in enumerate([(-.014,.171,0),(-.027,.163,.12),(-.029,.151,.19),(-.012,.137,.26),
            (.019,.133,.35),(.051,.124,.47),(.091,.111,.61),(.130,.098,.75),(.16,.078,.83),
            (.183,.053,.90),(.201,.022,.96)]):
        ring=[h.point(mouth(depth,r,a),{'Valve':1},1.-.86*smooth((z-.32)/.61))for a in angles]
        h.bridge(prev,ring,'throat',.005 if k==0 else zv,.04+.955*z)
        prev=ring;zv=.04+.955*z
    p=h.point(tube(TIP-.21)[0],{'Valve':1},.02)
    h.end(prev,p,'throat',zv,1.)
    return h.arrays()
def mouth(depth,r,a):
    p,q,t=tube(TIP-depth)
    factor=1.+.037*cos(5*a+.24)+.013*sin(9*a)+.023*cos(12*a-.72+depth*2)
    return p+r*factor*(X*cos(a)+q*sin(a))+t*(.006*cos(5*a+.2)+.003*sin(9*a+.6)+.0018*sin(24*a+2))*smooth((.12-depth)/.105)
def sac_frame(sign):
    side=unit(np.array([sign,.064,0.]))
    d=unit(.738*side-.675*Z)
    u=unit(.675*side+.738*Z)
    v=unit(np.cross(d,u))*sign
    return np.array([sign*.235,.034,.80]),d,u,v
def paired(sign):
    return 'L' if sign==1 else 'R'
def convert(sign,x):
    p,d,u,v=sac_frame(sign)
    return p+.895*((x@sac.D)[:,None]*d+(x@sac.U)[:,None]*u+(x@sac.V)[:,None]*v)
def pocket(sign,data):
    name=paired(sign)
    ob=Part('Bellows.'+name)
    states=[convert(sign,data[i]) for i in P17]
    ob.shapes=dict(zip(MORPHS,states[1:]))
    for pt in states[0]:ob.point(pt,{'Socket.'+name:1})
    n=56;m=23
    for i in range(m-1):
        a,b=i*n,(i+1)*n
        ob.bridge(list(range(a,a+n)),list(range(b,b+n)),'sac',.018+.95*i/m,.018+.95*(i+1)/m,sign<0)
    ob.end(list(range(n)),n*m+1,'sac',.018,0,sign>0)
    ob.end(list(range((m-1)*n,m*n)),m*n,'sac',.018+.95*(m-1)/m,1,sign<0)
    return ob.arrays()
def hood(sign,n):
    part=Part('Hood.'+paired(sign))
    r0,d,u,v=sac_frame(sign)
    rows=[]
    # Short rounded sleeve. Last ring turns back under the rim.
    control=[(-.25,.100),(-.205,.139),(-.146,.167),(-.095,.182),(-.042,.195),(-.004,.212),
             (.020,.220),(.027,.222),(.033,.219),(.037,.213),(.039,.204),(.034,.199),
             (.025,.196),(.009,.186),(-.004,.177),(-.016,.156),(-.026,.127),(-.060,.127),(-.144,.112)]
    for j,(s,r) in enumerate(control):
        ring=[]
        for i in range(n):
            a=2*pi*i/n
            k=smooth(min(j/7,(len(control)-1-j)/6))
            lip=.009*cos(4*a+.56)+.008*sin(6*a-1.6)+.003*cos(9*a+.7)+.0023*sin(16*a)
            scallop=.005*cos(5*a+.6)+.003*sin(8*a)+.0015*sin(18*a+1.6)+.001*sin(35*a)
            r1=r+.005*cos(6*a-7*s)+.0024*sin(13*a-6*s)+.003*cos(4*a-4*s)+k*scallop
            up=max(0.,cos(a))
            # The side at the trunk stays tucked under the carapace.
            z=s+k*lip*1.52-.061*k*max(0.,-cos(a))
            pt=r0+.895*(d*z+r1*(u*cos(a)+v*sin(a)))+.017*up*k*Z
            ring.append(part.point(pt,{'Socket.'+paired(sign):1},1.-.46*smooth((j-10)/6)))
        rows.append(ring)
    for i in range(len(rows)):part.bridge(rows[i],rows[(i+1)%len(rows)],'sheath',i/len(rows),(i+1)/len(rows),sign<0)
    return part.arrays()
def load_data(path):
    assert hashlib.sha256(path.read_bytes()).hexdigest().startswith('322dd9c8360a07fe')
    ar=np.load(path)
    assert (ar['n'],ar['m'])==(56,23)
    return ar['xyz']
def anatomy(path,draft=False,lite=False):
    data=load_data(path)
    base_n=40 if draft else 48 if lite else 72
    parts=[make_body(base_n,draft,lite)]
    for s in [-1,1]:
        parts.extend([hood(s,32 if draft or lite else 56),pocket(s,data)])
    if not draft:
        import ornament
        parts.extend([ornament.scutes(lite),ornament.foot_armor(parts[0],base_n,lite),*ornament.combs(lite)])
    return parts

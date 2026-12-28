"""Dry-laid masonry is broken AFTER strict Sculta validation.
Cuts use the convex envelope only for isolated dressing stones, never openings."""
from earth import *
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
class Cast:
    def __init__(self,layers=None,exclude=()):
        p=[];f=[];offset=0
        for (g,k),items in site.by.items():
            if (layers and g[:2] not in layers) or k in exclude:continue
            for v,tri,_ in items:
                p.append(v);f.append(tri+offset);offset+=len(v)
        self.v=np.concatenate(p);self.f=np.concatenate(f)
        self.scene=EmbreeScene()
        self.mesh=TriangleMesh(self.scene,self.v,self.f)
    def height(self,xy,z=34):
        a=np.zeros((len(xy),3),dtype='f')
        a[:,:2]=xy;a[:,2]=z
        d=np.zeros_like(a);d[:,2]=-1
        return a[:,2]-self.scene.run(a,d,query='DISTANCE')
def hull(p):
    p=np.unique(np.round(p,6),axis=0)
    h=ConvexHull(p)
    f=h.simplices.copy()
    d=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]])
    flip=np.sum(d*h.equations[:,:3],axis=1)<0
    f[flip]=f[flip,::-1]
    sel,inv=np.unique(f.ravel(),return_inverse=True)
    return p[sel],inv.reshape(-1,3)
def half(a,f,n,limit):
    dot=a@n-limit
    keep=dot<0
    edges=np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]])
    i,j=edges.T
    z=keep[i]!=keep[j]
    if not z.any():return a,f
    i,j=i[z],j[z]
    cut=a[i]+(a[j]-a[i])*(dot[i]/(dot[i]-dot[j]))[:,None]
    return hull(np.concatenate([a[keep],cut]))
def split(a,f,s,depth=1):
    for l in range(s):
        n=np.array([u(.43,1.31)*pick([1,-1]),u(.43,1.31)*pick([1,-1]),u(.47,1.31)*pick([1,-1])])
        n/=np.linalg.norm(n)
        d=a@n
        a,f=half(a,f,n,d.max()-min(u(.043,.165)*depth,(d.max()-d.min())*.23))
    return a,f
def age():
    rand.seed(25663)
    count=0;cracks=0;exposed=0
    scene=Cast(exclude=('water',))
    targets=[]
    for (g,k),items in list(site.by.items()):
        if k not in ('ash','band','pave','step','voussoir','trim') or g[:2]=='19' or g.endswith('/ Kit'):continue
        for i,(p,f,t) in enumerate(items):
            if k=='voussoir' and g.startswith('01'):continue
            if len(p)<8:continue
            targets.append((g,k,i,p.astype('d'),f,t))
    C=np.stack([(a.max(0)+a.min(0))/2 for g,k,i,a,f,t in targets])
    origins=C.copy().astype('f')
    origins[:,2]=[p[:,2].max()+.028 for g,k,i,p,f,t in targets]
    up=np.zeros_like(origins);up[:,2]=1
    D=scene.scene.run(origins,up,query='DISTANCE')
    for idx,(g,k,i,a,f,t) in enumerate(targets):
        c=C[idx]
        if g.startswith('07') and c[0]>4.61 and c[2]>5.06:continue
        rand.seed(f'{g}.{k}.{i}.855')
        extent=np.ptp(a,axis=0)
        if extent.min()<.101 or extent.max()>2.28:continue
        if k=='pave' and c[2]<0 and c[1]>15:continue
        if g.startswith('08') and c[2]<1.1 and k!='ash':continue
        if g.startswith('01') and k!='pave':continue
        if k in ['step','pave']:fac=.61
        elif k in ['trim','voussoir']:fac=.85
        else:fac=1.
        top=D[idx]>.95 and k in ('ash','band','trim') and not g.startswith(('01','08')) and c[2]>.5
        if top:
            a=(a-c)@rot(u(-5,5),u(-6,6),u(-4,4)).T+c+[u(-.044,.044),u(-.039,.039),-.018]
            t*=u(.84,1.13)
            exposed+=1
        elif rand.random()>.73*fac:continue
        f0=f;a0=a
        try:
            a,f=split(a,f,rand.randint(2,5) if top else rand.randint(1,3),fac*(1.71 if top else 1.))
            if len(f)!=len(simple(a,f)):a,f=a0,f0
            if rand.random()<( .21 if top else .049) and extent.min()>.175:
                # The joint opens a few millimetres. Keep both halves.
                n=np.array([u(-1,1),u(-1,1),u(-.42,.42)])
                n/=np.linalg.norm(n)
                pos=n@c+u(-.11,.12)
                if (a@n).min()+.095<pos<(a@n).max()-.095:
                    a1,f1=half(a,f,n,pos-.006)
                    a2,f2=half(a,f,-n,-pos-.006)
                    if len(simple(a1,f1))==len(f1) and len(simple(a2,f2))==len(f2):
                        a,f=a1,f1;site.add(k,a2,f2,t*u(.84,1.09),g);cracks+=1
            site.by[g,k][i]=(np.asarray(a,'f'),np.asarray(f,'i'),t)
            count+=1
        except ValueError:continue
    print('Worn',count,'split',cracks,'copings',exposed)
def clast(i):
    g=random.Random(74321+i*301)
    points=[]
    for iz in [-1,1]:
        for iy in [-1,1]:
            for ix in [-1,1]:
                points.append([ix*g.uniform(.22,.62),iy*g.uniform(.21,.57),iz*g.uniform(.20,.58)])
    for j in range(i%6):
        points.append([g.uniform(-.45,.45),g.uniform(-.53,.53),g.uniform(-.62,.62)])
    return hull(np.array(points))
pool=[clast(i) for i in range(63)]
def shard(k,x,y,z,w,d,h,turn,roll,pitch,t=None):
    a,f=pick(pool)
    add(k,(a*[w,d,h])@rot(roll,pitch,degrees(turn)).T+[x,y,z],f,t or u(.68,1.13))
def fall():
    """Large displaced units originate at known edges of the break."""
    rand.seed(4897)
    layer('13 Spalled masonry')
    bases=Cast(layers=['09'],exclude=['water'])
    coords=[]
    for x,y,n,dx,dy in [(-8.6,17.6,17,2,1.17),(-10,22,10,1.5,1.33),
    (-7,12.41,12,2.1,1.54),(7.81,10.53,14,2.3,1.35),(8,17.23,12,1.33,2.24),
    (-6.71,7.36,9,1.88,1.34),(6.13,7.21,12,2.34,1.27),
    (-4.2,4.27,8,2.04,1.44),(6.42,3.54,10,2.34,1.12),
    (-4.1,32,12,2.46,1.19),(5.14,31.12,12,1.32,1.76),
    (2,33.85,21,2.03,1.66),(-9.65,28,21,2.13,2.4),(9.08,23.16,9,1.91,1.36),(-2.01,15.46,9,2.11,1.06)]:
        for i in range(n):
            X=x+rand.gauss(0,dx*.81);Y=y+rand.gauss(0,dy*.79)
            if abs(X)>13.54 or (Y<15.71 and abs(X-centre(Y))<2.1) or (Y>15 and 2.98<X<5.74 and Y<25.5):continue
            if -7.94<X<-5.94 and 16<Y<25:continue
            if 9.16<X<11.36 and 18.39<Y<26:continue
            coords.append((X,Y))
    for (x,y),z in zip(coords,bases.height(coords)):
        if -6.17<x<-4.12 and 13.7<y<24:continue
        if abs(abs(x)-2.64)<1.07 and abs(y-8.35)<1.2:continue
        if not -2.95<z<8.66:continue
        w=u(.38,1.47);d=u(.46,.93);h=u(.24,.57)
        a=u(-2,2);tilt=(u(-27,27),u(-26,26))
        z+=u(-.24,.19)*h
        if rand.random()<.54:
            brick(pick(['ash','ash','band','voussoir','step']),x,y,z,w,d,h,a,u(1.63,3.56),lean=tilt)
        else:shard('grit',x,y,z,w,d,h,a,*tilt)
    # Large, shattered flags of the roadway turn into the lip of the collapse.
    for j in range(3):
        for i in range(10):
            x=-5.87+1.14*i+u(-.17,.17)
            if 2.95<x<5.58:continue
            y=13.69+j*.69+u(-.21,.17)
            brick('pave',x,y,1.43+u(-.13,.14)-.12*max(0,j-1),u(.73,1.34),.75,.39,u(-.31,.33),2.6,lean=(u(-7,12)-j*6,u(-9,9)))
    # Offset flagstones on the back of the court break the straight spring line.
    for j in range(6):
        for i in range(14):
            x=-5.84+i*.844+u(-.115,.115);y=25.52+.71*j+u(-.08,.08)
            if x>2.21 and y<26.54:continue
            if rand.random()<.29:continue
            z=1.69+.38*clamp((y-27)/2.43)
            brick('pave',x,y,z+u(-.11,.066),u(.75,.99),u(.64,.8),.304,u(-.105,.109),1.73,lean=(u(-3.2,5.22),u(-6.48,4.36)))
    for i in range(12):
        x=u(-4.97,1.54);y=u(21.86,22.72)
        brick('pave',x,y,u(1.22,1.54),u(.56,1.46),u(1.02,1.45),u(.21,.43),u(-.18,.36),2.22,lean=(u(2,29),u(-13,15)))
    # Ends of two collapsed arch rings lodged near the threshold.
    for x,y,a,z in [(4.61,4.1,.71,-.25),(-3.8,9.81,-.96,.79)]:
        for j in range(5):
            phi=.38*j+a
            shard('voussoir',x+1.08*cos(phi),y+1.08*sin(phi),z+.12,.73,.45,.44,phi,7,-13)
def grit():
    rand.seed(4434)
    layer('14 Debris')
    screen=Cast(exclude=['water'])
    points=[]
    # Populate along contours and around breaks in place of a uniform scatter.
    for u0 in range(255):
        z=pick([0,1,1,2,2,3,4])
        if z==0:x=u(-13,13);y=8.14+u(-1.6,2.6)
        if z==1:x=pick([-1,1])*u(4,14);y=u(9.51,30.23)
        if z==2:x=pick([-1,1])*u(2.41,15.41);y=u(-1,14.18)
        if z==3:x=u(-12,12);y=u(28,37)
        if z==4:x=u(-7.3,6.41);y=u(14.55,27.2)
        d=u(.27,.96)
        for k in range(rand.randint(9,43)):
            a=rand.gauss(x,d);b=rand.gauss(y,d*.83)
            points.append((a,b,d))
    for i in range(2140):points.append((u(-14,14),u(-.43,35.6),.21))
    for i in range(660):
        x=u(-5.84,5.83);y=u(18.9,27.24)
        points.append((x,y,.61))
    xy=[p[:2] for p in points]
    lim=[1.11 if i>=len(points)-660 else 26 for i in range(len(points))]
    heights=screen.height(xy,lim)
    for (x,y,d),z in zip(points,heights):
        if not -3.1<z<7.8:continue
        if abs(abs(x)-2.64)<.85 and abs(y-8.35)<.82:continue
        if -13.6<x<-10.73 and 14.92<y<22.79:continue
        if z>4.5 and rand.random()<.78:continue
        if y<14.5 and abs(x-centre(y))<1.32 and rand.random()<.84:continue
        w=.031+min(.33,d*.55)*rand.random()**3
        if 3.18<x<5.56 and 14<y<27:w*=.41
        if abs(x-centre(y))<1.58 and y<14:w*=.55
        if y>18 and x>9 and x<11.36:w*=.56
        if w<.072:layer('15 Fine chips')
        else:layer('14 Debris')
        h=w*u(.33,.86)
        k=pick(['stone','ash','grit','grit','grit','trim'])
        shard(k,x,y,z+.13*h,w,w*u(.51,1.34),h,u(0,tau),u(-24,22),u(-24,26),u(.45,1.29))


def dislocate(rack):
    """The exposed outer stones of a ruined course have moved more than the ones beneath."""
    reader=Cast(exclude=('water',))
    placement=rack.items
    xy=np.array([r['xyz'] for r in placement])
    origin=xy.astype('f')
    origin[:,2]+=.284
    up=np.zeros_like(origin);up[:,2]=1
    dist=reader.scene.run(origin,up,query='DISTANCE')
    rows={};rng=random.Random(486138)
    for i,rec in enumerate(placement):
        key=(rec['group']+' / Kit',rec['stone'])
        j=rows.get(key,0);rows[key]=j+1
        q,f,t=site.by[key][j]
        assert np.max(np.abs((q.min(0)+q.max(0))/2-xy[i]))<.025
        if key[0][:2]=='08':continue
        if dist[i]<.71 or xy[i,2]<.58:continue
        m=2.8 if key[0][:2] in ('02','03') else 1.73
        if xy[i,2]>6.8 and rng.random()<.58:m=4.47
        spin=rot(rng.uniform(-1.7,1.7)*m,rng.uniform(-1.27,1.27)*m,rng.uniform(-1.86,1.86)*m)
        rec['linear']=(spin@rec['linear']).tolist()
        offset=np.array([rng.uniform(-.017,.017)*m,rng.uniform(-.016,.016)*m,rng.uniform(-.016,.001)*m])
        rec['xyz']=(xy[i]+offset).tolist()
        q[:]=(q-xy[i])@spin.T+rec['xyz']
def settle():
    """Reject flecks balanced on vertical faces. Redress feet after the last slump."""
    reader=Cast(layers=['01','02','03','04','05','06','07','08','09','10','11','12','13','16','19','20','21','25'],exclude=('water',))
    for (g,k),items in site.by.items():
        if g[:2] not in ('14','15','22') or not items:continue
        keep=[]
        centers=np.array([v.mean(0) for v,_,_ in items])
        radius=np.array([np.ptp(v[:,:2],axis=0).max() for v,_,_ in items])
        above=centers[:,2]+.023+.61*radius
        xy=centers[:,:2]
        heights=np.stack([reader.height(xy+radius[:,None]*offset,above) for offset in [[0,0],[.28,0],[0,.28],[-.28,0],[0,-.28]]])
        for i,(p,f,t) in enumerate(items):
            z=np.median(heights[:,i]);r=radius[i]
            if abs(z-centers[i,2])>r*.38+.014:continue
            if np.ptp(heights[:,i])>r*.72+.044:continue
            if g[:2]=='14' and 3.8<xy[i,0]<5.35 and 14.<xy[i,1]<25 and r>.097:continue
            p[:,2]+=z+.26*np.ptp(p[:,2])-centers[i,2]
            keep.append((p,f,t))
        items[:]=keep

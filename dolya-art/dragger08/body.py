"""Dragger / tier VIII. Parametric geometry in metres, nose at -X, dorsal axis +Z."""
from math import sin, cos, pi, sqrt, exp, atan2, radians, floor
from mathutils import Vector
from functools import lru_cache

TAU = 2*pi
V = Vector
def clamp(x): return min(1.,max(0.,x))
def sm(x):
    t = clamp(x)
    return t*t*(3-2*t)
def gauss(t): return exp(-t*t)
def sp(x,n): return (1 if x >= 0 else -1)*abs(x)**n
def mix(a,b,t): return a*(1-t)+b*t
@lru_cache(None)
def hexcol(value):
    return tuple(int(value[k:k+2],16)/255 for k in (0,2,4))
def color(value):
    return hexcol(value) if isinstance(value,str) else value
def blend(a,b,t):
    return tuple(mix(x,y,t) for x,y in zip(color(a),color(b)))
def tint(col,w): return tuple(clamp(x*w) for x in color(col))
def interp(table, t):
    for a,b in zip(table,table[1:]):
        if t<=b[0]:
            return [mix(x,y,clamp((t-a[0])/(b[0]-a[0]))) for x,y in zip(a[1:],b[1:])]
    return table[-1][1:]

class Drawing:
    def __init__(self):
        self.v=[]; self.f=[]; self.paint=[]; self.mat=[]; self.groups={}
        self.pieces=[]
    def patch(self,name,points,faces,col,mat=0):
        pos=len(self.v)
        self.groups.setdefault(name,[]).extend(range(pos,pos+len(points)))
        self.v.extend([tuple(p) for p in points])
        self.pieces.append((name,pos,len(points),len(self.f),len(faces)))
        for i,face in enumerate(faces):
            self.f.append(tuple(j+pos for j in face))
            c=col(i,face) if callable(col) else col
            self.paint.append(color(c))
            self.mat.append(mat)
    def tube(self,name,rings,col,mat=0,loop=False):
        n,m=len(rings[0]),len(rings)
        faces=[]
        points=[p for r in rings for p in r]
        for j in range(m if loop else m-1):
            for i in range(n):
                b=j*n; t=(j+1)%m*n
                faces.append((b+i,b+(i+1)%n,t+(i+1)%n,t+i))
        if not loop:
            for j in (0,m-1):
                center=len(points)
                points.append(sum((V(p) for p in rings[j]),V())/n)
                for i in range(n):
                    faces.append((j*n+i,j*n+(i+1)%n,center))
        def shade(i,f):
            j=i//n
            if not loop and j>=m-1:
                j=0 if j==m-1 else m-2
            return col(j,i%n) if callable(col) else col
        self.patch(name,points,faces,shade,mat)

    def swept(self,name,path,col,n=10,mat=0,up=(0,0,1)):
        # Ordered centre, two radii. Parallel transport keeps thin rings from twisting.
        q=[V(v[:3]) for v in path]; rows=[]
        u=V(up)
        for j,p in enumerate(q):
            axis=(q[min(len(q)-1,j+1)]-q[max(j-1,0)]).normalized()
            if abs(u.dot(axis))>.995:u=axis.orthogonal().normalized()
            u=(u-u.dot(axis)*axis).normalized()
            side=axis.cross(u)
            rows.append([p+u*(path[j][3]*cos(TAU*i/n))+side*(path[j][4]*sin(TAU*i/n)) for i in range(n)])
        self.tube(name,rows,col,mat)

    def oval(self,name,origin,radii,col,mat=0,n=12,m=7,axes=None):
        a,b,c=radii
        x,y,z=axes or (V((1,0,0)),V((0,1,0)),V((0,0,1)))
        rings=[]
        for j in range(m):
            lat=(j+.45)*pi/(m-.10)-pi*.5
            rings.append([V(origin)+a*cos(lat)*cos(i*TAU/n)*x+b*cos(lat)*sin(i*TAU/n)*y+
                          c*sin(lat)*z for i in range(n)])
        self.tube(name,rings,col,mat)

    def panel(self,name,fn,nu,nv,col,mat=0,thick=.03,lip=.016,edge=None,side=None):
        # Coons-style grid with a thin chamfer and a closed underside.
        pts=[];fs=[];rgb=[]
        def at(i,j):return i+j*(nu+1)
        for j in range(nv+1):
            for i in range(nu+1):
                u,v=i/nu,j/nv
                if i in (0,nu) and j in (0,nv):
                    u+=.22*(1-2*u)/nu;v+=.22*(1-2*v)/nv
                pts.append(tuple(fn(u,v)))
        for j in range(nv):
            for i in range(nu):
                a=at(i,j)
                fs.append((a,a+1,a+nu+2,a+nu+1))
                rgb.append(col((i+.5)/nu,(j+.5)/nv) if callable(col) else col)
        rim=([at(i,0) for i in range(nu)]+[at(nu,j) for j in range(nv)]
             +[at(i,nv) for i in range(nu,0,-1)]+[at(0,j) for j in range(nv,0,-1)])
        centres=sum((V(pts[i]) for i in rim),V())/len(rim)
        old=rim
        for offset,depth,shade in ((lip*.52,lip,edge),(lip*.49,thick,side)):
            indices=[]
            for k,idx in enumerate(rim):
                u,v=idx%(nu+1)/nu,(idx//(nu+1))/nv
                p=V(pts[idx]); du=V(fn(clamp(u+.0001),v))-V(fn(clamp(u-.0001),v))
                dv=V(fn(u,clamp(v+.0001)))-V(fn(u,clamp(v-.0001)))
                normal=du.cross(dv).normalized()
                tangent=(V(pts[rim[(k+1)%len(rim)]])-V(pts[rim[k-1]])).normalized()
                outward=tangent.cross(normal)
                indices.append(len(pts))
                pts.append(p+outward*offset-normal*depth)
            for k,vtx in enumerate(old):
                k1=(k+1)%len(rim)
                fs.append((vtx,old[k1],indices[k1],indices[k]))
                rgb.append(shade if shade is not None else tint(rgb[0],.78))
            old=indices
        idx=len(pts)
        pts.append(sum((V(pts[i]) for i in old),V())/len(old))
        for k,vtx in enumerate(old):
            fs.append((idx,vtx,old[(k+1)%len(old)]));rgb.append(side or tint(rgb[0],.45))
        self.patch(name,pts,fs,lambda i,f:rgb[i],mat)

def shellpos(u,v,h=0):
    # Overhanging rim above the head, arched at each leg, slightly scalloped.
    r=sqrt(u*u+v*v)
    th=atan2(v,u)
    fore=clamp(-cos(th))
    arch=(.456*fore**5+.229*gauss((abs(th)-2.34)/.44)+.148*gauss((abs(th)-.80)/.455))
    ripple=.009*cos(6*th+.25)+.006*cos(11*th)
    z=.434+.952*max(0,1-r**2.28)**1.08+(arch+ripple)*r**3.8
    return V((1.235*u+.081, 1.035*v*(1-.054*u),z+h))
def dome(th,r,h=0):
    return shellpos(r*cos(th),r*sin(th),h)

def shell(d):
    # The recessed bed joins the individual scutes visually, with a returned lip.
    n=64
    spec=[(.09,-.036),(.25,-.036),(.44,-.036),(.58,-.036),(.71,-.036),(.82,-.036),
          (.875,-.008),(.94,-.002),(.98,-.004),(.998,-.011),(1.003,-.032),
          (.985,-.058),(.918,-.117),(.813,-.226),(.745,-.315)]
    rings=[[dome(i*TAU/n,r,h) for i in range(n)] for r,h in spec]
    d.tube('Shell.Bed',rings,lambda j,i: ('3d2c20' if j<9 else ('59341f' if j<11 else '36271c')),1)
    # Large central shield, broader shoulders towards the back.
    def vertebra(t):
        return (abs(cos(t)/.635)**2.85+abs(sin(t)/.44)**2.85)**(-1/2.85)*(1+.018*cos(5*t))
    rr=[.12,.28,.46,.64,.805,.935,.981,.999,.995]
    top=[]
    for r in rr:
        top.append([dome(t,vertebra(t)*r,.041-.022*r*r if r<.99 else (.012 if r>.998 else -.071))
                    for t in (i*TAU/40 for i in range(40))])
    d.tube('Shell.Crown',top,lambda j,i: '493d2d' if j==7 else ('695630' if j==6 else tint('42452f',1.045-.018*j+.025*sin(i*.82))),1)
    # Angular sectors grow out of the median plate.
    angles=(-157,-117,-64,-24,24,64,117,157,203)
    for k,(a,b) in enumerate(zip(angles,angles[1:])):
        center=radians((a+b)*.5)
        def surface(u,v):
            # ring coordinate is first for an outward-facing cross product
            r0=vertebra(center)
            span=radians(b-a)
            th=radians(a)+span*v+.022*cos(2*center)*u+(.5-v)*.030/(.65+u*.35)
            r=mix(vertebra(th)+.015,.877,u)
            return dome(th,r,.009+.023*(sin(pi*u)*sin(pi*v)))
        base=['554e38','5b563c','514b37','585139','524e38','58553e','565139','59523b'][k]
        d.panel('Shell.Costal.%02d'%(k+1),surface,5,7,
                lambda u,v:tint(base,.63+.20*(1-u)+.025*sin(v*7+k)),
                1,.069,.011,'5c4c34','382a1c')
    for k in range(20):
        a=k*TAU/20
        def rim(u,v):
            th=a+.0043+v*(TAU/20-.0086)+.012*sin(a*3)*(u-.5)
            r=.882+.119*u
            return dome(th,r,.012+.002*u+.004*sin(v*pi))
        c=blend('55331b','7d4a20',.47+.135*sin(k*7.7))
        d.panel('Shell.Marginals',rim,3,4,lambda u,v:tint(c,.73+.53*u),
                1,.05,.005,'ac7139','4b311b')

def trunk(d):
    rows=[]
    for angle in (-78,-60,-46,-34,-22,-9,6,20,34,48,62,78):
        a=radians(angle)
        rows.append([V((.018+1.007*cos(i*TAU/32)*cos(a),.825*sin(i*TAU/32)*cos(a),
                        .556+.311*sin(a))) for i in range(32)])
    d.tube('Torso',rows,lambda j,i:tint('554733',.94+.043*cos(i*1.6)+.06*cos(j*1.55)))
    # Paired ventral shield rows. Their ventral faces point towards -Z.
    shape=[(-1.005,.173,.407),(-.935,.278,.303),(-.699,.455,.211),(-.39,.65,.182),
           (-.115,.708,.161),(.115,.70,.160),(.396,.591,.186),(.665,.471,.222),(.872,.325,.269),(.97,.216,.297)]
    def under(u,v):
        x=-.999+1.948*u
        w,z=interp(shape,x)
        t=(1-2*v)
        return (x,t*w,z+.116*t*t+.029)
    d.panel('Belly.Underplate',under,23,12,'704625',1,.15,.008,'694526','664528')
    for s,side in ((1,'L'),(-1,'R')):
        for k,(a,b) in enumerate(zip([-.985,-.546,-.048,.432],[ -.546,-.048,.432,.915])):
            def scute(u,v):
                t=v if s<0 else 1-v
                x=mix(a+.01,b-.01,u)+.038*sin(pi*t)
                w,z=interp(shape,x)
                return (x,s*(.009+(w-.009)*t),z+.11*t**2-.015*sin(pi*u)*sin(pi*v))
            d.panel('Belly.'+side+str(k),scute,6,6,lambda u,v:tint('96693e',.97+.1*sin(v*pi)),
                    1,.097,.012,'d9a763','774722')
    for s,side in ((1,'L'),(-1,'R')):
        # Short flared root. The centre of the aperture is left clear.
        root=[]
        for x,y,z,w,h in [(-.749,.172,.434,.147,.089),(-.859,.175,.427,.151,.093),
                          (-.936,.174,.417,.145,.096),(-.973,.174,.409,.126,.069),(-.988,.173,.407,.10,.043)]:
            root.append([(x,s*(y+w*sp(sin(i*TAU/14),.73)),z+h*sp(cos(i*TAU/14),.74)) for i in range(14)])
        d.tube('Plastron.Anchor.'+side,root,lambda j,i:tint('89613a',1+.08*cos(i*TAU/14)),1)
        rings=[]
        for i in range(32):
            a=i*TAU/32
            dir=V((.975,-s*.102,-.279)).normalized()
            ax=V((s*.105,1,0)).normalized();up=dir.cross(ax).normalized()
            centre=V((-.978,s*.173,.245))+ax*(.122*cos(a))+up*(.141*sin(a))
            radial=ax*cos(a)+up*sin(a)
            radius=.041+.01*clamp(sin(a))**4+.001*cos(2*a)
            rings.append([centre+radius*(dir*cos(j*TAU/10)+radial*sin(j*TAU/10)) for j in range(10)])
        d.tube('Loops.'+side,rings,lambda j,i:tint('b99364',(.93+.045*cos(j*1.1))*(1-.18*clamp(-sin(i*TAU/10)))),2,True)
    # A segmented taper emerging under the rear edge.
    tail=[(.74,0,.43,.143,.17),(.942,0,.435,.15,.159),(1.088,0,.399,.115,.131),
          (1.101,0,.396,.125,.138),(1.19,0,.358,.098,.109),(1.20,0,.353,.108,.118),
          (1.294,0,.322,.070,.084),(1.305,0,.317,.076,.087),(1.482,0,.325,.043,.049),
          (1.562,0,.34,.008,.009)]
    d.swept('Tail',tail,lambda j,i: '443522' if j in (2,4,6) else tint('756044',1-.035*j),12)


def legs(d):
    # Horizontal sections give the feet a real bearing surface.
    front=[(0,-.952,.9,.159,.165),(.013,-.946,.91,.218,.221),(.077,-.934,.91,.243,.226),
           (.139,-.891,.91,.24,.221),(.177,-.852,.901,.223,.219),(.203,-.839,.895,.237,.229),
           (.27,-.793,.892,.242,.235),(.33,-.74,.884,.248,.232),(.354,-.715,.876,.24,.224),
           (.373,-.698,.875,.246,.237),(.45,-.624,.83,.247,.233),(.497,-.60,.79,.258,.234),
           (.54,-.58,.72,.24,.227),(.548,-.57,.707,.236,.214),(.572,-.56,.683,.227,.221),
           (.619,-.533,.615,.212,.226),(.69,-.518,.531,.164,.191),(.74,-.51,.49,.092,.123)]
    rear=[(0,.691,.852,.13,.142),(.014,.69,.851,.195,.18),(.065,.70,.843,.209,.191),
          (.105,.72,.843,.2,.19),(.132,.73,.848,.185,.168),(.158,.745,.847,.199,.188),
          (.22,.764,.83,.206,.191),(.25,.767,.818,.196,.183),(.265,.759,.805,.212,.213),
          (.342,.75,.765,.236,.221),(.407,.743,.718,.242,.242),(.466,.73,.646,.235,.213),
          (.508,.695,.589,.231,.208),(.564,.651,.533,.205,.211),(.636,.587,.449,.126,.159)]
    # Bend the upper section back into the socket. Keep the elbow below the shell.
    front=[(z,x-.016*(1-sm(z/.4))+.047*sm(z/.45)+.042*gauss((z-.39)/.12),y-.076-.079*sm((z-.32)/.34)+.039*gauss((z-.373)/.12),
            w*(1.16-.24*sm((z-.35)/.31)),b*(1.18-.24*sm((z-.32)/.34))) for z,x,y,w,b in front]
    rear=[(z,x-.045,y+.025-.12*sm((z-.235)/.27),w*(1.1-.25*sm((z-.3)/.21)),b) for z,x,y,w,b in rear]
    for s,side in ((1,'L'),(-1,'R')):
        for back,body in enumerate((front,rear)):
            root=('Hind' if back else 'Fore')+'.'+side
            n=18
            rows=[]
            for j,(z,x,y,w,b) in enumerate(body):
                ring=[]
                for i in range(n):
                    t=i*TAU/n
                    h=z if j<2 else z+.009*cos(3*t+j*.35)+(.024*cos(5*t+.44)+.007*sin(8*t))*(not back and j in [5,6])
                    a=t+.042*sin(j*2.35)
                    ring.append((x+w*sp(cos(a),.89),s*(y+b*sp(sin(a),.89)),h))
                rows.append(ring)
            def paint(j,i):
                z,x,y,w,b=body[j]
                base=blend('3a281f','5f543b',sm((z-.133+.039*cos(i*2.7))/.224)) if not back else blend('473724','655338',sm(z/.24))
                if j in ([4,7] if back else [4,8,12]): base=tint(base,.852)
                return tint(base,.965+.065*sin(i*1.72+j*3))
            d.tube(root,rows,paint)
            # A padded upper limb reaches into the shoulder.
            d.oval(root+'.Shoulder',(.584 if back else -.459,s*.559,.383 if back else .49),
                   (.245,.275,.231) if back else (.25,.285,.258),'4c3f2a',n=14,m=8)
            # Wide keratin scales on the outside of each forearm.
            for ri in range(3):
                for ci in range(4 if not back else 3):
                    a=.55+ci*.52+ri%2*.206
                    z0=(.253 if not back else .177)+ri*(.081 if not back else .069)
                    def scale(u,v):
                        t=a+(u-.5)*.51
                        z=z0+(.078 if not back else .065)*(v-.5)+.011*abs(2*u-1)
                        x,y,w,b=interp(body,z)
                        bump=.0005+.009*sin(pi*u)*sin(pi*v)
                        return (x+sp(cos(t),.89)*(w+bump),s*(y+sp(sin(t),.89)*(b+bump)),z)
                    def outside(u,v):
                        return scale(u if s>0 else 1-u,v)
                    tone=('4d3924' if ri==0 and not back else ('61573e' if (ri+ci)%3 else '5d5135'))
                    d.panel(root+'.Scales',outside,2,2,tone,0,.026,.004,tint(tone,1.08),'463521')
            # Three digits with individual horn sheaths, spread away from the toes.
            for i in (-1,0,1):
                a=(.91 if back else .31)+i*.58
                aim=V((-cos(a),s*sin(a),0))
                x,y=body[2][1:3]
                start=V((x,y*s,.067 if back else .074))
                f=(.86 if back else 1.1)*(.95 if i else 1.)
                root_at=start+aim*(.167 if back else .204)
                toe=[]
                for off,z,r in [(-.07,.077,.074),(.02,.081,.082),(.065,.074,.074),(.094,.066,.056)]:
                    p=root_at+aim*off*f
                    toe.append((p.x,p.y,z*f,r*f*.86,r*f))
                d.swept(root+'.Digits',toe,lambda j,k:tint('4b3b2a' if back else '37271c',1-.04*j),10,3)
                claw=[]
                for off,z,r in [(.058,.069,.043),(.084,.073,.054),(.12,.066,.049),(.157,.049,.036),
                                 (.178,.027,.02),(.187,.012,.005)]:
                    p=root_at+aim*(off*f)
                    claw.append((p.x,p.y,z*f,r*f*.8,r*f))
                d.swept(root+'.Claws',claw,lambda j,k:tint('ae895e' if back else '735237',
                        .81+.067*j+.065*cos(k*TAU/10)),10,2)

def head(d):
    # Width, bottom and crown at each station. Angular break for a long, low forehead.
    shape=[(-1.671,.064,.566,.675),(-1.611,.142,.54,.73),(-1.522,.198,.528,.785),
           (-1.432,.234,.517,.826),(-1.332,.277,.505,.857),(-1.232,.302,.496,.87),
           (-1.122,.308,.494,.852),(-1.044,.295,.502,.832),(-.987,.266,.496,.802),
           (-.89,.256,.478,.773),(-.75,.257,.465,.731)]
    def skin(x,t,s=1,lift=0):
        w,low,high=interp(shape,x)
        return V((x,s*(w+lift)*sp(cos(t),.84),(high+low)*.5+(.5*(high-low)+lift)*sp(sin(t),.84)))
    def face_col(j,i):
        t=(i+.5)*TAU/24
        return tint(blend('5c472e','514b32',sm(sin(t)+.38)),
                    1+.058*sin(3*i+.71*j)+.037*cos(2.4*j+i))
    d.tube('Head',[[skin(r[0],i*TAU/24) for i in range(24)] for r in shape],face_col)
    # Neck bands flare, with dark valleys on the trailing edge.
    folded=[(-1.19,.233,.66,.14),(-1.112,.293,.658,.171),(-1.065,.309,.653,.179),
            (-1.018,.295,.647,.18),(-.994,.317,.639,.202),(-.95,.329,.638,.209),
            (-.92,.309,.628,.20),(-.886,.345,.62,.22),(-.828,.345,.614,.221),
            (-.79,.325,.60,.218),(-.753,.357,.61,.232),(-.66,.35,.595,.24)]
    rings=[]
    for j,(x,w,z,h) in enumerate(folded):
        rings.append([(x-.04*cos(i*TAU/20)**2+.013*sin(3*i*TAU/20),
                       w*cos(i*TAU/20),z+h*sin(i*TAU/20)) for i in range(20)])
    d.tube('Neck',rings,lambda j,i:tint('69563e' if j not in (2,5,8) else '493922',.93+.055*cos(i*1.7)))
    # Broad central nasal scale.
    def nose(u,v):
        x=-1.613+.429*u
        return skin(x,pi/2+(.5-v)*(.96+.22*sin(pi*u)),1,.014+.008*sin(pi*v))
    d.panel('Forehead',nose,6,6,'585438',0,.037,.007,'706143','473727')
    # Lower jaw and the hook are independent of the eyelid and nostril plates.
    jaw=[(-1.688,.061,.543,.594),(-1.646,.107,.52,.618),(-1.552,.153,.498,.606),
         (-1.411,.204,.494,.621),(-1.271,.251,.48,.578),(-1.204,.228,.493,.564)]
    def muzzle(name,table,base):
        rows=[]
        for x,w,low,hi in table:
            rows.append([(x,w*sp(cos(i*TAU/16),.84),(hi+low)*.5+(hi-low)*.5*sp(sin(i*TAU/16),.85)) for i in range(16)])
        d.tube(name,rows,lambda j,i:tint(base,.98+.11*sin((i+.5)*TAU/16)-.028*j),2)
    muzzle('Chin',jaw,'745136')
    beak=[(-1.801,.013,.501,.534),(-1.795,.037,.507,.58),(-1.774,.075,.532,.626),
          (-1.743,.117,.554,.662),(-1.698,.142,.573,.702),(-1.65,.151,.583,.73),
          (-1.603,.147,.604,.74),(-1.566,.113,.62,.731)]
    muzzle('Bill',beak,'a98050')
    for s,side in ((1,'L'),(-1,'R')):
        # Nostrils on the two dorsolateral faces of the bill.
        axis=V((-.43,.72*s,.54)).normalized()
        across=V((.88,.5*s,.025)).normalized()
        cross=axis.cross(across).normalized()
        pos=V((-1.677,.125*s,.689))
        d.oval('Nares.'+side,pos,(.036,.022,.013),'a57845',2,12,5,(across,cross,axis))
        d.oval('Nares.'+side,pos+.007*axis,(.027,.013,.012),'261a11',1,12,5,(across,cross,axis))
        # Jaw crease, then a short fleshy fold under the eye.
        line=[]
        for x,t,r in [(-1.628,-.37,.006),(-1.56,-.39,.012),(-1.485,-.36,.010),
                      (-1.395,-.32,.009),(-1.347,-.34,.005),(-1.329,-.36,.002)]:
            p=skin(x,t,s,.004)
            line.append((*p,r,r))
        d.swept('Mouth.'+side,line,'281a10',7,1)
        # Eye plane tilted toward the nose. A dark sclera and pigment rings behind a catchlight.
        normal=V((-.42,s*.881,.22)).normalized()
        sideway=V((.89,s*.43,0)).normalized()
        up=normal.cross(sideway).normalized()
        if up.z<0: up=-up
        basis=(sideway,up,normal)
        eye=skin(-1.448,.215,s,-.028)
        for k,(a,b,c,h,col) in enumerate([(.085,.062,.025,0,'42331f'),(.064,.056,.024,.019,'21160e'),
                  (.044,.045,.017,.037,'824619'),(.036,.037,.014,.044,'bd8337'),
                  (.024,.03,.011,.051,'191209')]):
            d.oval('Eye.'+side,eye+normal*h,(a,b,c),col,4,16,6,basis)
        d.oval('Eye.'+side,eye+normal*.061+up*.013-sideway*.01,(.0064,.0064,.004),'fff0c8',5,9,5,basis)
        brow=[]
        for x,t,r in [(-1.598,.325,.007),(-1.536,.366,.036),(-1.465,.484,.054),
                      (-1.38,.57,.047),(-1.304,.65,.038),(-1.22,.7,.005)]:
            brow.append((*skin(x,t,s,.019),r*.63,r))
        d.swept('Brow.'+side,brow,lambda j,i:tint('5e5a3d',1-.15*(cos(TAU*i/9)<0)),9)
        bottom=[]
        for x,t,r in [(-1.52,.05,.004),(-1.46,-.08,.015),(-1.386,.018,.019),(-1.30,.26,.004)]:
            bottom.append((*skin(x,t,s,.008),r,r))
        d.swept('Lid.'+side,bottom,'766045',7)
        # Two tapered ivory slashes per cheek. The strips follow the angular cross sections.
        for j in range(2):
            def stripe(u,v):
                v=v if s>0 else 1-v
                x= -1.32+.113*j+.134*u+.027*sin(u*pi)+(.002+.04*sin(pi*u)**.84)*(v-.5)
                t=-.58+1.221*u
                return skin(x,t,s,.006+.001*sin(v*pi))
            d.panel('Stripes.'+side,stripe,8,2,'d9c596',0,.012,.0012,'c0ad85','988563')

def build():
    d=Drawing()
    trunk(d);legs(d)
    start=len(d.v)
    head(d)
    for i in range(start,len(d.v)):
        x,y,z=d.v[i]
        t=sm((-x-.8)/.45)
        d.v[i]=(x-.024*t,y*1.06,z+.029*t)
    shell(d)
    return d

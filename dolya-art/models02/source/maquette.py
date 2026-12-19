"""Две зарубки. Съёмочные миниатюры, только для статичного эскиза.
Run in a new factory-startup Blender process with -- <concept directory>.
Units are metres. Positive Y is the direction of travel.
"""
from pathlib import Path
from math import sin, cos, pi, tau, copysign, radians
from mathutils import Vector as V, Euler, Matrix
from random import Random
import bpy, sys, json

root = Path(sys.argv[sys.argv.index('--')+1])
stage = root/'Этюд'
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1
bpy.context.preferences.filepaths.save_version=0
rng=Random(81)
Z=V((0,0,1))
X=V((1,0,0))
Y=V((0,1,0))
I=Matrix.Identity(3)
rot=lambda a,b,c:Euler(tuple(map(radians,(a,b,c))),'XYZ').to_matrix()
def rgb(s):
    v=[int(s[q:q+2],16)/255 for q in (0,2,4)]
    return [(e/12.92 if e<=.04045 else ((e+.055)/1.055)**2.4) for e in v]

def make_mat(title, rough, metal):
    mat=bpy.data.materials.new(title)
    mat.use_nodes=True
    g=mat.node_tree
    bs=g.nodes.get('Principled BSDF')
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    c=g.nodes.new('ShaderNodeVertexColor')
    c.layer_name='Pigment'
    c.location=(-415,220)
    g.links.new(c.outputs[0],bs.inputs['Base Color'])
    if title=='Lamp':
        bs.inputs['Emission Color'].default_value=(1,.37,.075,1)
        bs.inputs['Emission Strength'].default_value=4.5
    return mat
mats=[make_mat(*spec) for spec in [('Cloth',.87,0),('Hide',.61,0),('Iron',.38,.68),('Lamp',.3,0)]]
class Part:
    def __init__(self):
        self.v=[];self.f=[];self.s=[];self.c=[];self.m=[]
    def face(self,ids,mi,smooth):
        self.f.append(tuple(ids));self.s.append(smooth);self.m.append(mi)
    def mesh(self,name,loc):
        mesh=bpy.data.meshes.new(name)
        mesh.from_pydata([tuple(p) for p in self.v],[],self.f)
        mesh.update()
        if mesh.validate():raise RuntimeError('Invalid geometry '+name)
        order=sorted(set(self.m))
        for mi in order:mesh.materials.append(mats[mi])
        for p,sm,mi in zip(mesh.polygons,self.s,self.m):
            p.use_smooth=sm;p.material_index=order.index(mi)
        attr=mesh.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='POINT')
        for q,col in zip(attr.data,self.c):q.color=col
        obj=bpy.data.objects.new(name,mesh)
        col=bpy.data.collections.new(name)
        sc.collection.children.link(col)
        col.objects.link(obj)
        obj.location=loc
        mesh.calc_loop_triangles()
        print('MODEL',name,'vertices',len(mesh.vertices),'tris',len(mesh.loop_triangles))
        return obj
    def add(self,rings,col,mi=0,smooth=True,levels=None,caps=True):
        # Ordered circles in the local XY plane, ascending along local Z.
        n=len(rings[0]); first=len(self.v); base=rgb(col)
        for j,ring in enumerate(rings):
            t=len(self.v)
            for i,p in enumerate(ring):
                self.v.append(V(p))
                k=(levels[j] if levels else 1)*rng.uniform(.954,1.052)
                self.c.append(tuple(min(1,v*k) for v in base)+(1.,))
            if j:
                for i in range(n):
                    h=(i+1)%n
                    self.face([t-n+i,t-n+h,t+h,t+i],mi,smooth)
        if caps:
            self.face(range(first+n-1,first-1,-1),mi,False)
            self.face(range(t,t+n),mi,False)
def signed(a,p):
    return copysign(abs(a)**p,a)
def loft(profile,col,mi=0,n=12,pos=(0,0,0),basis=I,shape=1.,fold=0.,drape=0.,smooth=True,levels=None):
    rows=[]
    for j,key in enumerate(profile):
        z,w,h=key[:3]
        x,y=key[3:] if len(key)>3 else (0,0)
        row=[]
        for i in range(n):
            t=tau*i/n
            k=1+fold*(1-j/len(profile))*(cos(7*t+.6*z)+.38*cos(4*t+3*z))
            zz=z+drape*(1-j/len(profile))**1.5*(sin(t)+.24*cos(5*t))
            row.append(V(pos)+basis@V((x+w*signed(cos(t),shape)*k,y+h*signed(sin(t),shape)*k,zz)))
        rows.append(row)
    part.add(rows,col,mi,smooth,levels)
def beam(a,b,r,col,mi=0,n=9,r2=None,bevel=False,smooth=True):
    a=V(a);d=V(b)-a; length=d.length
    if length<.0001:raise ValueError((a,b))
    bmat=d.to_track_quat('Z','Y').to_matrix()
    r2=r if r2 is None else r2
    if bevel:
        s=min(.15*length,.23*r)
        ring=[(0,r*.78,r*.78),(s,r,r),(length-s,r2,r2),(length,.81*r2,.81*r2)]
    else:ring=[(0,r,r),(length,r2,r2)]
    loft(ring,col,mi,n,a,bmat,smooth=smooth)
def box(p,dims,col,mi=0,angles=(0,0,0),bevel=.12,basis=None):
    m=rot(*angles) if basis is None else basis
    w,h,d=V(dims)*.5
    b=min(w,h,d)*bevel
    def corners(a,c,s,z):
        return [V(p)+m@V((x,y,z)) for x,y in [(a,c-s),(a-s,c),(-a+s,c),(-a,c-s),(-a,-c+s),(-a+s,-c),(a-s,-c),(a,-c+s)]]
    part.add([corners(w-b,h-b,b*.65,-d),corners(w,h,b,-d+b),corners(w,h,b,d-b),corners(w-b,h-b,b*.65,d)],col,mi,False,[.75,.91,1,1.06])
def egg(p,rr,col,mi=0,n=10,m=6,angles=(0,0,0)):
    levels=[pi*(j/m-.5)*.95 for j in range(m+1)]
    loft([(rr[2]*sin(t),rr[0]*cos(t),rr[1]*cos(t)) for t in levels],col,mi,n,p,rot(*angles),levels=[.7+.3*(sin(v)+1)/2 for v in levels])
def cable(points,r,col,mi=0,n=6):
    pts=[V(p) for p in points]
    rings=[];last=None
    for j,p in enumerate(pts):
        tangent=(pts[min(j+1,len(pts)-1)]-pts[max(j-1,0)]).normalized()
        if last is None or abs(last.dot(tangent))>.97:
            last=(X if abs(tangent.dot(X))<.8 else Y)
        last=(last-tangent*last.dot(tangent)).normalized()
        other=tangent.cross(last)
        rings.append([p+r*(last*cos(i*tau/n)+other*sin(i*tau/n)) for i in range(n)])
    part.add(rings,col,mi)
def loop(p,a,b,rr,r,col,mi=0,steps=16,n=5):
    cable([V(p)+a*cos(t*tau/steps)*rr[0]+b*sin(t*tau/steps)*rr[1] for t in range(steps+1)],r,col,mi,n)
def band_x(p,r,h,col,mi=0,n=14):
    beam(V(p)-X*h*.5,V(p)+X*h*.5,r,col,mi,n)
def strap(points,width,col,mi=1,axis=X):
    for a,b in zip(points,points[1:]):
        p,q=V(a),V(b);z=(q-p).normalized()
        y=z.cross(axis).normalized()
        m=Matrix([y.cross(z),y,z]).transposed()
        box((p+q)*.5,(width,.015,(q-p).length+.012),col,mi,basis=m)
def rivet(p,col='b48f56',r=.009):
    egg(p,(r,r,r),col,2,6,3)

boot='362924';dark='2e2422';leather='5a3926';tan='87563a'
strapcol='513425';edge='b68950';brass='c59756';steel='818890';iron='40464b'
rope='c4a477';linen='bd9f75';skin='a27557';skin2='bd8e6e';red='913426'
def arm(a,b,c,coat,mitten):
    a,b,c=V(a),V(b),V(c)
    d=b-a
    for j in (.36,.49,.59,.78,.86):
        beam(a+d*j,a+d*(j+.085),.108-.025*j,coat,0,14,.096-.021*j,True)
    beam(a,b,.099,coat,0,12,.075,True)
    egg(a,(.104,.097,.097),coat,0,9,5)
    egg(b,(.073,.074,.073),coat,0,9,4)
    d=c-b
    beam(b,c,.073,coat,0,10,.05)
    beam(b+.19*d,c-d*.10,.074,leather,1,10,.056,True)
    beam(b+.18*d,b+.27*d,.076,edge,1)
    beam(c-.17*d,c-.1*d,.06,bronze,2)
    for t in (.39,.60,.77):
        beam(b+t*d,b+(t+.056)*d,.082-t*.023,'402b21',1,12)
        rivet(b+(t+.03)*d+Y*(.082-t*.023),'b9905e',.006)
    if on_form:
        egg(c,(.06,.062,.074),mitten,1,9,5)
    else:
        grip = c.z>1.17 or (c.x<0 and c.y>.14)
        side=1 if c.x>0 else -1
        color=mitten if mitten!=skin2 else 'b87d5c'
        mi=1 if mitten!=skin2 else 4
        egg(c,(.038,.052,.059),color,mi,14,9)
        for j in range(4):
            t=j-1.5
            if grip:
                p=c+Z*(t*.022)+Y*.028
                path=[p+X*side*.021,p+Y*.024,p+Y*.029-X*side*.034,p+Y*.014-X*side*.056,p-Y*.012-X*side*.054]
            else:
                p=c+Y*(t*.022)-Z*.026
                path=[p+X*side*.014,p-Z*.027+X*side*.017,p-Z*(.065-.006*abs(t))+X*side*.009,p-Z*(.081-.007*abs(t))-X*side*.011]
            lock(path,.0127,color,mi,7,3,.94,.87)
            egg(path[-1],(.008,.009,.009),color,mi,9,5)
        lock([c+Y*.012+Z*.03,c-X*side*.027+Y*.034+Z*.018,c-X*side*.038+Y*.044-Z*.018],.018,color,mi,8,3,.92,.72)
        return
    egg(c+V((.037 if a.x<0 else -.037,.024,.021)),(.027,.024,.04),mitten,1,7,4)

bronze='876336'
on_form=False
def body(k):
    heavy=k==0
    coat=['54402d','605639','393f59'][k]
    cloak=[red,'525934','414568'][k]
    pants=['403832','433832','37353b'][k]
    breadth=[1.11,.96,.985][k]
    lead=[1,-1,1][k]
    for side in (-1,1):
        phase=side*lead
        x=side*.116*breadth
        y=(.036 if on_form else (.165 if k==2 else .20))*phase
        hip=V((x,-.008,.91))
        knee=V((x*1.04,(.016 if on_form else .104)*phase+.046,.518))
        ankle=V((x*1.105,y,.113 if on_form or phase>0 else .156))
        beam(hip,knee,.119,pants,0,11,.088,True)
        egg(knee,(.091,.090,.085),pants,0,10,5)
        beam(knee,ankle,.084,pants,0,10,.063)
        d=knee-ankle
        beam(ankle-.105*d,ankle+.87*d,.079,boot,1,12,.095,True)
        beam(ankle+.74*d,ankle+.86*d,.101,leather,1,10,.099,True)
        for v in (.18,.29,.62):beam(ankle+v*d,ankle+(v+.056)*d,.088+v*.013,leather,1,10)
        for j in range(4):
            t=.23+j*.122
            for sign in (-1,1):
                cable([ankle+(t+.118*i/6)*d+(.084+.012*t)*(X*sin(sign*(i-3)*.204)+Y*cos((i-3)*.204)) for i in range(7)],.0046,'896243',1,5)
        foot_ang=0 if on_form else (-3 if phase>0 else -22)
        origin=V((ankle.x,y+.056,.071 if on_form or phase>0 else .114))
        ft=rot(foot_ang,0,-side*4)
        loft([(-.06,.08,.157),(-.012,.084,.162),(.031,.077,.131,0,-.013),(.095,.065,.078,0,-.061)],boot,1,13,origin,ft,shape=.7)
        loft([(-.068,.077,.15),(-.058,.083,.162),(-.036,.084,.163)],dark,1,13,origin,ft,shape=.68)
        for t in (0.,.07):cable([origin+ft@V((a,.04+t,.048-abs(a)*.44-t*.33)) for a in (-.066,0,.066)],.005,'775338',1)
    belt=1.046
    hem=[.684,.62,.282][k]
    width=breadth*(.344 if k==2 else .261)
    coat_depth=.335 if k==2 else .247
    loft([(hem,width,coat_depth),(hem+.036,width+.006,coat_depth),(.84,.261*breadth,.207 if k==2 else .184),(.97,.218*breadth,.15),(1.05,.17*breadth,.125),(1.28,.21*breadth,.151,0,.03),(1.416,.227*breadth,.139,0,.056),(1.469,.16,.12,0,.067),(1.496,.104,.09,0,.066)],coat,n=28,fold=.117,drape=.028,shape=.76,levels=[.53,.81,.82,.97,.82,.96,1.,1.02,1.])
    loft([(hem+.017,width+.012,coat_depth+.012),(hem+.034,width+.014,coat_depth+.013)],'866747' if k!=2 else '8d7555',n=28,fold=.112,drape=.028,shape=.76)
    loft([(1.,.206*breadth,.151),(1.064,.193*breadth,.149)],boot,1,14)
    box((0,.153,1.035),(.094,.026,.067),brass,2)
    box((0,.169,1.035),(.064,.01,.039),leather,1)
    # Pouch worn at the hip and a second separate belt fastening.
    box((.197*breadth,.088,.936),(.129,.123,.16),leather,1,(8,0,21),.34)
    box((.188*breadth,.127,.966),(.135,.071,.093),tan,1,(8,0,21),.4)
    rivet((.176*breadth,.162,.953),brass,.012)
    strap([(-.15,.167,1.02),(.12,.204,1.39),(.186,.073,1.45),(.156,-.087,1.372)],.065,leather)
    if heavy:
        for i in [-.12,-.036,.047,.131]:
            beam((i,.144,1.07),(i*1.22,.169,1.26),.004,'856540',n=5)
    return coat,cloak
def pack(k):
    w=[.414,.387,.324][k]
    depth=[.232,.189,.171][k]
    c=['7e5634','947751','703e26'][k]
    cy=[-.25,-.241,-.212][k]
    a=1.27 if k!=2 else 1.275
    h=[.497,.465,.404][k]
    rear=cy-depth/2
    for s in (-1,1):
        strap([(s*.144,cy,a+.16),(s*.125,-.044,1.421),(s*.116,.03,1.433),(s*.112,.113,1.336),(s*.147,.133,1.122),(s*.158,cy,a-.15)],.041,strapcol)
    box((0,cy,a),(w,depth,h),c,1,bevel=.57)
    box((0,rear+.014,a+.095),(w*.995,.10,h*.53),'724635' if k!=1 else '846c4d',1,bevel=.44)
    box((0,rear-.025,a-.104),(w*.78,.092,.183),c,1,bevel=.39)
    box((0,rear-.073,a-.055),(w*.75,.043,.076),'8a5a36',1,bevel=.46)
    for i in (-1,1):
        x=i*w*.287
        strap([(x,cy+.035,a+h*.50),(x,rear,a+h*.51),(x,rear-.066,a+.139),(x,rear-.065,a-.006),(x,rear-.10,a-.066),(x,rear-.072,a-.19)],.037,strapcol)
        box((x,rear-.073,a+.025),(.048,.014,.043),brass,2)
        box((x,rear-.081,a+.026),(.029,.01,.025),strapcol,1)
    if k==0:
        cent=V((0,cy-.022,1.516))
        band_x(cent,.114,.617,linen,0,18)
        for t in [-.19,.19]:
            band_x(cent+X*t,.119,.046,strapcol,1)
            box(cent+X*t+V((0,-.116,0)),(.043,.013,.046),brass,2)
        for s in [-1,1]:
            end=cent+X*(s*.309)
            for radius in (.069,.097):
                loop(end,Y,Z,(radius,radius),.006,'927045',n=4)
            loop(end+X*(s*.004),Y,Z,(.042,.042),.005,'85654a',n=4)
        egg((.242,-.222,.983),(.083,.092,.124),'916446',1,n=10,m=6)
        beam((.242,-.222,1.056),(.249,-.222,1.145),.026,boot,1,9,.022)
        cable([(.175,-.192,1.297),(.251,-.247,1.161),(.249,-.222,1.068)],.012,leather,1)
    if k==1:
        for i in range(3):
            r=.139-.026*i
            loop((0,rear-.107,1.234),X,Z,(r,r*1.135),.0154,'d4b37e' if i!=1 else rope,0,22)
        box((-.039,rear-.107,1.113),(.049,.044,.078),red,0,(3,15,-5),.35)
        cable([(-.037,rear-.111,1.103),(-.046,rear-.134,1.041),(-.06,rear-.119,1.011)],.012,red)
        start=V((.154,cy,1.014)); end=V((.286,cy-.021,1.572))
        beam(start,end,.063,'513925',1,12,.075,True)
        beam(end-(end-start)*.083,end,.084,tan,1,12,.083)
        for i in range(5):
            p=end+V((.041*cos(tau*i/5),.036*sin(tau*i/5),-.04))
            q=p+V((.048+.025*cos(tau*i/5),0,.19+.031*sin(tau*i/5)))
            beam(p,q,.006,'b48a61',0,5)
            beam(q-(q-p)*.33,q,.017,'c7b697' if i%2 else red,0,5,.008)
        box((-.198,rear-.028,1.163),(.074,.023,.105),tan,1,(2,-11,-4),.15)
        for off in (-.017,.017):beam((-.22,rear-.042,1.141+off),(-.177,rear-.042,1.177+off),.004,'eee7ce',0,5)
    if k==2:
        box((0,rear-.064,1.253),(.06,.029,.105),brass,2,bevel=.4)
        rivet((0,rear-.082,1.271),'433927',.015)
        p=V((.199,-.212,1.003));q=V((.256,-.184,1.583))
        beam(p,q,.054,leather,1,14,bevel=True)
        for t in (.05,.23,.69,.917,.974):beam(p+(q-p)*(t-.018),p+(q-p)*(t+.017),.058,brass if t in (.05,.917,.974) else boot,2 if t>.7 else 1,14)
def shield():
    # A shallow cambered heater shield on the nearer arm.
    pivot=V((-.409,.123,1.073));rotm=rot(12,0,-6)
    def pt(x,y,z):
        return pivot+rotm@V((x,y,z))
    outline=[(-.292,.34),(.265,.34),(.281,.14),(.237,-.13),(.136,-.337),(0,-.493),(-.142,-.334),(-.246,-.127),(-.294,.112)]
    mid=[pt(-.06+.05*(y/.29)**2,y,z) for y,z in outline]
    # Solid plank core is triangulated on both faces to preserve camber.
    j=len(part.v)
    for t in (0.,.042):
        for v in mid+[pt(-.071,0,.033)]:
            part.v.append(v+rotm@X*t)
            part.c.append(tuple(rgb('6d4830'))+(1.,))
    for k in range(9):
        nx=(k+1)%9
        part.face([j+9,j+k,j+nx],1,False)
        part.face([j+19,j+10+nx,j+10+k],1,False)
        part.face([j+nx,j+k,j+k+10,j+nx+10],1,False)
    cable(mid+[mid[0]],.026,'79716a',2,7)
    for p in mid:rivet(p+V((-.019,0,0)),'c6b592',.013)
    for u in (-.145,0,.145):beam(pt(-.073+u*u*.5,u,.32),pt(-.073+u*u*.5,u,-.318 if u else -.45),.005,'402e22',1,5)
    for h in [-.041,.041]:
        for j in range(8):
            u=(j-4)*.034
            v=u+.035
            beam(pt(-.075+u*u*.51,u,h+.81*u),pt(-.075+v*v*.51,v,h+.81*v),.009 if 1<=j<=6 else .005,'c9bea5' if j%3 else 'ded6be',0,5)
    cable([pt(-.028,.01,-.124),(-.324,.151,.992),(-.324,.151,1.103),pt(-.028,.05,.115)],.018,boot,1)
def staff():
    p=V((-.40,.324,.035)); q=V((-.484,.431,1.975))
    beam(p,q,.025,'78482b',1,10,.021)
    for t in (.025,.56,.64,.868,.956):beam(p+(q-p)*(t-.014),p+(q-p)*(t+.014),.032,brass,2,9)
    base=V((-.472,.418,1.721))
    # Small, readable lantern with a bright core.
    loft([(0,.098,.098),(.031,.126,.126),(.056,.097,.097),(.233,.1,.1),(.266,.136,.136),(.28,.136,.136),(.327,.078,.078),(.363,.051,.051),(.375,.056,.056)],'765033',2,10,base,smooth=False)
    beam(base+Z*.047,base+Z*.243,.106,'ffb85b',3,10,.108)
    for i in range(5):
        e=base+V((cos(tau*i/5)*.11,sin(tau*i/5)*.11,0))
        beam(e+Z*.033,e+Z*.269,.012,'352c21',2,6)
    for t in (.043,.234,.269):loop(base+Z*t,X,Y,(.116,.116),.011,brass,2,n=5)
    cable([base+V((.066*cos(t*pi/10),0,.328+.126*sin(t*pi/10))) for t in range(11)],.009,bronze,2)
def make_person(k):
    global part
    part=Part()
    coat,cloak=body(k)
    face(k)
    pack(k)
    if k==0:
        arm((-.237,.067,1.363),(-.305,-.071,1.07),(-.321,.152,1.035),coat,leather)
        arm((.237,.072,1.363),(.291,.144,1.091),(.258,.314,.939),coat,leather)
        shield()
        # Scabbard with straight crossguard.
        d=V((-.073,.72,.69)).normalized()
        a=V((.246,.173,1.038))
        beam(a-d*.72,a,.03,boot,1,7,.046)
        beam(a,a+d*.214,.023,strapcol,1)
        egg(a+d*.225,(.038,.036,.034),brass,2,8,4)
        beam(a+V((0,-.081,.082)),a+V((0,.081,-.082)),.017,brass,2,6)
    if k==1:
        arm((-.210,.061,1.351),(-.269,.012,1.086),(-.332,.184,.917),coat,boot)
        arm((.21,.06,1.351),(.26,-.048,1.063),(.232,-.146,.85),coat,boot)
        bow=[V((-.348-.021*cos(t),.19+.23*cos(t)+.59*sin(t)-.23,.916+.38*sin(t)-.17*(cos(t)-1))) for t in [-1.52+.19*j for j in range(17)]]
        cable(bow,.018,'865b34',1,n=7)
        beam(bow[0],bow[-1],.003,'e1c994',0,5)
    if k==2:
        arm((-.21,.06,1.35),(-.267,.046,1.108),(-.449,.392,1.223),coat,skin2)
        arm((.21,.06,1.35),(.252,.026,1.073),(.266,.157,.886),coat,skin2)
        staff()
    return part

def post(x,y,top,rad=.122):
    color=rng.choice(['755644','75563f','87664c','654633'])
    loft([(-1.3,rad*1.03,rad*.92),(-.38,rad*1.08,rad*1.06),(-.12,rad,rad),(top-.08,rad*.98,rad),(top,rad*.96,rad*.91),(top+.017,rad*.76,rad*.73)],color,1,9,(x,y,0),shape=.55,fold=.07,smooth=False,levels=[.29,.43,.7,1.,1.02,1.3])
    for t in range(3):
        loop(V((x,y,top-.153+t*.032)),X,Y,(rad*1.082,rad*1.1),.019,'9e835e',0,13)
    for th in [0,1.65,3.3,4.7]:
        off=V((x+rad*cos(th),y+rad*sin(th),top-.05))
        beam(off-Z*.253,off-Z*.59,.005,'4d3827',1,5)
    box((x-.013,y+.04,top+.018),(rad*.95,.009,.006),'433426',1,(0,0,20))
def plank(center,dims,angle,color):
    w,d,h=dims
    box(center,dims,color,1,(0,0,angle),.43)
    pos=V(center);M=rot(0,0,angle)
    for j in range(6):
        x=rng.uniform(-w*.26,w*.26)
        y=rng.uniform(-.31,.31)*d
        r=rng.uniform(.09,.20)*w
        z=h*.5+.0009
        m=M@V((x,y,z))+pos
        beam(m-M@X*r,m+M@X*r,.0037,'54402e' if j%2 else 'b3906b',1,4,.001)
def pier():
    global part
    part=Part()
    for x in (-.845,.845):
        box((x,-1.89,-.167),(.173,4.80,.206),'5e493a',1,bevel=.23)
    for i in range(16):
        if i==12: continue
        y=.32-.288*i
        w=2.205+rng.uniform(-.095,.055)
        shift=rng.uniform(-.054,.054)
        tilt=rng.uniform(-.6,.6)
        if i==15: tilt=3.1;w=1.992;shift=-.127
        if i==13: shift=.23;w=1.72;tilt=1.66
        if i==10: tilt=-1.52
        z=rng.uniform(-.012,.013)
        plank((shift,y,z),(w,.27+rng.uniform(-.016,.005),.143),tilt,rng.choice(['79604d','8b705a','665448','9c7959','775e49']))
        for x in (-.835,.835):
            if abs(x-shift)<w*.5-.032: beam((x,y,z+.065),(x,y,z+.079),.016,iron,2,6)
    for x in (-1.132,1.132):
        for y in (.075,-1.976,-3.957):
            post(x,y,rng.uniform(.51,.91))
    for j in range(3):
        loop(V((-.456,-1.27,.101+j*.032)),X,Y,(.311,.36),.022,'9f865f',steps=24)
    cable([(-.153,-1.3,.179),(-.043,-1.27,.126),(.14,-1.16,.104),(.233,-.99,.105),(.22,-.718,.096)],.024,'9f865f')
    return part.mesh('Landing',(0,6,0))
def marker():
    global part
    part=Part()
    post(0,0,.81,.128)
    return part.mesh('Post',(2,6,0))
def save_model(o,kind):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active=o
    o.select_set(True)
    pos=o.location.copy()
    o.location=(0,0,0)
    bpy.context.view_layer.update()
    dest=stage/kind/(o.name.lower()+'.glb')
    bpy.ops.export_scene.gltf(filepath=str(dest),export_format='GLB',use_selection=True,
        export_yup=True,export_vertex_color='ACTIVE',export_materials='EXPORT',
        export_animations=False,export_cameras=False,export_texcoords=False)
    o.location=pos
    bpy.context.view_layer.update()

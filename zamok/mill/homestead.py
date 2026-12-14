"""Вариант v04 из чистой копии v03. Два сруба, сени, зерно и выдача муки."""
import sys,hashlib,types,random,math
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
import yard as y
from mill_site import *
import numpy as np
assert path.stem=='Bedzin mill v04' and 'M04.Дом · бутовый цоколь' not in bpy.data.meshes
raw=(path.parent.parent/'Assets/build/srub_lib.py').read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='6369242a0cb78dbaf77b71902553f48f8cba395b'
sl=types.ModuleType('timber')
exec(compile(raw.decode('utf-8-sig'),'srub_lib.py','exec'),sl.__dict__)
sl.P.update(seg=.255,ring=14,bow=.022,knots=(1,3))
rng=random.Random(437)
U=rng.uniform
wood,end,roof,dark,stone,oak,hay,caulk,mem,iron,clay,rock,mortar,lime,red,trim,board=range(17)
materials=[bpy.data.materials['M01.'+m] for m in sl.MATS]+[
    y.material(k,c) for k,c in [('Глина',(.65,.48,.29)),('Окись',(.29,.057,.024)),
    ('Подзор',(.46,.29,.135)),('Дубовая клёпка',(.236,.114,.044))]]
layer=bpy.context.view_layer
hidden=layer.layer_collection.children[y.TAG].children['M03 • PCGEx · разметка']
hidden.hide_viewport=False
layer.update()
E={o['pcg_id']:o for o in s.objects if 'pcg_id' in o}
assert len(E)==113 and len(E['yard.clear'].data.splines[0].points)==23
frame=y.frame
inv=frame.inverted()
def pos(o):
    return inv@o.matrix_world.translation
def relocate(ob,p):
    m=ob.matrix_world.copy()
    m.translation=world(*p)
    ob.matrix_world=m
def curve(key,pts):
    o=E[key]
    sp=o.data.splines[0]
    if len(sp.points)!=len(pts):
        loop=sp.use_cyclic_u
        o.data.splines.remove(sp)
        sp=o.data.splines.new('POLY')
        sp.use_cyclic_u=loop
        sp.points.add(len(pts)-1)
    mat=o.matrix_world.inverted()@frame
    for v,p in zip(sp.points,pts):
        v.co=(*(mat@V(p)),1)
def poly(key):
    o=E[key]
    return [inv@o.matrix_world@v.co.to_3d() for v in o.data.splines[0].points]
def meshprops(ob):
    ob['srub_stone_val']=1.
    ob['srub_moss']=.72
class Detail:
    def __init__(self):
        self.acc=sl.Acc()
    def box(self,x,y,z,w,d,h,m=wood):
        sl.box(self.acc,(x,y,z),(w,d,h),rng,m)
    def rod(self,p,q,w,m=wood,depth=None):
        p,q=V(p),V(q)
        e=(q-p).normalized()
        side=V((0,1,0)) if abs(e.y)<.99 else V((1,0,0))
        v=(side-e*side.dot(e)).normalized()
        t=e.cross(v)
        d=depth or w
        vs=[k+i*v*w/2+j*t*d/2 for k in (p,q) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        faces=[(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
        self.acc.add(vs,faces,m,[(a,b) for a in (0,(q-p).length) for b in (0,w,w+d,2*w+d)],rng.random(),False)
    def plank(self,p,q,side,width,thick,mat=wood,out=None,rag=.019):
        axis=V(q)-V(p)
        sl.board(self.acc,p,axis[:],side,axis.length,width,thick,rng,mat,nseg=3,rag=rag,twist=.007,out=out)
    def log(self,p,q,r):
        delta=V(q)-V(p)
        sl.log(self.acc,p,delta[:],delta.length,r*U(.98,1.04),r*U(.96,1.03),rng,rough=.72)
    def base(self,x0,x1,y0,y1,bottom):
        k=len(self.acc.V)
        w,d=(x1-x0)/2,(y1-y0)/2
        sl.plinth_stones(self.acc,-w,w,-d,d,bottom,.01,.28,rng,'rubble')
        for v in self.acc.V[k:]:v+=np.array([(x1+x0)/2,(y1+y0)/2,0])
    def mesh(self,name,pivot=(0,0,0)):
        assert name not in bpy.data.meshes
        me=self.acc.mesh(name,0)
        me.transform(M.Translation(-V(pivot)))
        for m in materials:me.materials.append(m)
        return me
    def part(self,key,label,pivot=(0,0,0),motion='static'):
        uid=root['pcg_id']+'.'+key
        name='M04.'+label
        ob=bpy.data.objects.new(name,self.mesh(name,pivot))
        root.users_collection[0].objects.link(ob)
        ob.parent=root
        ob.location=V(pivot)-origin
        ob['pcg_id']=uid
        ob['pcg_kind']='part'
        ob['owner']=root['pcg_id']
        ob['motion']=motion
        meshprops(ob)
        return ob
def wall(b,x0,x1,y0,y1,h,n,windows,partition=None,sides=(),rear=(),cross=True):
    pitch=h/n
    r=pitch*.612
    for i in range(n):
        z=(i+.52)*pitch
        for yy in (y0,y1):
            if not cross and i==n-1:continue
            extra=min(.31,(n-i-1)*.178) if cross else .31
            start=x0-extra*U(.79,1.08)
            finish=x1+extra*U(.79,1.08)
            for x,w,l,t in windows if yy==y0 else rear:
                if z+r*.6>l and z-r*.6<t:
                    b.log((start,yy,z),(x-w/2,yy,z),r)
                    start=x+w/2
            b.log((start,yy,z),(finish,yy,z),r)
        for xx in (x0,x1):
            za=z+.42*pitch
            if cross and i==n-1:continue
            extra=.31 if cross else min(.31,max(-.19,(n-i-1)*.216-.19))
            split=[y0-extra,y1+extra]
            if partition:split.insert(1,partition)
            for j,k in zip(split,split[1:]):
                for edge,mid,width,lo,hi in sides:
                    if xx==edge and j<mid<k and za+r*.55>lo and za-r*.55<hi:
                        b.log((xx,j,za),(xx,mid-width/2,za),r)
                        j=mid+width/2
                b.log((xx,j,za),(xx,k,za),r)
        if partition:
            ext=min(.27,(n-i-1)*.18)
            b.log((x0-ext,partition,z),(x1+ext,partition,z),r)
    b.box((x0+x1)/2,(y0+y1)/2,-.08,x1-x0,y1-y0,.13,oak)
    for edge,mid,w,z,t in sides:
        side_window(b,edge,mid,w,z,t,math.pi/2 if edge==x1 else -math.pi/2)
    for x,w,z,t in rear:side_window(b,x,y1,w,z,t,math.pi)
def side_window(b,x,y,w,z,t,angle):
    first=len(b.acc.V)
    opening(b,0,0,z,w,t-z,'side',False)
    rot=np.asarray(M.Rotation(angle,3,'Z'))
    for verts in b.acc.V[first:]:
        verts[:]=verts@rot.T+np.array((x,y,0.))
def opening(b,x,y,z,w,h,tag,shutters=True):
    b.box(x,y+.045,z,w+.02,.08,h,dark)
    for sign in (-1,1):
        a=x+sign*(w/2+.033)
        b.box(a,y-.122,z-.1,.135,.18,h+.26,oak)
        if shutters:
            leaf=Detail()
            for j in range(3):
                u=a+sign*(.09+(j+.5)*w/6)
                leaf.plank((u,y-.232,z),(u,y-.232,z+h),(1,0,0),w/6-.008,.04,red,(0,-1,0))
            for l in (.14,h-.14):
                leaf.box(a+sign*(.09+w/4),y-.294,z+l,w*.51,.035,.057,trim)
            leaf.part(tag+str(sign),'Ставня '+tag+str(sign),(a+sign*.09,y-.25,z),'hinge_z')
    for l in (z-.105,z+h):
        b.box(x,y-.15,l,w+.44,.255,.118,trim)
    for k in (-.24,0,.24):
        b.box(x+w*k,y-.068,z,.046,.066,h,oak)
    b.box(x,y-.075,z+h*.54,w,.08,.048,oak)
def door(b,x,y,w,h,tag,z=0,double=False):
    for j in (-1,1):b.box(x+j*(w/2+.052),y-.09,z,.15,.22,h+.12,oak)
    b.box(x,y-.09,z+h,w+.4,.24,.185,oak)
    b.box(x,y-.025,z,w,.06,h,dark)
    for i in ([-1,1] if double else [-1]):
        width=w/2 if double else w
        hinge=x+i*w/2
        mid=hinge-i*width/2
        leaf=Detail()
        for j in range(5):
            u=mid+(j-2)*width/5
            leaf.plank((u,y-.115,z+.015),(u,y-.115,z+h-.012),(1,0,0),width/5-.004,.044,oak,(0,-1,0),.007)
        for k in (.19,h-.23):
            leaf.box(mid,y-.186,z+k,width-.025,.068,.106,wood)
            leaf.box(hinge-i*width*.239,y-.226,z+k+.012,width*.52,.034,.057,iron)
        leaf.rod((hinge-i*.075,y-.192,z+.3),(hinge-i*(width-.075),y-.192,z+h-.26),.072,wood)
        leaf.part(tag+str(i),'Полотно '+tag+str(i),(hinge,y-.137,z),'hinge_z')
def pitchroof(b,c,start,stop,half,h,rise,cross,material=roof,wall_ends=True,front=.52,back=.45,eaves=.52,shingles=True):
    # Координаты поперёк конька, вдоль и по высоте. У фронтонов свой рисунок обшивки.
    def xyz(t,l,z):return (c+t,l,z) if cross else (l,c+t,z)
    for l in ([start,stop] if wall_ends else []):
        if not cross and l==start and root['pcg_id']=='miller_home':continue
        n=math.ceil(half*2/.214)
        for k in range(n):
            t=half*(2*(k+.5)/n-1)
            ht=rise*(1-abs(t)/half)
            b.plank(xyz(t,l,h-.08),xyz(t,l,h+ht+.04),(1,0,0) if cross else (0,1,0),2*half/n+.018,.062,wood)
        b.rod(xyz(-half,l,h),xyz(half,l,h),.17,oak)
        b.rod(xyz(0,l,h),xyz(0,l,h+rise),.19,oak)
        for sign in (-1,1):
            b.rod(xyz(sign*(half-.13),l,h),xyz(0,l,h+rise-.09),.136,oak)
    L=start-front
    R=stop+back
    for sign in (-1,1):
        extent=half+eaves
        def p(t,l,k=0):return xyz(sign*t,l,h+rise*(1-t/half)+k)
        b.rod(p(extent-.12,L,-.028),p(extent-.12,R,-.028),.154,oak)
        joined=not cross and root['pcg_id']=='miller_home'
        for l in ([R] if joined else (L,R)):
            b.rod(p(0,l,.06),p(extent+.09,l,.06),.157,trim if material==roof else oak,.204)
        for t in np.linspace(.08,extent-.14,5):b.rod(p(t,L+.04,-.079),p(t,R-.04,-.079),.117,oak)
        for l in np.linspace(L+.1,R-.1,math.ceil((R-L)/.76)):
            b.rod(p(0,l,-.04),p(extent,l,-.04),.108,wood)
        axis=(0,1,0) if cross else (1,0,0)
        b.plank(p(0,(L+R)/2),p(extent,(L+R)/2),axis,R-L,.058,oak,(0,0,1),0)
        n=math.ceil(math.hypot(extent,extent*rise/half)/.354) if shingles else 2
        for j in range(n):
            t0=extent*j/n
            t1=extent*(j+1)/n
            N=math.ceil((R-L)/(.208 if shingles else .246))
            widths=np.array([U(.78,1.26) for _ in range(N)])
            edges=np.r_[L,L+(R-L)*np.cumsum(widths)/widths.sum()]
            for a0,a1 in zip(edges,edges[1:]):
                l=(a0+a1)*.5
                b.plank(p(max(0,t0-.038),l,.057),p(t1+.038,l,U(.076,.097)),axis,a1-a0+.004,.042,material,(0,0,1),.023)
    b.log(xyz(0,L+(.2 if joined else -.15),h+rise+.12),xyz(0,R+.15,h+rise+.12),.132)


def stair(b,x,y,width,dz,n):
    for i in range(n):
        yy=y-(i+.5)*.298
        b.box(x,yy,-(i+1)*dz/(n+1)-.113,width,.314,.115,wood)
    for sign in (-1,1):
        a=x+sign*(width/2-.155)
        b.rod((a,y,-.155),(a,y-.298*n,-dz-.09),.154,oak)
def start_module(uid,offset=(0,0,0)):
    global root,origin
    root=E[uid]
    origin=V(offset)
    for m in list(root.modifiers):
        if m.type=='BEVEL':root.modifiers.remove(m)
def replace_root(b,label):
    root.data=b.mesh('M04.'+label,origin)
    meshprops(root)
    layer.update()
def hall():
    # Ноль чертежа на уровне пола. Положение здания выведено из прежнего порога.
    start_module('miller_home',(0,-1.045,0))
    dx,dy=1.41,-3.425
    threshold=pos(E['miller_home.door'])
    base=y.Parts(0,0,0,-13)
    x,y0=base.xy(dx,dy)
    base.p=(threshold.x-x,threshold.y-y0,0)
    boxes=[(-5.52,-.72,-5.12,3.03),(.70,5.52,-2.52,3.03),(-.72,.70,-2.52,3.03),(-.52,2.68,-3.425,-2.52)]
    levels=[y.ground(*base.xy(i,j)) for x1,x2,y1,y2 in boxes for i in np.linspace(x1,x2,9) for j in np.linspace(y1,y2,11)]
    floor=max(levels)+.23
    base.p=(*base.p[:2],floor)
    def pt(x,y):return (*base.xy(x,y),floor)
    old=poly('walk.miller_home')
    relocate(root,pt(*origin[:2]))
    layer.update()
    relocate(E['miller_home.door'],pt(dx,dy))
    layer.update()
    old[-1]=V(pt(dx,dy))
    curve('walk.miller_home',old)
    assert (pos(E['miller_home.door'])-threshold).xy.length<.0004
    outline=[(-6.34,-5.98),(0,-5.98),(0,-5.04),(3.25,-5.04),(3.25,-3.32),(6.34,-3.32),(6.34,3.85),(-6.34,3.85)]
    curve('miller_home.pad',y.follow([base.xy(*p) for p in outline]))
    root['size_m']=[11.04,8.15,6.42]
    root['Пятно, м']=[11.04,8.15]
    root['area_m2']=sum((b-a)*(d-c) for a,b,c,d in boxes)
    root['wall_m']=3.58
    root['rise_m']=2.84
    root['door_width_m']=1.14
    E['miller_home.door']['width_m']=1.14
    print('HALL',root['area_m2'],min(levels),max(levels),floor,base.p,flush=True)
    b=Detail()
    b.base(-5.52,-.72,-5.12,3.03,min(levels)-floor-.2)
    b.base(-.63,5.52,-2.52,3.03,min(levels)-floor-.2)
    b.base(-.5,2.68,-3.44,-2.61,min(levels)-floor-.18)
    replace_root(b,'Дом · бутовый цоколь')
    b=Detail()
    windows=[(-4.175,.795,.94,1.98),(-2.065,.795,.94,1.98)]
    wall(b,*boxes[0],3.58,16,windows,-.69,
         sides=[(-5.52,-3.04,.83,1.12,2.01),(-5.52,1.23,.86,1.12,2.01)],
         rear=[(-3.12,.84,1.12,2.01)])
    for j,(x,w,z,t) in enumerate(windows):opening(b,x,-5.12,z,w,t-z,'hall'+str(j))
    # Карниз на выпусках балок и узкий проём у чердака.
    for x in np.linspace(-5.42,-.8,7):
        b.box(x,-5.33,3.28,.162,.73,.208,oak)
    b.box(-3.12,-5.58,3.42,4.77,.22,.151,trim)
    b.box(-3.12,-5.68,3.326,4.65,.086,.099,red)
    for x in (-5.29,-.95):
        b.rod((x,-5.25,2.65),(x,-5.62,3.36),.128,oak)
    b.part('cross_log','Поперечный сруб',(-3.12,-1.045,0))
    b=Detail()
    pitchroof(b,-3.12,-5.12,3.03,2.4,3.58,2.84,True,front=.85)
    opening(b,-3.12,-5.24,4.027,.69,.8,'attic',False)
    for i in range(4):b.box(-3.12,-5.38,4.04+i*.193,.7,.095,.073,oak)
    b.part('cross_roof','Крыша поперечной избы',(-3.12,-1.045,3.58))
    b=Detail()
    wall(b,*boxes[1],2.96,13,[(4.07,1.03,.96,1.99)],
         sides=[(5.52,-.65,.78,1.18,2.035),(5.52,1.22,.78,1.18,2.035)],
         rear=[(3.41,.84,1.18,2.035)],cross=False)
    opening(b,4.07,-2.52,.96,1.03,1.03,'inner')
    b.part('long_log','Дворовый сруб',(3.11,.255,0))
    b=Detail()
    pitchroof(b,.255,-.72,5.52,2.775,2.96,2.54,False,front=1.91)
    # Печная труба со стороны жилого сруба.
    b.box(2.07,.86,2.7,.58,.705,3.897,lime)
    b.box(2.07,.86,6.4,.74,.85,.138,stone)
    b.box(2.07,.86,6.59,.41,.5,.04,dark)
    b.part('long_roof','Крыша дворовой избы',(2.4,.255,2.96))
    b=Detail()
    for x in (-.58,.53):b.box(x,.25,.02,.155,5.48,2.84,oak)
    b.box(-.02,2.97,0,1.47,.16,2.98,wood)
    b.box(1.075,-2.94,-.06,3.21,.99,.1,wood)
    for x in (-.49,2.64):
        b.box(x,-2.92,.025,.146,1.03,2.47,wood)
        b.box(x,-3.42,0,.19,.19,2.57,oak)
    for j in range(19):
        x=-.417+.166*j
        if abs(x-dx)>.63:b.plank((x,-3.42,0),(x,-3.42,2.53),(1,0,0),.167,.05,wood,(0,-1,0))
    door(b,dx,dy,1.14,2.03,'entry')
    for x in (-.49,2.63):
        b.box(x,-4.05,-.75,.305,.315,.79,stone)
        b.box(x,-4.05,0,.176,.178,2.41,oak)
        b.box(x,-4.05,1.79,.215,.218,.14,trim)
        b.rod((x,-4.05,1.68),(x+math.copysign(.48,1-x),-4.05,2.24),.135,oak)
    b.box(1.058,-4.03,2.211,3.45,.215,.2,trim)
    b.box(1.075,-3.815,-.17,3.4,.846,.19,oak)
    for j in range(17):
        x=-.535+j*.201
        b.plank((x,-2.61,2.721),(x,-4.54,2.28),(1,0,0),.209,.067,roof,(0,0,1))
    b.box(.017,-4.108,.782,1.06,.113,.1,trim)
    for j in range(5):b.box(-.414+.199*j,-4.108,.02,.075,.09,.78,wood)
    stair(b,dx,-4.24,1.52,floor-y.ground(*base.xy(dx,-5.04)),3)
    b.part('porch','Сени и крыльцо',(1.06,-3.42,0))
    relocate(E['prop.barrel'],y.at(base.xy(-1.65,-5.72)))
def platform(b,w,d,grain):
    depth=1.12
    b.box(0,-d/2-depth/2,-.18,w-.66,depth,.16,oak)
    for x in (-(w-.98)/2,(w-.98)/2,-.98,.98):b.box(x,-d/2-.89,-1,.19,.19,1,oak)
    for j in range(6):
        yy=-d/2-.095-j*.186
        b.plank((-w/2+.33,yy,-.024),(w/2-.33,yy,-.024),(0,1,0),.184,.054,wood,(0,0,1))
    stair(b,0,-d/2-depth,1.94,.706 if grain else .49,4 if grain else 3)
def stores():
    start_module('grain_store')
    b=Detail()
    for x in (-2.98,0,2.98):
        for yy in (-2.14,0,2.14):
            b.box(x,yy,-1.02,.413,.415,.716,stone)
            b.box(x,yy,-.34,.752,.73,.153,rock)
    b.box(0,0,-.214,6.6,4.94,.195,oak)
    platform(b,6.5,4.85,True)
    wall(b,-3.25,3.25,-2.425,2.425,3.19,14,[(0,1.68,0,2.08)])
    for x in (-2.12,2.12):
        opening(b,x,-2.625,2.13,.91,.422,'vent',False)
    door(b,0,-2.48,1.68,2.1,'grain',double=True)
    replace_root(b,'Зерновой амбар на столбах')
    root['wall_m']=3.19;root['rise_m']=2.93;root['size_m']=[6.5,4.85,6.12]
    b=Detail()
    pitchroof(b,0,-2.425,2.425,3.25,3.19,2.93,True,wood,front=.91,shingles=False)
    door(b,0,-2.566,1.246,1.49,'loft',z=3.31,double=True)
    b.box(0,-2.68,3.21,1.88,.715,.15,trim)
    b.box(0,-2.8,5.099,.19,2.65,.204,oak)
    b.rod((0,-2.54,5.76),(0,-3.76,5.212),.116,oak)
    b.box(0,-3.94,4.89,.18,.112,.22,iron)
    b.part('loft','Зерно · погрузочный фронтон',(0,0,3.19))
    start_module('flour_store')
    b=Detail()
    b.base(-2.8,2.8,-2.18,2.18,-.82)
    platform(b,5.6,4.36,False)
    b.box(0,0,.02,5.55,4.28,2.7,lime)
    for x in (-2.77,2.77):
        for yy in (-2.14,0,2.14):b.box(x,yy,0,.188,.18,2.81,oak)
        for sign in (-1,1):
            b.rod((x,.06*sign,.28),(x,sign*2,2.25),.141,oak)
        for h in (.06,2.54):b.box(x,0,h,.195,4.36,.196,oak)
    for yy in (-2.17,2.17):
        for x in (-.952,.952):b.box(x,yy,.02,.168,.188,2.75,oak)
        for z in (.03,2.49):b.box(0,yy,z,5.71,.19,.21,oak)
    for x in (-1.84,1.84):
        opening(b,x,-2.15,1.12,.865,.62,'air',False)
        for j in range(3):b.box(x,-2.31,1.16+j*.209,.88,.12,.08,oak)
    door(b,0,-2.21,1.68,1.98,'flour',double=True)
    replace_root(b,'Мучной склад · каркас')
    root['wall_m']=2.81;root['rise_m']=1.84;root['size_m']=[5.6,4.36,4.65]
    b=Detail()
    pitchroof(b,0,-2.8,2.8,2.18,2.81,1.84,False,eaves=.32)
    for sign in (-1,1):
        x=sign*2.235
        b.box(x,-3.046,.03,.146,.146,2.06,oak)
        b.rod((x,-3.04,1.51),(x-sign*.54,-3.04,2.035),.108,wood)
        b.box(x,-2.58,.764,.117,.94,.096,oak)
    b.box(0,-3.03,2.005,5.18,.175,.16,oak)
    for j in range(26):
        x=(j-12.5)*.21
        b.plank((x,-2.17,2.543),(x,-3.44,2.028),(1,0,0),.212,.077,roof,(0,0,1))
    b.part('canopy','Мука · крытая выдача',(0,-2.18,2.54))


def garden():
    def fence(key,points):
        ob=E[key]
        pts=y.follow(points)
        relocate(ob,pts[0])
        layer.update()
        curve(key+'.axis',pts)
        b=Detail()
        last=None
        for p,q in zip(points,points[1:]):
            n=math.ceil(math.dist(p,q)/2.12)
            for i in range(n+1):
                if i==0 and last is not None:continue
                xx,yy=[p[k]+(q[k]-p[k])*i/n for k in (0,1)]
                v=V(y.at((xx,yy)))-V(pts[0])
                b.box(v.x,v.y,v.z-.185,.127,.13,1.31,oak)
                if last is not None:
                    for h in (.442,.92):
                        b.rod(last+h*Z,v+h*Z,.086,wood)
                last=v
        ob.data=b.mesh('M04.'+key)
        meshprops(ob)
    fence('garden_west',[(-10.22,21.7),(-12.9,21.1),(-20.9,21.56),(-27.48,23.14),(-27.32,31.9),(-21.8,34.06)])
    fence('garden_east',[(-2.41,26.8),(.2,28.2),(.07,32.7),(-11.92,33.66),(-20.67,34.08)])
    fence('garden_divider',[(-22.85,22.07),(-22.77,27.59)])
    b=y.Parts()
    for i in (-1,0,1):
        for j in (-1,1):
            x0,y0=-25.06+i*1.21,26.97+j*1.451
            b.box(x0,y0,y.ground(x0,y0)-.12,.87,2.29,.245,11)
    old=s.objects['M03.Грядки · ориентир']
    y.mats=list(old.data.materials)
    new=b.finish('Грядки v04',old.users_collection[0])
    old.data=new.data
    bpy.data.objects.remove(new,do_unlink=True)
    curve('garden',y.follow([(-27.15,23.9),(-22.96,23.9),(-22.96,30.05),(-27.15,30.05)]))
    pts=poly('yard.boundary')
    curve('yard.boundary',[y.at((-28.08,22.66))]+pts[1:-1]+y.follow([(-20.65,34.96),(-28.14,32.65)]))
def views():
    for key,eye,aim,lens in [('hall',(-8.72,10.22,8.35),(-16.1,26.59,5.63),36),
             ('stores',(-2.1,10.53,7.36),(10.2,21.55,4.16),24.5),
             ('front',(-11.7,-24.25,48),(-5.4,15,3.8),39)]:
        cam=camera('M01.'+key,eye,aim,lens)
        bpy.data.collections[y.TAG].objects.link(cam)
        s.collection.objects.unlink(cam)
    s.camera=s.objects['M01.hall']
    s.render.filepath='//Mill-v04/'
    for area in (ar for screen in bpy.data.screens for ar in screen.areas if ar.type=='VIEW_3D'):
        area.spaces.active.camera=s.camera
        rv=area.spaces.active.region_3d
        rv.view_rotation=s.objects['M01.front'].rotation_euler.to_quaternion()
        rv.view_location=world(-5.4,15,3.8)
        rv.view_distance=49
        rv.view_perspective='PERSP'
s.frame_set(1)
hall()
stores()
garden()
views()
layer.update()
for key in ('miller_home','grain_store','flour_store'):
    print(key,pos(E[key]),pos(E[key+'.door']),flush=True)
hidden.hide_viewport=True
layer.update()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)

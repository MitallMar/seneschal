"""Сборка только в новой копии. Запуск и проверка описаны в README."""
import sys, random, hashlib, types
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
from math import sin,cos,pi,tau
import numpy as np
assert (daylight or path.name=='Bedzin mill v01.blend') and 'M01.water' not in s.objects
source=path.parent.parent/'Assets/build/srub_lib.py'
raw=source.read_bytes()
assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()=='6369242a0cb78dbaf77b71902553f48f8cba395b'
sl=types.ModuleType('mill_srub')
# Отдельные имена даже внутри копии, включая старые материалы посада.
src=raw.decode('utf-8-sig')
exec(compile(src,str(source),'exec'),sl.__dict__)
for key in sl.MATS:
    src=src.replace("'"+key+"'","'M01."+key+"'")
if daylight:
    import mill_windows
    src=mill_windows.adapt(src)
exec(compile(src,str(source),'exec'),sl.__dict__)
sl.COLL='M01 • Мельница'
sl.materials()
coll=sl._coll()
def group(name):
    g=bpy.data.collections.new('M01 • '+name)
    coll.children.link(g)
    return g
mechanism=group('Вращение')
buildings=group('Конструкции')
stream=group('Русло')
plants=group('Берег')
rng=random.Random(1412)
u=rng.uniform
A=V((1,0,0)); B=V((0,1,0))
H=2.02
F=2.42
# Разрыв забутовки и подрезка отдельных камней у сквозного гнезда под вал.
base=sl.plinth_stones
def plinth(acc,x0,x1,y0,y1,zb,zt,th,rand,kind):
    start=len(acc.V)
    base(acc,x0,x1,y0,y1,zb,zt,th,rand,kind)
    for i,v in enumerate(acc.V[start:]):
        if abs(v[:,1].mean()-y1)>.38:continue
        if i==1:
            edge=v[:,0].max()
            v[v[:,0]>0,0]=.99
            sl.box(acc,((edge+1.71)/2,y1,zb),(edge-1.71,.27,zt-zb-.01),rand,sl.W_MORTAR)
            sl.box(acc,(1.35,y1,zb),(.73,.27,1.66-zb),rand,sl.W_MORTAR)
            continue
        if v[:,2].max()>1.62 and min(v[:,0])<1.71 and max(v[:,0])>.99:
            if v[:,2].mean()<1.66:v[:,2]=np.minimum(v[:,2],1.66)
            elif v[:,0].mean()<1.35:v[:,0]=np.minimum(v[:,0],.99+.08*(v[:,0]-.99))
            else:v[:,0]=np.maximum(v[:,0],1.71+.08*(v[:,0]-1.71))
sl.plinth_stones=plinth
def make_house():
    return sl.house('M01.House',world(1.35,6.35,0),a+pi,seed=17,W=7.4,D=6.2,courses=14,
    windows_front=((-2.22,.72,1.03,.78),(-.32,.68,1.03,.68),(2.12,.62,1.05,.57)),
    windows_side=((1.48,.65,1.05,.72),),door=(-.58,1.14,1.9),door_side=-1,
    roof='dranka',gable='boards',smoke=None,canopy=False,steps=None,
    ground=(F-.42,-.45),plinth='rubble',ridge_cross=True,settle=.025)
if daylight:
    mill_windows.prepare(sl,make_house)
house=make_house()
print('HOUSE',len(house.data.vertices),flush=True)
wood,end,roof,dark,stone,oak,hay,caulk,mem,iron,clay,rock,mortar=range(13)
def simple(name,col,rough=.7,metal=0):
    m=bpy.data.materials.new('M01.'+name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=(*col,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    m.diffuse_color=(*col,1)
    sl.MATS.append(m.name)
    return len(sl.MATS)-1
grit=simple('Песчаник',(.36,.305,.236),.88)
flax=simple('Холст',(.50,.37,.19))
foam=simple('Пена',(.67,.78,.72),.24)
red=simple('Сурик',(.29,.048,.014))
brass=simple('Ковка',(.15,.115,.07),.36,.62)
class Batch:
    def __init__(self):
        self.acc=sl.Acc()
    def part(self,v,f,m,uv,smooth=False):
        self.acc.add(v,f,m,uv,rng.random(),smooth)
    def finish(self,name,col=buildings,origin=(0,0,0),bevel=.009):
        me=self.acc.mesh('M01.'+name,0)
        for k in sl.MATS:me.materials.append(bpy.data.materials[k])
        me.transform(M.Translation(-V(origin)))
        ob=bpy.data.objects.new(me.name,me)
        col.objects.link(ob)
        ob.location=world(*origin)
        ob.rotation_euler.z=a
        ob['srub_stone_val']=1.
        ob['srub_moss']=.85
        if bevel:
            mod=ob.modifiers.new('Стёсанные рёбра','BEVEL')
            mod.width=bevel
            mod.segments=2
            mod.harden_normals=True
            mod.use_clamp_overlap=False
            mod.angle_limit=.6
        return ob
    def beam(self,p,q,w,d=None,m=wood,side=B):
        p,q=V(p),V(q)
        e=(q-p).normalized()
        if abs(e.dot(side))>.999:side=A
        b=(side-e*side.dot(e)).normalized()
        c=e.cross(b)
        d=d or w
        v=[t+b*i*w/2+c*j*d/2 for t in (p,q) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
        f=[(3,2,1,0),(4,5,6,7)]+[(k,(k+1)%4,(k+1)%4+4,k+4) for k in range(4)]
        self.part(v,f,[end if m in (wood,oak,roof) else m]*2+[m]*4,[(x,y) for x in (0,(q-p).length) for y in (0,w,w+d,2*w+d)])
    def split(self,p,q,w,d,m=oak,side=B):
        # Пласть и выпуклая обзольная сторона. Отдельное зерно для каждой заготовки.
        rand=random.Random(len(self.acc.V)*199+63).uniform
        p,q=V(p),V(q)
        e=(q-p).normalized()
        if abs(e.dot(side))>.999:side=A
        b=(side-e*side.dot(e)).normalized()
        c=e.cross(b)
        length=(q-p).length
        bow=rand(-.011,.011)*length
        twist=rand(-.084,.084)
        n=max(7,int(6*length))
        profile=[(-.51,-.47),(.47,-.5),(.52,.09),(.389,.368),(.147,.558),(-.21,.503),(-.421,.36),(-.499,.138)]
        vs=[];uv=[];fs=[];ms=[]
        for i in range(n+1):
            t=i/n
            center=p.lerp(q,t)+c*(bow*sin(t*pi)+rand(-.004,.004))
            for j,(xx,yy) in enumerate(profile):
                v=xx*w*(1.09-.172*t+rand(-.055,.055))
                h=yy*d*(1.08-.13*t+rand(-.08,.08))+v*twist*t
                vs.append(center+b*v+c*h+e*(rand(-.019,.019) if i in (0,n) else 0))
                uv.append((length*t,j*(w+d)/4))
                if i:
                    k=8*i+j
                    l=8*i+(j+1)%8
                    fs.append((k-8,l-8,l,k))
                    ms.append(m if j in (0,1,7) else roof)
        self.part(vs,fs+[tuple(range(8)),tuple(range(8*n,8*n+8))],ms+[end,end],uv)
    def cyl(self,p,q,r,m=oak,n=16,r2=None):
        p,q=V(p),V(q)
        e=(q-p).normalized()
        b=e.orthogonal().normalized()
        c=e.cross(b)
        vs=[t+R*(cos(i*tau/n)*b+sin(i*tau/n)*c) for t,R in ((p,r),(q,r2 or r)) for i in range(n)]
        f=[tuple(range(n)),tuple(range(n,2*n))]+[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        self.part(vs,f,[end if m in (wood,oak) else m]*2+[m]*n,[(x,i*tau*r/n) for x in (0,(q-p).length) for i in range(n)])
def radial(t):return A*sin(t)+Z*cos(t)
def ring(b,y,r,w,d,count,m,phase=0):
    for i in range(count):
        v=[]
        for t in (phase+tau*i/count,phase+tau*(i+1)/count):
            for h,j in ((-1,-1),(1,-1),(1,1),(-1,1)):
                v.append(B*(y+j*d/2)+Z*H+radial(t)*(r+h*w/2))
        b.part(v,[(3,2,1,0),(4,5,6,7)]+[(k,(k+1)%4,(k+1)%4+4,k+4) for k in range(4)],m,
               [(x,t) for x in (0,tau*r/count) for t in (0,w,w+d,2*w+d)])
def animate(ob,axis,ratio):
    rest=ob.rotation_euler[axis]
    for frame,angle in ((1,rest),(241,rest-tau*ratio)):
        ob.rotation_euler[axis]=angle
        ob.keyframe_insert(data_path='rotation_euler',index=axis,frame=frame)
    act=ob.animation_data.action
    for fc in act.layers[0].strips[0].channelbag(act.slots[0]).fcurves:
        for k in fc.keyframe_points:k.interpolation='LINEAR'
        fc.modifiers.new('CYCLES')
    ob.rotation_euler[axis]=rest
b=Batch()
C=Z*H
def shaft(y0,y1,r,m=oak,n=24):b.cyl(C+B*y0,C+B*y1,r,m,n)
shaft(-1.53,4.87,.154,oak,32)
shaft(-.83,.83,.337,wood,12)
for side in (-1,1):
    y=side*.57
    shaft(side*.73,side*.81,.356,iron)
    shaft(side*.34,side*.41,.35,iron)
    ring(b,y,1.82,.235,.133,24,wood)
    ring(b,y-side*.096,1.807,.19,.075,24,oak,pi/24)
    ring(b,y+side*.073,1.842,.052,.022,24,iron)
    for i in range(12):
        t=tau*i/12
        r=radial(t)
        b.beam(C+B*y+r*.245,C+B*y+r*1.94,.165,.141,oak)
        b.beam(C+B*y+r*.59,C+B*y+radial(t+pi/6)*.59,.138,.115,wood)
        for z in (.45,1.61,1.84):
            p=C+B*(y+side*.076)+r*z
            b.cyl(p,p+B*side*.043,.042,iron,8)
    for i in range(24):
        t=tau*(i+.5)/24
        r=radial(t)
        p=C+B*y+r*1.835
        b.beam(p-r*.195,p+r*.335,.09,.102,oak)
        b.cyl(p+B*side*.069,p+B*side*.118,.034,brass,8)
for i in range(24):
    t=tau*(i+.5)/24
    r=radial(t)
    for j in (0,1):
        p=C+r*(1.909+j*.154)
        b.beam(p,p+r*.151,1.36,.065,wood if j==0 else oak)
shaft(-1.545,-1.47,.182,iron)
shaft(-1.58,-1.54,.114,wood,12)
# Палечное колесо и вертикальная цевочная шестерня.
shaft(4.01,4.30,.26)
ring(b,4.14,.86,.19,.16,32,oak)
for i in range(8):b.beam(C+B*4.14,C+B*4.14+radial(tau*i/8)*.89,.137,.112)
for i in range(32):
    p=C+radial(tau*i/32)*.88
    b.cyl(p+B*4.19,p+B*4.416,.036,wood,12)
wheel=b.finish('Wheel',mechanism,C,.006)
animate(wheel,1,1)
b=Batch()
L=B*4.62
b.cyl(L+Z*2.546,L+Z*3.79,.059,iron)
for z in (2.68,3.12):b.cyl(L+Z*(z-.042),L+Z*(z+.042),.279,oak,32)
for i in range(8):
    t=tau*(i+.5)/8
    p=L+.22*(sin(t)*A-cos(t)*B)
    b.cyl(p+Z*2.68,p+Z*3.12,.034,wood)
b.cyl(L+Z*3.49,L+Z*3.74,.645,grit,48)
b.cyl(L+Z*3.73,L+Z*3.77,.16,iron)
runner=b.finish('Runner',mechanism,L,.004)
animate(runner,2,4)
s.frame_start=1
s.frame_end=240
s.render.fps=24
s.frame_set(1)

b=Batch()
def pile(x,y,h,r=.118):
    z=hit(x,y)-.42
    b.cyl((x,y,z),(x,y,h),r*1.12,oak,11,r)
    b.cyl((x,y,h-.125),(x,y,h-.062),r+.011,iron,14)
def bearing(y):
    # Вкладыш с непрерывным отверстием, радиальный зазор 12 мм.
    ring(b,y,.218,.10,.269,32,brass)
    for sign in (-1,1):
        x=sign*.31
        b.beam((x,y,H-.27),(x,y,H+.26),.296,.116,wood)
        b.cyl((x,y,H+.25),(x,y,H+.39),.035,iron,8)
    for z in (H-.32,H+.32):b.beam((-.46,y,z),(.46,y,z),.32,.132,oak)
for y in (-1.19,1.34):
    for x in (-.58,.58):
        pile(x,y,H-.39,.14)
        b.beam((x*2.7,y,.135),(x,y,H-.55),.18,.164,oak)
        pile(x*2.7,y,.32,.115)
        b.cyl((x,y-.191,H-.47),(x,y+.196,H-.47),.049,iron,10)
    b.beam((-.91,y,H-.485),(.91,y,H-.485),.326,.238,wood)
    b.beam((-1.87,y,.255),(1.87,y,.255),.213,.21,oak)
    bearing(y)
for x in (-.328,.328):b.beam((x,3.25,1.61),(x,3.25,2.38),.53,.152,oak)
for z in (1.72,2.313):b.beam((-.41,3.25,z),(.41,3.25,z),.54,.142,wood)
bearing(3.25)
# Подшипник за палечным колесом.
bearing(4.79)
for x in (-.33,.33):pile(x,4.79,H-.38,.11)
b.finish('Bents')
b=Batch()
for side in (-1,1):
    y=side*.959
    pathxy=[(-9,side*1.98+.26),(-6,side*1.44+.16),(-3.45,y),(2.3,y),(5.5,side*1.46-.18)]
    for (x0,y0),(x1,y1) in zip(pathxy,pathxy[1:]):
        for j in range(5):
            k=.284-.189*j
            b.split((x0,y0,k-x0*.026),(x1,y1,k-x1*.026),.204,.139,oak if j else wood,Z*side)
        for t in (0,.5):
            x=x0+(x1-x0)*t
            pile(x,y0+(y1-y0)*t+side*.117,.48-x*.026,.089)
    pile(5.5,pathxy[-1][1],.338,.089)
    b.beam((-3.44,y,-.4),(-3.44,y,2.03),.203,.22,oak)
    b.beam((-4.72,y,.28),(-3.44,y,1.36),.138,.127)
    for i in range(5):b.beam((-3.49,y,.62+.182*i),(-3.49,-y,.62+.182*i),.087,.176,oak) if side==1 else None
    b.beam((-3.56,y*.72,.54),(-3.56,y*.72,1.47),.113,.09,wood)
    b.cyl((-3.55,y*.54,1.28),(-3.45,y*.54,1.68),.023,caulk)
b.split((-3.44,1.29,1.97),(-3.44,-1.21,1.97),.224,.194,wood)
b.cyl((-3.44,-1.35,1.661),(-3.44,1.13,1.661),.102,oak)
b.beam((-3.85,-1.29,1.661),(-3.03,-1.29,1.661),.07,.08)
b.cyl((-3.82,-1.55,1.661),(-3.82,-1.24,1.661),.043,oak)
b.finish('Headgate')
b=Batch()
for i in range(29):
    x=-2.15+i*.25
    b.beam((x,5.07 if abs(x)<1.02 else 3.31,F-.066),(x,9.34,F-.066),.245,.099,oak)
for x in (-.53,.53):
    b.beam((x,4.84,F-.11),(x,4.84,3.29),.14,.143)
    b.beam((x,4.04,3.24),(x,5.25,3.24),.186,.145)
for i in range(28):
    t=tau*i/28
    p=L+.378*(A*sin(t)+B*cos(t))
    b.beam(p+3.31*Z,p+3.475*Z,.595,.098,grit,A*sin(t)+B*cos(t))
b.beam((-.83,4.61,2.495),(.83,4.61,2.495),.27,.09)
for x in (-.77,.77):pile(x,4.61,2.455,.12)
b.finish('Floor')

# Мучной амбар над рабочей площадкой. Вынос на консолях.
lime=simple('Известь',(.64,.49,.30))
def mottled(index,scale,low,high,strength=.34):
    tree=bpy.data.materials[sl.MATS[index]].node_tree
    n=tree.nodes.new
    link=tree.links.new
    bs=tree.nodes.get('Principled BSDF')
    tex=n('ShaderNodeTexNoise')
    tex.inputs['Scale'].default_value=scale
    tex.inputs['Detail'].default_value=6
    link(n('ShaderNodeTexCoord').outputs['Object'],tex.inputs[0])
    ramp=n('ShaderNodeValToRGB')
    for el,v,col in zip(ramp.color_ramp.elements,(.3,.7),(low,high)):
        el.position=v
        el.color=(*col,1)
    link(tex.outputs[0],ramp.inputs[0])
    link(ramp.outputs[0],bs.inputs['Base Color'])
    bump=n('ShaderNodeBump')
    bump.inputs['Strength'].default_value=strength
    bump.inputs['Distance'].default_value=.029
    link(tex.outputs[0],bump.inputs['Height'])
    link(bump.outputs[0],bs.inputs['Normal'])
mottled(grit,17,(.155,.134,.111),(.42,.371,.305),.53)
mottled(lime,3,(.31,.225,.124),(.84,.72,.52))
mottled(red,6,(.09,.025,.013),(.42,.095,.023))
mottled(flax,26,(.26,.157,.075),(.58,.42,.202))
b=Batch()
cx=2.62
def panel(pts,m):
    b.part(pts,[list(range(len(pts)))],m,[(v[0],v[2]) for v in pts])
def shingles(x0,x1,y0,y1,z0,z1,spacing):
    count=round(math.hypot(x1-x0,z1-z0)/spacing)
    for i in range(count):
        t=i/count
        t1=min(1.02,t+1.38/count)
        y=y0
        while y<y1-.012:
            w=min(u(.13,.235),y1-y)
            b.beam((x0+(x1-x0)*t+u(-.025,.025),y+w/2,z0+(z1-z0)*t+.025+u(-.01,.01)),
                   (x0+(x1-x0)*t1,y+w/2,z0+(z1-z0)*t1),w-.003,.039,roof)
            y+=w
for i in range(19):
    x=cx+(i-9)*.177
    b.beam((x,1.075,4.76),(x,3.34,4.76),.171,.076,oak)
for x in (1.09,2.09,3.15,4.15):
    b.beam((x,.97,4.62),(x,3.42,4.62),.191,.213)
    b.split((x,3.28,3.82),(x,1.34,4.59),.186,.205,oak,A)
    b.cyl((x,.941,4.62),(x,1.06,4.62),.057,iron,9)
for sign in (-1,1):
    x=cx+sign*1.52
    b.beam((x,1.16,5.63),(x,3.39,5.63),1.72,.126,lime,Z)
    for z in (4.87,6.42):b.beam((x,1.04,z),(x,3.3,z),.185,.169,oak)
    b.beam((x,1.2,4.89),(x,3.23,6.44),.17,.145,oak,A)
    b.beam((x,2.38,4.86),(x,2.38,6.46),.18,.16,oak)
    b.beam((cx,1.19,7.99),(x+sign*.44,1.19,6.15),.17,.177,wood)
    b.beam((cx,.63,8.07),(x+sign*.51,.63,6.14),.125,.161,oak)
    for j in range(4):
        y=.86+j*.81
        b.beam((cx,y,7.995),(x+sign*.48,y,6.125),.139,.175,wood)
    shingles(x+sign*.50,cx,.59,3.42,6.24,8.15,.202)
    panel([(x,1.22,4.85),(x,1.22,6.44),(cx+sign*.634,1.22,6.44),(cx+sign*.634,1.22,4.85)],lime)
    for p in (x,cx+sign*.682):
        b.beam((p,1.149,4.81),(p,1.149,6.47),.203,.163,oak)
    b.beam((x,1.152,4.89),(cx+sign*.69,1.152,6.414),.156,.128,oak)
    b.beam((cx+sign*.08,1.11,6.47),(cx+sign*.77,1.11,7.15),.154,.128,oak)
    for i in range(4):
        xx=cx+sign*(.08+i*.144)
        b.beam((xx,1.162,4.89),(xx,1.162,6.39),.072,.139,red)
    for z in (5.06,6.21):
        b.beam((cx+sign*.576,1.099,z),(cx+sign*.178,1.099,z),.052,.07,iron)
        b.cyl((cx+sign*.18,1.054,z),(cx+sign*.18,1.101,z),.054,brass,10)

panel([(cx-1.6,1.21,6.42),(cx+1.6,1.21,6.42),(cx,1.21,7.991)],lime)
b.beam((cx,1.11,6.43),(cx,1.11,8),.19,.166,oak)
for z in (4.845,6.46):b.beam((.88,1.13,z),(4.36,1.13,z),.186,.153,oak)
b.cyl((cx,.48,8.16),(cx,3.54,8.16),.117,oak,10)
b.beam((cx,-.46,7.152),(cx,3.44,7.152),.211,.203,wood)
b.beam((cx,1.08,6.49),(cx,.12,7.125),.146,.149,oak)
for side in (-1,1):
    x=cx+side*.112
    b.beam((x,-.285,7.19),(x,-.285,6.81),.089,.065,iron)
b.cyl((cx-.092,-.286,6.84),(cx+.092,-.286,6.84),.153,oak)
b.cyl((cx-.167,-.286,6.84),(cx+.167,-.286,6.84),.041,iron)
b.cyl((cx,-.418,6.84),(cx,-.418,3.12),.022,flax,10)
b.cyl((cx,-.154,6.84),(cx,.994,4.91),.018,caulk,10)
def sack(x,y,z):
    rings=[(.0,.13),(.035,.22),(.19,.254),(.41,.241),(.57,.192),(.694,.068),(.728,.071),(.793,.116)]
    pts=[];faces=[]
    for j,(h,r) in enumerate(rings):
        for i in range(24):
            t=tau*i/24
            q=r*(1+.051*cos(8*t)+.07*sin(3*t+h*6))
            pts.append((x+q*cos(t),y+.86*q*sin(t),z+h+u(-.011,.011)))
            k=len(pts)-1
            if j:
                l=k+1 if i<23 else k-23
                faces.append((k-24,l-24,l,k))
    faces.append(tuple(range(24)))
    b.part(pts,faces,flax,[(0,0)]*len(pts),True)
    b.cyl((x,y,z+.681),(x,y,z+.726),.081,caulk)
sack(cx,-.418,2.43)
b.finish('Hoist',bevel=.004)
# Приёмная галерея, лестница на берег, двухслойный навес.
b=Batch()
for x in (5.34,7.38):
    for y in (2.03,4.91,7.95):
        pile(x,y,4.59 if x>6 else 5.19,.122)
        b.beam((x,y,3.64),(x+(-.74 if x>6 else .74),y,4.429),.129,.144,oak)
    b.beam((x,1.69,2.226),(x,8.14,2.226),.18,.193,oak)
    z=4.46 if x>6 else 5.17
    b.beam((x,1.55,z),(x,8.44,z),.17,.19,wood)
for j in range(32):
    y=1.782+j*.197
    b.split((5.15,y,2.348),(7.63+.056*cos(j*22),y,2.348),.197,.092,wood)
for j in range(7):
    y=1.74+j*1.084
    b.beam((4.86,y,5.32),(7.98,y,4.382),.146,.139,oak)
shingles(8.04,4.81,1.42,8.59,4.447,5.417,.237)
for y in (1.45,8.58):b.beam((4.81,y,5.4),(8.05,y,4.421),.114,.144,wood)
for z in (2.69,3.29):
    b.split((7.38,8.089,z),(7.38,1.94,z),.149,.139,oak,Z)
    b.split((5.24,2.02,z),(7.44,2.02,z),.15,.135,wood,Z)
for j in range(4):
    b.beam((5.45,8.28+.321*j,2.215-.174*j),(7.29,8.28+.321*j,2.215-.174*j),.34,.148,wood)
for x in (5.65,7.09):b.beam((x,7.95,2.23),(x,9.55,1.366),.171,.17,oak,A)
for x in (3.34,4.79):
    pile(x,1.49,2.45)
    b.beam((x,1.26,2.234),(x,3.41,2.234),.18,.176)
    b.beam((x,1.49,1.12),(x,2.64,2.23),.153,.136,oak,A)
for j in range(10):
    y=1.403+j*.192
    b.split((3.11+.073*sin(j*4),y,2.348),(5.23,y,2.348),.196,.094,wood)
sack(3.76,1.79,2.398)
sack(4.21,1.93,2.399)
b.finish('Gallery',bevel=.005)
# Подвод и отвод. За основу взята реальная поверхность воды в копии.
water=simple('Стрежень',(.048,.14,.12),.171)
mottled(water,2.4,(.019,.032,.030),(.045,.072,.062),.255)
mat=bpy.data.materials[sl.MATS[water]]
bs=mat.node_tree.nodes.get('Principled BSDF')
bs.inputs['IOR'].default_value=1.335
bs.inputs['Coat Weight'].default_value=.31
bs.inputs['Coat Roughness'].default_value=.098
silt=simple('Берег',(.12,.092,.042))
mottled(silt,3,(.043,.033,.014),(.213,.184,.076),.53)
b=Batch()
def grid(rows,m):
    r=len(rows)
    n=len(rows[0])
    v=[pt for row in rows for pt in row]
    faces=[(i,i+n,i+n+1,i+1) for i in range((r-1)*n) if i%n<n-1]
    b.part(v,faces,m,[(p[0],p[1]) for p in v],True)
def waterline(x):
    return hit(x,0,'valley_brook')
def wave(x,y):
    return .039+.009*sin(7*x+3*sin(6*y))+.005*sin(14*y+4*x)+.004*cos(31*y-13*x)+.01*sin(4*y+11*x)
def centre(x):
    return -.53-.025*x+.0017*x*x
rows=[]
for x in np.linspace(-19,19,284):
    h=waterline(x)
    rows.append([(x,y,h+wave(x,y)-.12*max(0,abs(y-centre(x))-2.97)-max(0,abs(x)-18)*.28) for y in np.linspace(centre(x)-3.83,centre(x)+3.83,70)])
grid(rows,water)
for side in (-1,1):
    rows=[]
    for x in np.linspace(-19,19,141):
        h=waterline(x)
        row=[]
        for j in range(10):
            y=centre(x)+side*(1.97+.333*j+.135*sin(x*1.6)+u(-.116,.116))
            z=hit(x,y)
            k=min(1.,(9-j)/4)
            bank=h+min(.31,-.27+.169*j)+u(-.076,.076)
            row.append((x,y,max(bank,z+.031)*k+z*(1-k)-(.08 if j in (0,9) else 0)))
        rows.append(row[::side])
    grid(rows,silt)
b.finish('Ripple',stream,bevel=0)
b=Batch()
for i in range(410):
    x=rng.choice([u(.32,3.98),u(.54,6.35),u(-5,-.35),u(-9,9)])
    y=u(-.806,.806) if i%4 else u(-2,1.93)
    w=u(.005,.046)
    length=u(.09,.79)*(.45 if .38<x<1.6 else 1)
    row=[]
    for j in range(8):
        xx=x+length*j/7
        yy=y+.035*sin(6*xx+5*y)+.006*sin(23*xx)
        zz=waterline(xx)+wave(xx,yy)+u(.001,.008)
        if .44<xx<1.7:zz+=u(.0,.034)
        row.append([(xx,yy+side*w*sin(.03+j*pi/7)*u(.26,1),zz) for side in (-1,1)])
    grid(row,foam)
wake=b.finish('Wake',stream,bevel=0)
# Короткие струйки уходят по уклону. Перенос в начало цикла под водой.
wake.shape_key_add(name='Basis')
original=np.array([v.co[:] for v in wake.data.vertices])
for j in range(12):
    key=wake.shape_key_add(name='Поток %02d'%j)
    xyz=original.copy()
    ph=((np.arange(len(xyz))//16*17+j)%12)/12
    xyz[:,0]+=(ph-.5)*.81
    xyz[:,2]-=(ph-.5)*.021+.147*np.maximum(0,(abs(ph-.5)-.289)*5)
    key.data.foreach_set('co',xyz.astype(np.float32).ravel())
    for k in range(121):
        if (k-j)%12 in (0,1,11) or k in (0,120):
            key.value=float((k-j)%12==0)
            key.keyframe_insert(data_path='value',frame=1+k*2)

print('WATER',flush=True)
# Локальные экземпляры прототипов той же библиотеки. Вне полосы у воды двор не застраиваем.
todo=[]
def plant(key,x,y,scale,z=None,number=None):
    objs=bpy.data.collections['vp_'+key].objects
    src=objs[number if number!=None else rng.randrange(len(objs))]
    if z==None:z=hit(x,y)
    todo.append((src,world(x,y,z),scale,u(0,tau)))
for side in (-1,1):
    for i in range(234):
        x=u(-16,16)
        y=centre(x)+side*u(2.22,3.91)
        if side>0 and -2.7<x<5.3 and y>2.91:continue
        z=max(hit(x,y),waterline(x))
        plant('rocks',x,y,u(.065,.377),z-u(.071,.17))
    for i in range(128):
        x=u(-15,15)
        y=centre(x)+side*u(2.58,4.7)
        if side>0 and -2.75<x<5.48 and y>2.74:continue
        z=max(hit(x,y),waterline(x)+.067)
        key='sedge' if i%4 else rng.choice(['cattail','reed'])
        plant(key,x,y,u(.28,.72) if abs(x)>5 else u(.19,.42),z)
    for i in range(220):
        x=u(-18,18)
        y=centre(x)+side*u(3.55,11.86)
        if side>0 and -2.81<x<7.88 and y<9.91:continue
        if hit(x,y,'valley_roads')!=None:continue
        plant(rng.choice(['patch_short','patch_short','patch_tall','fl_meadow']),x,y,u(.42,.85),hit(x,y)-.03)
for i,(x,y,scale,n) in enumerate([(-13.5,5,.75,4),(-16,8,.95,2),(-13,11,.74,7),(11.8,6,.74,5),(16,7,.82,1),(14,10,.8,2),(-14,-4,.59,6),(15,-5,.68,7)]):
    plant('tr_wet',x,y,scale,hit(x,y)-.16,n)
    for j in range(6):
        xx=x+u(-3.1,3.1); yy=y+u(-1.6,1.6)
        plant('shrubs',xx,yy,u(.55,1.16),hit(xx,yy)-.097)
for src,loc,scale,rot in todo:
    ob=bpy.data.objects.new('M01.'+src.name,src.data)
    plants.objects.link(ob)
    ob.location=loc
    ob.rotation_euler.z=rot
    ob.scale=src.scale*scale
print('SHORE',len(todo),flush=True)
sun=bpy.data.lights.new('M01.sun','SUN')
sun.energy=3.45
sun.angle=.12
sun.color=(1,.792,.527)
light=bpy.data.objects.new('M01.sun',sun)
coll.objects.link(light)
light.rotation_euler=(X*.63+Y*.88-Z*.78).to_track_quat('-Z','Y').to_euler()
cameras()
setup()
s.render.resolution_x=1600
s.render.resolution_y=1000
s.cycles.samples=24
s.render.filepath='//'+out.name+'/'
if daylight:
    mill_windows.views(house)
for area in (ar for screen in bpy.data.screens for ar in screen.areas if ar.type=='VIEW_3D'):
    sp=area.spaces.active
    sp.clip_end=3500
    sp.overlay.show_overlays=False
    sp.region_3d.view_distance=19
    sp.region_3d.view_location=world(1,2.7,3.42)
    sp.region_3d.view_perspective='CAMERA'
    sp.camera=s.camera
    sp.region_3d.view_camera_zoom=0
    if daylight:
        mill_windows.orbit(sp)
if 'save' in sys.argv:
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(path),relative_remap=False,compress=True)
else:
    for n in ('water','castle','axle','plan'):
        render(n,'draft-',1100,720,6)

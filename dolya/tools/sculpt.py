"""Original faceted props for the Bowl. Blender 5.2, factory startup, no external assets.
All functions accept (east, south, height). Blender stores (east, -south, height).
Godot reads those as (east, height, south) through the glTF Y-up conversion.
"""
import bpy
import sys, math, random, json, os
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
from math import sin,cos,pi,tau,sqrt,atan2
from mathutils import Vector, geometry

dest=Path(__file__).resolve().parents[1]/'art'
dest.mkdir(exist_ok=True,parents=True)
source=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else None
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.name='Dolya | The Azure Bowl'
sc.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
random.seed(4712)
rand=random.uniform
pick=random.choice
def clamp(v,a,b):return max(a,min(b,v))
def lerp(a,b,t):return a+(b-a)*t
@lru_cache(None)
def rgb(code):
    if not isinstance(code,str):return code
    def chan(x):
        c=int(x,16)/255
        return c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4
    return tuple(chan(code[i:i+2]) for i in (0,2,4))
def shade(c,v=1):return tuple(clamp(f*v,0,1) for f in rgb(c))
def mix(a,b,t):return tuple(lerp(x,y,t) for x,y in zip(rgb(a),rgb(b)))
def dist(a,b):return math.hypot(a[0]-b[0],a[1]-b[1])
def v3(a):return Vector(a)
def rotate(p,ang):
    x,z=p[:2]
    return (x*cos(ang)-z*sin(ang),x*sin(ang)+z*cos(ang))
def offset(p,x,z,h=0,ang=0):
    a,b=rotate((x,z),ang)
    return (p[0]+a,p[1]+b,p[2]+h)
def ring(pt,rx,rz,n,ang=0):
    return [offset(pt,rx*cos(t*tau/n),rz*sin(t*tau/n),0,ang) for t in range(n)]
def inside(p,poly):
    return sum(
        1 for a,b in zip(poly,poly[1:]+poly[:1]) if (a[1]>p[1])!=(b[1]>p[1])
        and p[0]<lerp(a[0],b[0],(p[1]-a[1])/(b[1]-a[1])))%2==1

def material(name,rough,metallic):
    m=bpy.data.materials.new(name)
    if not m.use_nodes:m.use_nodes=True
    nd=m.node_tree.nodes
    sh=nd.get("Principled BSDF")
    sh.inputs['Roughness'].default_value=rough
    sh.inputs['Metallic'].default_value=metallic
    col=nd.new('ShaderNodeVertexColor')
    col.layer_name='Pigment'
    col.location=(-480,210)
    m.node_tree.links.new(col.outputs['Color'],sh.inputs['Base Color'])
    return m
mats=[material(k,r,m) for k,r,m in [
    ('Basalt',.91,.0),('Bronze',.37,.37),('Wick',.56,0),('Silk',.77,0),
    ('Deepglass',.21,.17),('Silver',.3,.52),('Dew',.66,0)]]
class Batch:
    def __init__(self,name,origin=(0,0,0)):
        self.name=name
        self.origin=origin
        self.verts=[]
        self.faces=[]
        self.colors=[]
        self.modes=[]
        self.id={}
    def point(self,p):
        p=(p[0]-self.origin[0],self.origin[1]-p[1],p[2]-self.origin[2])
        if p not in self.id:
            self.id[p]=len(self.verts)
            self.verts.append(p)
        return self.id[p]
    def face(self,points,c,mode=0):
        # Reflect the authoring basis on y. Reverse winding once here.
        ids=[self.point(p) for p in reversed(points)]
        if len(set(ids))!=len(ids):raise ValueError((self.name,points))
        self.faces.append(ids)
        self.colors.append(rgb(c))
        self.modes.append(mode)
    def finish(self,parent=None):
        data=bpy.data.meshes.new(self.name+'Mesh')
        data.from_pydata(self.verts,[],self.faces)
        data.update()
        if data.validate(verbose=True):raise RuntimeError(self.name+" invalid geometry")
        keys=sorted(set(self.modes))
        for k in keys:data.materials.append(mats[k])
        data.polygons.foreach_set('material_index',[keys.index(k) for k in self.modes])
        vc=data.color_attributes.new(name="Pigment",type='FLOAT_COLOR',domain='CORNER')
        colors=[]
        for f,c in zip(self.faces,self.colors):colors.extend((*c,1)*len(f))
        vc.data.foreach_set('color',colors)
        obj=bpy.data.objects.new(self.name,data)
        col.objects.link(obj)
        if parent:obj.parent=parent
        x,z,h=self.origin
        obj.location=(x,-z,h)
        return obj

def setpart(name,origin=(0,0,0)):
    global batch
    batch=Batch(name,origin)
def group(name):
    global col
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
def export(name):
    bpy.ops.object.select_all(action="DESELECT")
    for obj in col.all_objects:obj.select_set(True)
    bpy.ops.export_scene.gltf(filepath=str(dest/(name+'.glb')),export_format='GLB',use_selection=True,
        export_yup=True,export_animations=False,export_cameras=False,export_lights=False,
        export_materials='EXPORT',export_vertex_color='ACTIVE',export_normals=True,export_texcoords=False)
    print("Sculpted",name,sum(len(o.data.polygons) for o in col.objects if o.type=='MESH'),"faces")

def loft(rings,c,mode=0,var=.0,caps=True,shade_y=0):
    # Rings run counter-clockwise in the local cross-section.
    low=rings[0]
    if caps:batch.face(low[::-1],shade(c,.78),mode)
    for k,high in enumerate(rings[1:]):
        for i in range(len(low)):
            j=(i+1)%len(low)
            face=[low[i],low[j],high[j],high[i]]
            val=(1+rand(-var,var))*(1-shade_y*(1-k/(len(rings)-1)))
            batch.face(face,shade(c,val),mode)
        low=high
    if caps:batch.face(low,shade(c,1+var*.5),mode)
def box(p,x,z,h,c,ang=0,mode=0,bevel=0,var=.03):
    shape=[(-1,-1),(1,-1),(1,1),(-1,1)]
    def rect(alt,ins):
        return [offset(p,u*(x/2-ins),v*(z/2-ins),alt,ang) for u,v in shape]
    b=min(bevel,x*.4,z*.4,h*.4)
    if b: loft([rect(-h/2,0),rect(h/2-b,0),rect(h/2,b)],c,mode,var)
    else:loft([rect(-h/2,0),rect(h/2,0)],c,mode,var)
def tube(a,b,r,c,mode=0,n=8,r2=None,var=.04,ang=0):
    r2=r if r2 is None else r2
    axis=(v3(b)-v3(a)).normalized()
    e=axis.cross(Vector((0,0,1)) if abs(axis.z)<.95 else Vector((0,1,0))).normalized()
    f=axis.cross(e).normalized()
    dirs=[cos(t*tau/n+ang)*e+sin(t*tau/n+ang)*f for t in range(n)]
    loft([[v3(p)+u*k for u in dirs] for p,k in ((a,r),(b,r2))],c,mode,var)
def profile(p,rows,c,mode=0,n=10,ang=0,var=.04):
    # (height, halfwidth, halfdepth, dx, dz)
    rows=[tuple(row)+(0,)*(5-len(row)) for row in rows]
    loft([ring(offset(p,u,v,h),a,b,n,ang) for h,a,b,u,v in rows],c,mode,var)
def gem(p,x,z,h,c,mode=0,n=9,m=5,ang=0):
    def row(a):return ring(offset(p,0,0,h*sin(a)),x*cos(a),z*cos(a),n,ang)
    loft([row(lerp(-1.32,1.32,i/m)) for i in range(m+1)],c,mode,.045)
def column(p,r,h,c,mode=0,n=8,r2=None,ang=0):
    tube(p,offset(p,0,0,h),r,c,mode,n,r2,ang=ang)
def polygon(p,shape,h,c,mode=0,ang=0,rim=0):
    def line(s,y):return [offset(p,x*s,z*s,y,ang) for x,z in shape]
    rings=[line(1,0)]
    if rim:rings.append(line(1,h-rim))
    rings.append(line(.90 if rim else 1,h))
    loft(rings,c,mode,.075)
def seam(a,b,w,c,mode=0):
    tube(a,b,w,c,mode,5)
def arch(p,ri,ro,depth,a,b,c,mode=0):
    shape=[]
    for t,r in [(a,ri),(b,ri),(b,ro),(a,ro)]:
        shape.append((cos(t)*r,sin(t)*r))
    def row(front):return [offset(p,x,front,y) for x,y in reversed(shape)]
    loft([row(-depth/2),row(depth/2)],c,mode,.035)
def tile(p,x,z,h,c,ang=0,cut=.14,mode=0):
    a,b=x*.5,z*.5
    k=min(a*.7,b*.7,cut)
    polygon(p,[(-a+k,-b),(a-k,-b),(a,-b+k),(a,b-k),(a-k,b),(-a+k,b),(-a,b-k),(-a,-b+k)],h,c,mode,ang,.018 if h>.03 else .004)

obsidian='162833'
gold='c29149'
bronze='956037'
lightgold='ffdc8c'
brass='d6a25f'
silver='b7ccda'
wood='7d4a36'
timber='513632'
iron='3d4452'
bone='ffe1aa'
stone='56616d'
teal='40bcae'
mint='98fbe3'
magic='62f4ff'
def rock(p,r,d,h,c,n=7,bend=.15,ang=0):
    shape=[(t+rand(-.18,.18))*tau/n for t in range(n)]
    pts=[rotate((r*cos(a)*rand(.91,1.07),d*sin(a)*rand(.91,1.07)),ang) for a in shape]
    dx,dz=rand(-bend,bend)*r,rand(-bend,bend)*d
    angle=rand(-.13,.13)
    def row(s,t,u,rough):
        return [offset(p,x*s+dx*u,z*s+dz*u,h*(t+angle*x/r*t+rand(-rough,rough))) for x,z in pts]
    s=rand(.63,.91)
    loft([row(1,0,0,0),row(rand(.91,1.05),.66,.56,.11),row(s,1,1,.024)],c,0,.135,True,.33)
def shard(p,r,h,dx,dz,c):
    a=rand(0,tau)
    n=5
    aa=ring(p,r*.72,r*.72,n,a)
    bb=ring(offset(p,dx*.74,dz*.74,h*.72),r,r,n,a)
    apex=offset(p,dx,dz,h)
    batch.face(aa[::-1],c,4)
    for i in range(n):
        j=(i+1)%n
        t=rand(.65,1.2)
        batch.face([aa[i],aa[j],bb[j],bb[i]],shade(c,t),4)
        batch.face([bb[i],bb[j],apex],mix(c,'d5fff3',rand(.32,.75)),4)
        if i%2==1:seam(bb[i],apex,r*.024,'d7fff1',2)
def crystals(p,s):
    for i in range(6):
        a=i*2.39
        f=rand(.3,.56) if i else .88
        d=.45 if i else .10
        b=offset(p,d*cos(a)*s,d*sin(a)*s,-.045)
        shard(b,s*(.14+f*.245),s*f*2.15,s*d*cos(a)*1.14,s*d*sin(a)*1.14,
            pick(['26aaad','42ceb9','60d9c7','369cbe']))
    for i in range(5):
        a=i*2.39
        rock(offset(p,.75*s*cos(a),.75*s*sin(a),-.09),s*.32,s*.22,s*.45,stone,6)
def bush(p,s,palette=None):
    if not palette:palette=['387760','538559','6a935a','60a373','3e7054']
    for i in range(10):
        a=i*2.398
        d=s*rand(.27,.75)
        rise=rand(.18,.63)*s
        width=rand(.055,.105)*s
        dx,dz=cos(a),sin(a)
        o=offset(p,dx*.025,dz*.025)
        l=offset(o,dx*d*.43-dz*width,dz*d*.43+dx*width,rise*.89)
        r=offset(o,dx*d*.43+dz*width,dz*d*.43-dx*width,rise*.89)
        tip=offset(o,dx*d,dz*d,rise*1.11)
        m=offset(o,dx*d*.60,dz*d*.60,rise*1.09)
        c=pick(palette)
        for k,f in enumerate([[o,r,m],[m,r,tip],[m,tip,l],[m,l,o]]):
            batch.face(f,shade(c,[.73,1.19,1,.67][k]))

def fungus(p,s):
    for i in range(4):
        x,z=rand(-.3,.3)*s,rand(-.3,.3)*s
        a=rand(.47,1)*s
        foot=offset(p,x,z)
        top=offset(foot,.07*a,.01,.36*a)
        tube(foot,top,.046*a,'d8b890',0,6,.035*a)
        profile(top,[(0,.15*a,.15*a),(.045*a,.19*a,.19*a),(.13*a,.13*a,.13*a),(.17*a,.044*a,.044*a)],pick(['e68942','cb673a','e9a15b']),6,7)


# A shared outline drives both the visual lake, the walls and the navigation grid.
outer=[(-15,-4.8),(-12.2,-6.8),(-12.5,-8.4),(-9,-10.65),(-5.6,-10.6),(-3.2,-9.6),(-.5,-11.2),
       (4,-11.3),(7,-9.25),(9.8,-9.45),(12.3,-7.95),(12.75,-5.7),(15.1,-3.9),(15.9,-1.7),
       (15.3,1.8),(15.85,3.8),(13.65,7.3),(11.8,8.05),(10.1,10.45),(6.25,10.9),(3.8,9.73),
       (.5,11.4),(-3,11.6),(-5.35,10.7),(-8.1,10.6),(-11.45,8.7),(-13.65,8.1),(-14.55,5.25),
       (-16.45,3.3),(-16,1.6),(-14,-.3),(-15.35,-2.8)]
pool=[(-4.3,-.4),(-3.92,-1.85),(-3.22,-2.72),(-1.83,-3.22),(-1.02,-4.28),(.42,-4.4),
      (1.28,-3.85),(2.8,-3.76),(4.1,-2.75),(4.25,-1.93),(5.43,-.76),(5.4,.33),(4.25,1.2),
      (4.72,2.4),(3.62,3.19),(2.5,3.04),(1.6,3.8),(-.6,3.7),(-1.35,2.86),(-3.17,2.59),
      (-4.2,1.58),(-4.72,.45)]
bridge=[(-2.58,-3.95),(3.38,4.0)]
width=1.84
shrines=[(-10.2,-2.9),(10.65,2.15)]
exit_pos=(1.34,-8.05)
obstacles=[(-8.0,1.2,1.29),(8.4,-3.6,1.89),(-6.3,-6.93,1.42),
           (7.5,6.35,1.28),(-10.97,5.89,2.2),(-2.62,8.6,.81),(13.7,-1.5,1.08)]
clusters=[(-8.15,.85,1.12),(8.12,-3.4,1.35),(-6.51,-6.6,.95),(7.7,6.12,1.05),(-2.6,8.66,.68),(13.8,-1.48,.93),
          (-3.65,1.03,1.18),(3.82,-.66,.74),(-13.35,-5.7,1.6),(-13.45,7.45,.75),(11.34,-7.68,1.45),(4.86,-9.68,1.25)]
fires=[(-9.22,5.52),(-1.44,-8.85),(4.1,-8.85),(-13.31,2.92),(11.73,6.22),(-8.9,-8.25)]
BLOCKS=obstacles+[(x,z,.83) for x,z in shrines]+[(x,z,.375) for x,z in fires]
BLOCKS+=[(x,z,s*.77) for x,z,s in clusters[8:]]+[(-1.3,-10,1.15),(4,-10,1.16)]
def line_dist(p,a,b):
    v=Vector(b)-Vector(a)
    return (Vector(p)-Vector(a)-v*clamp((Vector(p)-Vector(a)).dot(v)/v.length_squared,0,1)).length
def poly_dist(p,poly):return min(line_dist(p,a,b) for a,b in zip(poly,poly[1:]+poly[:1]))
def ok(p,r=.1):
    return inside(p,outer) and not inside(p,pool) and poly_dist(p,pool)>r and all(dist((x,z),p)>s+r for x,z,s in BLOCKS)
layout=dict(outer=outer,pool=pool,bridge=bridge,width=width,beacons=shrines,goal=exit_pos,
            obstacles=BLOCKS,crystals=clusters,fires=fires,spawn=[(-5.9,4.5),(-4.5,5.4),(-7.1,5.75)])
(dest/'plan.json').write_text(json.dumps(layout,indent=1)+'\n',encoding='utf-8')
group('Hall')
setpart('Shore')
# Irregular facets, two concentric boundaries. The water has its own drawable.
contour=[(-23,-19),(23,-19),(23,19),(-23,19)]
pts=contour+pool
edges=[(i,(i+1)%4) for i in range(4)]+[(i+4,(i+1)%len(pool)+4) for i in range(len(pool))]
for i in range(580):
    pt=(rand(-20,20),rand(-15,15))
    if not inside(pt,pool) and all(dist(pt,k)>.6 for k in pts) and poly_dist(pt,pool)>.3:pts.append(pt)
out_v,_,out_f,*_=geometry.delaunay_2d_cdt([Vector(v) for v in pts],edges,[],0,.0001)
def field(p):
    u,v=p[:2]
    base=mix('65707a','777477',.43+.3*sin(u*.51)*cos(v*.63))
    if inside((u,v),outer):edge=clamp(poly_dist((u,v),outer)/1.52,0,1)
    else:edge=0
    return shade(mix('31414d',base,edge),rand(.955,1.045))
for f in out_f:
    ps=[Vector((out_v[i].x,out_v[i].y,-.017)) for i in f]
    mid=sum(ps,Vector((0,0,0)))/len(f)
    if not inside(mid,pool):batch.face(ps,field(mid))
for i,(a,b) in enumerate(zip(pool,pool[1:]+pool[:1])):
    batch.face([(*b,-.017),(*a,-.017),(*a,-.62),(*b,-.62)],'32626a')
    n=math.ceil(dist(a,b)/.48)
    angle=atan2(b[1]-a[1],b[0]-a[0])
    for j in range(n):
        pos=Vector(a).lerp(Vector(b),j/n)
        if line_dist(pos,*bridge)<1.17:continue
        rock((*pos,-.43),rand(.26,.65),rand(.13,.41),rand(.49,.69),pick(['526372','516872','647579','546474']),6,.04,angle)
        if random.random()<.30:bush((*pos,.03),rand(.38,.77))
batch.finish()


setpart('Cavern')
# Silhouettes step down toward the viewer so that nothing obscures the party.
for a,b in zip(outer,outer[1:]+outer[:1]):
    axis=(Vector(b)-Vector(a)).normalized()
    right=Vector((axis.y,-axis.x))
    count=math.ceil(dist(a,b)/1.44)
    for j in range(count):
        v=Vector(a).lerp(Vector(b),j/count)
        relief=1-clamp((v.y+6.6)/16,0,1)
        if abs(v.x-1.3)<2.6 and v.y<-9:continue
        for ri in range(4):
            q=v+right*([.63,2.4,4.2,6.6][ri])+rand(-.45,.45)*axis
            h=.3+.3*ri+((1.1+ri*1.6)*rand(.57,1.58)*relief)
            r=rand(.77,1.25)+.38*ri
            c=shade(pick(['465363','39485c','465162','475564','354958','505b6a']),1-ri*.12)
            rock((*q,-.56),r,r*rand(.75,1.22),h+.6,c,random.randint(5,8),.21)
            if ri==0:
                rock((*(v+right*.14),-.25),rand(.35,.76),rand(.3,.57),rand(.48,1.12),shade(c,1.12))
                if random.random()>.43:bush((*(v-right*.45),.02),rand(.51,1.27))
                if random.random()<.30:fungus((*(v-right*.64),.01),rand(.57,1.04))
for cx,cz,r in obstacles:
    if cx==-10.97:continue
    for i in range(6):
        a=i*2.39
        d=rand(.45,.7) if i else .1
        rock((cx+d*cos(a)*r,cz+d*sin(a)*r,-.15),r*(.78-d*.54),r*(.8-d*.5),
            r*(1.56-d*1.21)*rand(.65,1.22),pick(['3d5260','465764','51606c','545866']),6,.17)
for x,z,s in clusters:crystals((x,z,0),s)
batch.finish()
setpart('Garden')
for a,b,r in BLOCKS:
    for i in range(10 if r>1 else 4):
        t=rand(0,tau)
        x,z=a+cos(t)*(r+.04),b+sin(t)*(r+.04)
        if dist((x,z),exit_pos)<1.9:continue
        if i%4==0:fungus((x,z,.018),rand(.47,.86))
        else:bush((x,z,0),rand(.34,.84))
for i in range(265):
    t=rand(0,tau)
    p=(rand(-15,15),rand(-11,11))
    if not ok(p) or dist(p,exit_pos)<2:continue
    border=min(poly_dist(p,outer),poly_dist(p,pool),min(dist(p,k)-k[2] for k in BLOCKS))
    if border>1.3 and random.random()<.77:continue
    n=random.randint(2,6)
    for j in range(n):
        rad=rand(.042,.195)*(.64 if border>1 else 1)
        rock((p[0]+rand(-.38,.38),p[1]+rand(-.32,.32),-.03),rad,rad*rand(.42,.91),rad*.7+.035,
            pick(['8e8b84','515967','878188','565d65','52616b']),5,.1,t)
    if border<.65:bush((*p,.01),rand(.27,.53))
batch.finish()

setpart('Road')
def path(nodes,step=.91):
    for a,b in zip(nodes,nodes[1:]):
        n=math.ceil(dist(a,b)/step)
        ang=atan2(b[1]-a[1],b[0]-a[0])
        for k in range(n):
            pos=Vector(a).lerp(Vector(b),k/n)
            for s in [-1,1]:
                size=rand(.75,1.17)
                p=offset((*pos,0),rand(-.076,.076),s*.495,-.045,ang)
                if random.random()<.18 or not ok(p[:2],.32) or line_dist(p[:2],*bridge)<.86:continue
                tile(p,rand(.54,.82),size*.86,rand(.06,.085),
                     pick(['867f7c','948a7e','827f7b','706d71','8b8680','7c7c78']),ang+rand(-.09,.09),.128)
path([(-8,10),(-5.65,5.06),(-6.07,1.1),(-6.25,-2.62),(-3.3,-4.78),(1.2,-7.52)])
path([(-12.15,-7.9),(-9.24,-3.93),(-6.2,-2.6)])
path([(4,4.83),(6.3,3.55),(8.44,2.86),(10.2,3.6),(14.2,4.1)])
path([(6.35,3.45),(6.65,-.42),(5.4,-3.9),(3.86,-6.14),(1.5,-7.52)])
path([(-4.89,6.13),(-.34,6.43),(4.1,4.8)])
batch.finish()


setpart('Trestle')
a,b=bridge
axis=(Vector(b)-Vector(a)).normalized()
ang=atan2(axis.y,axis.x)
def deck(u,z,y):
    return offset((*a,0),dist(a,b)*u,z,y+.16*sin(pi*u),ang)
for k in [-1,1]:
    for j in range(4):
        tube(deck(j/4,.7*k,-.152),deck((j+1)/4,.7*k,-.152),.128,timber,0,6)
    for u in [.078,.36,.64,.922]:
        base=deck(u,.99*k,-.54)
        tube(base,deck(u,k,.59),.095,'563329',0,7,.071)
        for t in (0,.055,.107):
            column(deck(u,k,.25+t),.105,.05,'d8ac73',0,8)
        column(deck(u,k,.56),.087,.052,brass,1,7)
    for u,v in [(.078,.36),(.36,.64),(.64,.922)]:
        for j in range(6):
            def rope(t):return deck(lerp(u,v,t),k,.34-.16*sin(t*pi))
            seam(rope(j/6),rope((j+1)/6),.024,'bb8a57')
N=27
for i in range(N):
    u=(i+.5)/N
    p=deck(u,rand(-.04,.04),.0)
    y=.068
    box(p,dist(a,b)/N-.012,rand(1.95,2.13),.125,pick(['986241','a57450','b17d50','986046','ac7150']),ang+rand(-.012,.012),0,.017)
    for k in (-1,1):
        column(deck(u,k*.74,y-.014),.031,.022,'51423a',1,5)
    if i%2==0:
        q=deck(u,.15,.062)
        box(q,.015,rand(.37,1.3),.007,'75523d',ang+.014)
batch.finish()
setpart('Gate')
xp=1.34
zp=-10.64
# Stone portal inset into a dark, receding tunnel.
box((xp,zp-2.0,2.1),6.1,2.7,5.63,'101c27',bevel=.12)
for i in range(3):
    tile((xp,zp+1.68-i*.58,-.135),5.03-i*.21,.65,.195+i*.088,'81828a',0,.12)
def disc(p,n,ri,ro,c,gap=.017,h=.03,mode=0):
    for i in range(n):
        a,b=i*tau/n+gap,(i+1)*tau/n-gap
        pts=[(r*cos(t),r*sin(t)) for r,t in ((ri,a),(ro,a),(ro,b),(ri,b))]
        polygon(p,pts,h,c,mode)
disc((xp,-8.44,-.056),18,.97,1.48,'9a8b7b',.017,.107)
disc((xp,-8.44,-.06),18,.85,.94,brass,.012,.123,1)
column((xp,-8.44,-.05),.86,.104,'535661',0,16)
def banner(x,z,h,s):
    # Pleated swallow-tail standard with gilt double-chevron.
    tube((x-.59*s,z,h),(x+.59*s,z,h),.055,brass,1,8)
    def anchor(u,v):
        return (x+u*s,z+.138*cos(u*18)*v+.066*v,h-v*s)
    for i in range(10):
        u=(i-5)/10
        a,b=u,u+.1
        verts=[anchor(a,0),anchor(b,0),anchor(b,1.9-.48*abs(a+.1)),anchor(a,1.9-.48*abs(a))]
        batch.face(verts,'983c31' if i in (0,9) else shade('b94738',.84+.13*(i%3)),3)

    for g in [-1,1]:
        seam((x,z+.27,h-.34*s),(x+.288*s*g,z+.27,h-.93*s),.029*s,lightgold,1)
        seam((x,z+.27,h-1.42*s),(x+.288*s*g,z+.27,h-.93*s),.029*s,lightgold,1)
    gem((x,z+.284,h-.92*s),.075*s,.046,.16*s,lightgold,2,5,3)
for k in [-1,1]:
    x=xp+2.35*k
    for j in range(5):
        d=1.16 if j not in (0,4) else 1.53
        tile((x,zp,-.09+j*.676),d,1.67,.67,shade('788491',rand(.87,1.06)),0,.16)
    for j in [.62,.745,2.6,2.69,3.3]:
        tile((x,zp,j),1.35,1.78,.082,gold,0,.1,1)
    tile((x,zp,3.341),1.7,1.96,.29,'9c9688',0,.14)
    tile((x,zp,3.621),1.35,1.57,.18,stone)
    column((x,zp,3.8),.54,.84,'677680',0,4,.098,pi/4)
    banner(x,zp+.91,2.88,.89)
    box((xp+3.46*k,zp-.36,1.4),1.5,2.32,3.5,'455668',bevel=.12)
    box((xp+3.46*k,zp-.36,3.2),1.69,2.55,.29,'7e8388',bevel=.1)
    for b in (-1,1):
        x1=xp+k*1.686+b*.086
        tube((x1,zp+.831,.24),(x1,zp+.831,2.6),.056,brass,1,7)
for i in range(15):
    a,b=i*pi/15+.006,(i+1)*pi/15-.006
    arch((xp,zp,2.55),1.68,2.5 if i!=7 else 2.72,1.5,a,b,shade('87919b',rand(.8,1.09)))
    arch((xp,zp+.81,2.55),1.61,1.78,.2,a,b,brass,1)
    arch((xp,zp+.81,2.55),2.29,2.4,.16,a,b,brass,1)
    t=(a+b)*.5
    gem((xp+2.025*cos(t),zp+.78,2.55+2.025*sin(t)),.071,.041,.092,gold,1,5,3)
gem((xp,zp+.939,4.61),.38,.13,.68,brass,1,4,2)
gem((xp,zp+1.04,4.61),.24,.148,.49,mint,4,4,2)
batch.finish()


setpart('Waystones')
for x,z in shrines:
    p=(x,z,.018)
    disc((x,z,-.038),16,1.21,1.59,'9c8b70',.023,.072)
    disc((x,z,-.04),16,1.09,1.18,gold,.017,.089,1)
    for h,r,r2,c,m in [(0,.95,.93,'757584',0),(.13,.74,.71,gold,1),(.26,.65,.49,stone,0),(.92,.56,.67,brass,1),(1.05,.65,.71,obsidian,1)]:
        column((x,z,h),r,.72 if h==.26 else .13,c,m,8,r2,pi/8)
    for i in range(8):
        a=tau*i/8
        u,v=cos(a),sin(a)
        tube((x+.618*u,z+.618*v,.208),(x+.54*u,z+.54*v,1.14),.057,brass,1,6)
        tube((x+.521*u,z+.521*v,1.1),(x+.722*u,z+.722*v,1.48),.094,brass,1,6,.016)
    gem((x,z,1.14),.52,.52,.21,'ad5635',1)
for i,(x,z) in enumerate(fires):
    if i:
        for h,r,r2,H,c in [(0,.41,.42,.18,'736a60'),(.18,.28,.16,.71,'705543'),(.89,.22,.46,.34,iron),(1.22,.47,.47,.07,brass)]:
            column((x,z,h),r,H,c,1,7,r2)
        for k in range(5):
            a=k*tau/5
            tube((x+.29*cos(a),z+.29*sin(a),.995),(x+.52*cos(a),z+.52*sin(a),1.53),.036,brass,1,5,.018)
    else:
        for j in range(10):
            a=j*tau/10
            rock((x+.62*cos(a),z+.62*sin(a),-.08),.21,.23,rand(.26,.38),'72635a',6)
        for j in range(5):
            a=j*2.39
            tube((x+.47*cos(a),z+.47*sin(a),.13),(x-.26*cos(a),z-.26*sin(a),.29),.1,'472e28',0,7)
    gem((x,z,1.292 if i else .285),.388,.388,.133,'ffb13c',2)
batch.finish()
setpart('Outpost')
def chest(p,ang,s):
    def P(x,z,h):return offset(p,x*s,z*s,h*s,ang)
    def B(x,z,h,a,b,c,color,mode=0):
        box(P(x,z,h),a*s,b*s,c*s,color,ang,mode,.017)
    B(0,0,.4,1.02,.9,.76,'6a4532')
    for j in range(5):
        B(0,.448-.199*j,.82,.962,.184,.076,pick(['96613e','875739','9c6443']))
        B(.202*j-.404,.449,.414,.178,.04,.64,wood)
    for k in (-1,1):
        for u in (-1,1):
            B(.48*k,.46*u,.446,.09,.115,.85,'b67a46')
            B(.47*k,0,.411+.356*u,.11,1.006,.095,'ac7045')
        B(0,.458,.412+.38*k,1.039,.109,.133,'ab744a')
        B(.296*k,0,.43,.087,1.024,.891,iron,1)
    B(0,.502,.59,.19,.082,.23,brass,1)
def keg(p,s):
    profile(p,[(0,.4*s,.4*s),(.28*s,.469*s,.469*s),(.65*s,.5*s,.5*s),(.97*s,.445*s,.445*s),(1.1*s,.39*s,.39*s)],wood,0,12,var=.136)
    for y,r in [(.09,.445),(.48,.504),(.97,.454)]:
        column(offset(p,0,0,y*s),r*s,.09*s,iron,1,12)
    column(offset(p,0,0,1.09*s),.387*s,.039*s,'ac764c',0,12)
tent=(-11.87,5.58,.033)
ang=-1.24
def tentp(x,z,h):return offset(tent,x,z,h,ang)
for k in [-1,1]:
    A=tentp(.018*k,-1.23,1.9)
    B=tentp(.018*k,1.42,2.073)
    C=tentp(1.43*k,1.42,.035)
    D=tentp(1.43*k,-1.23,.035)
    batch.face([A,B,C,D],'b96339',3)

    seam(A,B,.048,'e2ad65')
    for g in (-1.22,1.36):
        seam(tentp(0,g,2.055 if g>0 else 1.89),tentp(1.45*k,g,.04),.058,'e8ac69')
        seam(tentp(.78*k,g,1.05),tentp(1.88*k,g+.21,.043),.02,'dfc184')
    seam(C,D,.087,wood)
    batch.face([tentp(0,1.38,1.996),tentp(1.31*k,1.38,.05),tentp(.49*k,1.11,.048)],'dc8a47',3)
    seam(tentp(0,1.38,1.996),tentp(.48*k,1.11,.043),.031,'edad62')
tube(tentp(0,-1.49,1.803),tentp(0,1.69,2.059),.077,timber)
box(tentp(-.34,-.16,.085),.6,1.92,.14,'b99473',ang,bevel=.04)
chest((-10.38,7.24,.006),.26,.93)
chest((-11.21,7.22,.018),-.15,.68)
keg((-10.1,4.28,.02),.88)
keg((-10.86,3.98,.02),.65)
for i in [-1,1]:
    tube((-9.22+i*.68,5.54,0),(-9.22+i*.185,5.51,1.31),.036,wood)
seam((-9.55,5.52,1.26),(-8.88,5.52,1.26),.03,iron,1)
seam((-9.22,5.52,1.26),(-9.22,5.52,.899),.016,iron,1)
gem((-9.22,5.52,.78),.268,.268,.206,'313343',1)
column((-9.22,5.52,.864),.28,.059,iron,1)
batch.finish()
export('hall')



# Expedition. Each limb's origin is its own pivot. Godot animates the pieces locally.
leather='73452d'
dark='211f2c'
ink='152637'
steel='8197b3'
pale='dfecf1'
ruby='c33430'
red='e95532'
ivy='37874c'
leaf='8ccf5c'
indigo='483992'
iris='9074cf'
aqua='69bbef'
def belt(p,rx,rz,h,c,mode=1):
    profile(p,[(-h*.5,rx,rz),(h*.5,rx,rz)],c,mode,12)
def mantle(cloth,trim,k):
    for i in range(-4,4):
        def hem(t,v):
            x=(t/4.)*(.29+v*.188)
            d=v*(1.15-.05*k)
            return (x,-.21-d*.208+.118*abs(x)-.038*(t%2),1.364-d+.132*(abs(t)*.24)**2)
        for t,u,c in [(0,.18,trim),(.18,.86,cloth),(.86,.91,trim),(.91,1,cloth)]:
            ps=[hem(i,t),hem(i+1,t),hem(i+1,u),hem(i,u)]
            batch.face(ps,shade(c,.81+.13*(i%2)),3)
def helm():
    profile((0,0,1.77),[(-.186,.383,.335),(.087,.403,.368),(.251,.314,.294),(.336,.129,.143)],steel,5,12,pi/12)
    belt((0,0,1.84),.412,.396,.083,brass)
    belt((0,0,1.66),.411,.392,.195,ink,5)
    box((0,.395,1.682),.061,.064,.30,brass,mode=1,bevel=.014)
    for k in (-1,1):
        for j in range(2):
            box((.095*k+j*.082*k,.388-.034*j,1.698),.059,.028,.052,lightgold,mode=2)
        gem((.353*k,.147,1.583),.089,.181,.235,steel,5,6,3)
        gem((.399*k,.194,1.726),.055,.084,.093,brass,1,7,3)
        tube((.29*k,.259,1.834),(.313*k,.27,1.489),.053,silver,5,6,.037)
    profile((0,.028,2.067),[(0,.135,.11),(.123,.100,.1)],brass,1,8)
    profile((0,.019,2.138),[(0,.065,.123),(.167,.11,.203,0,-.076),(.224,.079,.218,0,-.202),(.231,.036,.058,0,-.318)],red,3,7)
    tube((0,-.26,2.32),(0,-.531,2.1),.115,ruby,3,7,.051)
def hood(outer_color,trim,light,mage):
    # A deep cowl with inset opening, bronze brooch and two bright eyes.
    profile((0,-.023,1.714),[(-.301,.32,.298),(-.172,.397,.38),(.125,.41,.38),(.292,.346,.305),(.379,.177,.168,0,-.048),(.432,.079,.071,0,-.17)],outer_color,3,12)
    gem((0,.257,1.688),.334,.147,.324,trim,3,11,6)
    gem((0,.302,1.678),.287,.138,.26,'161c28',3,11,6)
    for k in (-1,1):
        gem((k*.114,.434,1.722),.032,.023,.064,light,2,7,4)
        if not mage:
            gem((k*.28,.246,1.553),.098,.089,.129,'83482a',3,7,4)
    if not mage:
        belt((0,.078,1.482),.372,.31,.127,'d49c42',3)
        for p,q,w,c in [((-.289,.04,1.901),(-.502,-.032,2.206),.047,'e4bb4c'),((-.473,-.012,2.14),(-.546,-.145,2.336),.071,bone)]:
            tube(p,q,w,c,3,5,.008)
    else:
        p=(0,-.049,1.974)
        profile(p,[(-.056,.628,.549),(.006,.639,.561),(.068,.403,.395),(.254,.276,.25,.034,-.012),
            (.464,.121,.133,.148,-.105),(.495,.039,.037,.314,-.16)],indigo,3,14)
        belt(p,.647,.567,.039,brass)
        profile(p,[(.076,.403,.386),(.18,.343,.315,.014,0)],iris,3,12)
        gem((0,.329,2.108),.095,.055,.116,magic,4,5,3)
        tube((.3,-.17,2.46),(.37,-.21,2.347),.056,indigo,3,6,.032)
        gem((.388,-.221,2.308),.036,.035,.065,lightgold,2,6,3)

def make_body(i,cl,ac):
    setpart('Coat',(0,0,.948))
    mantle(cl,ac,i)
    profile((0,0,.909),[(-.248,.352,.272),(-.09,.315,.254),(.061,.296,.211),(.37,.428,.26),(.5,.261,.191)],
            steel if i==0 else cl,5 if i==0 else 3,10)
    if i==2:
        profile((0,0,.24),[(0,.369,.315),(.225,.399,.314),(.731,.261,.233)],indigo,3,10)
        belt((0,0,.319),.389,.334,.059,'d5b17d')
    for k in [-1,1]:
        tube((.173*k,.187,1.308),(.141*k,.235,.73),.035,ac,1,6)
    belt((0,.006,.914),.341,.278,.119,leather,3)
    box((0,.288,.91),.148,.059,.13,brass,mode=1,bevel=.012)
    box((.302,.122,.86),.164,.183,.223,leather,bevel=.021)
    box((.289,.233,.889),.134,.043,.051,brass,mode=1)
    if i==1:
        tube((.284,.213,1.349),(-.238,.274,.829),.052,timber,0,6)
        for k in range(3):
            p=(.124+k*.094,-.31,1.19)
            tip=offset(p,.183,0,.75+.06*k)
            tube(p,tip,.022,wood,0,6)
            tube(tip,offset(tip,.034,0,.105),.052,bone,3,4,.026)
        tube((.09,-.369,.89),(.291,-.346,1.67),.129,timber,0,8,.164)
    belt((0,0,1.375),.432,.338,.146,cl,3)
    belt((0,0,1.419),.437,.339,.036,ac,3)
    gem((0,.322,1.311),.084,.055,.108,lightgold,1,6,3)
    if i==0:helm()
    else:hood(cl,ac,lightgold if i==1 else magic,i==2)
    batch.finish()


def equip(i,k,hand):
    if i==0 and k==-1:
        p=offset(hand,-.087,.168,.143)
        # Kite shield with doubled wooden rim and an inlaid brass compass.
        for dx,c,s in [(0,brass,1.),(.038,'2d5670',.86)]:
            seq=[(0,-.565),(.373,-.136),(.398,.318),(0,.48),(-.398,.318),(-.373,-.136)]
            rings=[]
            for d in (-.053,.042):
                rings.append([offset(p,x*s,d+dx-.09*abs(x),y*s,-.41) for x,y in reversed(seq)])
            loft(rings,c,1,.028)
        for t in range(4):
            q=offset(p,0,.115,0,-.41)
            x,y=sin(t*pi/2)*.211,cos(t*pi/2)*.28
            tube(q,offset(q,x,-.007,y,-.41),.066,lightgold,1,5,.008)
        gem(offset(p,0,.156,0,-.41),.071,.054,.072,'ab4737',4,7,3)
    elif i==0:
        q=offset(hand,.146,.114,.234)
        tube(offset(hand,-.105,-.099,-.196),q,.041,leather,0,8)
        tube(offset(q,-.218,0,.109),offset(q,.218,0,-.109),.042,brass,1,7)
        top=offset(q,.401,.219,.696)
        tube(q,top,.104,pale,5,4,.063)
        tube(top,offset(top,.092,.057,.168),.064,pale,5,4,.005)
    elif i==1 and k==1:
        for j in [-1,1]:
            q=offset(hand,.167,.037,j*.397)
            tip=offset(hand,.192,-.313,j*.792)
            tube(hand,q,.042,'d79542',1,7,.035)
            tube(q,tip,.036,wood,0,7,.023)
            seam(tip,offset(hand,.157,-.31,0),.009,bone)
    elif i==2 and k==1:
        p=offset(hand,.161,.026,1.083)
        tube(offset(hand,-.123,0,-.749),p,.051,'b77f4a',0,8,.068)
        for j in [-1,1]:
            a=offset(p,j*.151,0,.237)
            tube(p,a,.044,brass,1,6)
            tube(a,offset(a,-j*.061,0,.163),.036,brass,1,6,.007)
        gem(offset(p,0,.028,.271),.105,.111,.185,magic,2,6,3)
    elif i==2:
        box(offset(hand,-.05,.106,.133),.264,.149,.369,'394868',-.211,0,.028)
        box(offset(hand,-.05,.142,.133),.081,.143,.397,brass,-.211,1,.016)
for i,(name,cloth,accent) in enumerate([('Guard',ruby,'f7b755'),('Scout',ivy,leaf),('Mage',indigo,iris)]):
    group(name)
    make_body(i,cloth,accent)
    for k in (-1,1):
        s='West' if k<0 else 'East'
        shoulder=(.38*k,0,1.259)
        elbow=(.481*k,.055,.951)
        hand=(.52*k,.336,.874)
        setpart('Sleeve'+s,shoulder)
        tube(shoulder,elbow,.122,cloth,3,7,.106)
        tube(elbow,hand,.109,leather if i!=2 else iris,3,7,.104)
        gem(shoulder,.189,.236,.195,steel if i==0 else cloth,5 if i==0 else 3,8,4)
        belt(offset(shoulder,0,0,-.068),.199,.227,.057,accent)
        gem(hand,.116,.116,.136,timber,0,7,4)
        equip(i,k,hand)
        batch.finish()
        hip=(.172*k,.0,.764)
        knee=(.172*k,.034,.478)
        setpart('Hip'+s,hip)
        tube(hip,knee,.143,'323343',3,8,.136)
        gem(knee,.138,.136,.146,dark,0,7,4)
        batch.finish()
        setpart('Boot'+s,knee)
        tube((.172*k,.0,.135),knee,.109,leather,0,8,.127)
        belt((.172*k,.037,.365),.142,.154,.075,bronze)
        box((.172*k,.069,.139),.265,.421,.219,timber,bevel=.049)
        box((.172*k,.055,.046),.27,.432,.071,dark,bevel=.014)
        if i==0:gem(offset(knee,0,.099,-.04),.134,.11,.14,steel,5,6,4)
        batch.finish()
    export(name.lower())
    # Display the three actors beside the camp in the editable master file.
    location=layout['spawn'][i]
    for obj in col.objects:obj.location+=Vector((location[0],-location[1],0))
if source:
    source.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.save_as_mainfile(filepath=str(source))


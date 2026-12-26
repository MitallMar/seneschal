"""Dry spill, scarp and littoral ledge. Blender background, metres, face -Y.
Build a fresh version with -- <new folder> G03 G01 G02. No external files.
"""
from pathlib import Path
import bpy, math, sys, random, json, time, collections, bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from math import sin, cos, pi, tau
from random import uniform as U, choice as pick

ARGS = sys.argv[sys.argv.index('--')+1:]
DEST = Path(ARGS[0]).resolve()
DEST.mkdir(parents=True,exist_ok=False)
PARTS = ARGS[1:] or ['G03','G01','G02']
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.unit_settings.system='METRIC'
sc.unit_settings.scale_length=1
sc.render.threads_mode='FIXED'
sc.render.threads=2
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=6
sc.render.resolution_percentage=100
sc.render.resolution_x=1024
sc.render.resolution_y=640
sc.render.film_transparent=True
sc.view_settings.view_transform='AgX'
sc.world=bpy.data.worlds.new('Cool fill')
sc.world.color=(0.32,0.36,0.41)
def linear(h):
    return [((int(h[i:i+2],16)/255+.055)/1.055)**2.4 for i in [0,2,4]]
def material(n,hex,r=.86):
    m=bpy.data.materials.new(n)
    m.diffuse_color=(*linear(hex),1.)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    p.inputs['Base Color'].default_value=m.diffuse_color
    p.inputs['Roughness'].default_value=r
    return m
SWATCH=[
 ('Shale','635c58'),('Warm break','857465'),('Limestone','a69279'),('Graphite','44434a'),
 ('Old lamina','534942'),('Calcite','ccb794'),('Scree','9e866c'),('Rock meal','ad9579'),
 ('Waterline','45443e',.32),('Wet shelf','37383b',.26),('Iron bloom','995b37'),
 ('Pale edge','bca78d'),('Green slate','636b65'),('Silt','706553'),('Bedding','716962'),
 ('Hornstone','423935'),('Mica','a8a499',.34)]
MATS=[material(*x) for x in SWATCH]
MATS[16].node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.48
# Vertices are shared within a rock, even on thin mineral seams. No decals.
class Batch:
 def __init__(self):
    self.v=[]; self.f=[]; self.mi=[]; self.count=0
 def add(self,vs,fs,ms):
    n=len(self.v)
    self.v.extend(vs);self.f.extend(tuple(i+n for i in f) for f in fs);self.mi.extend(ms)
    self.count+=1
 def finish(self,name):
    if not self.v:return
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(self.v,[],self.f)
    mesh.update()
    used=sorted(set(self.mi))
    for ix in used:mesh.materials.append(MATS[ix])
    for p,m in zip(mesh.polygons,self.mi):
        p.material_index=used.index(m)
    bm=bmesh.new();bm.from_mesh(mesh)
    bmesh.ops.triangulate(bm,faces=list(bm.faces),quad_method='BEAUTY',ngon_method='BEAUTY')
    bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
    assert all(e.is_manifold and e.is_contiguous for e in bm.edges),name
    assert min(f.calc_area() for f in bm.faces)>1e-11,name
    bm.to_mesh(mesh);bm.free()
    # Box UV in metres, for inspection and alternative tiling.
    uv=mesh.uv_layers.new(name='Rock metres')
    for p in mesh.polygons:
        k=max(range(3),key=lambda j:abs(p.normal[j]))
        for li in p.loop_indices:
            v=mesh.vertices[mesh.loops[li].vertex_index].co
            uv.data[li].uv=(v[(k+1)%3]*.31,v[(k+2)%3]*.31)
    obj=bpy.data.objects.new(name,mesh)
    obj['stone_count']=self.count
    collection.objects.link(obj)
    return obj
 def tree(self):
    return BVHTree.FromPolygons(self.v,self.f)
def block(batch,x,y,bottom,w,d,h,yaw,base=0,layers=False,n=8,bias=0.,tilt=0.,cap=None,wet=False):
    """Fracture block with skewed terrace, shallow bevel and sloping bedding."""
    c,s=cos(yaw),sin(yaw)
    short=U(.62,.87)
    phase=U(-.3,.3)
    lean=U(-.09,.09)
    front=U(-.064,.064)
    plateau=U(.73,.88)
    seam=U(.38,.57)
    rings=[(.0,.83),(.18,1.),(.81,.95),(1.,plateau)]
    if layers:rings=[(0.,.86),(.14,1.),(seam,.97),(seam+.041,.966),(.68,.94),(.75,.966),(.89,.92),(1.,plateau)]
    if n<=5:rings=[(.0,.81),(.31,1.),(1.,short)]
    edge=[]
    for i in range(n):
        angle=tau*(i+.22+U(-.17,.17))/n+phase
        ax,ay=cos(angle),sin(angle)
        r=U(.83,1.08)
        edge.append((math.copysign(abs(ax)**.77,ax)*r,math.copysign(abs(ay)**.77,ay)*r,U(.9,1.08)))
    vs=[];fs=[];ms=[]
    seam_color=pick([4,5,4,11,14,10])
    def face(f,m):fs.append(f);ms.append(m)
    for j,(z,t) in enumerate(rings):
        for i,(ax,ay,vary) in enumerate(edge):
            a=.5*w*(t*ax+lean*z)
            b=.5*d*(t*ay+front*z)
            vz=bottom+h*z*(vary+bias*ax+tilt*ay)
            vs.append((x+c*a-s*b,y+s*a+c*b,vz))
        if not j:continue
        for i in range(n):
            prev=(j-1)*n+i;nxt=(j-1)*n+(i+1)%n
            col=base
            if layers:
                if j==3:col=seam_color
                elif j==5:col=4
                elif j==1:col=15
                elif j==7:col=pick([base,base,14,1])
            if wet and max(vs[prev+n][2],vs[nxt+n][2])<.082:col=9
            face((prev,nxt,nxt+n,prev+n),col)
    face(tuple(reversed(range(n))),9 if wet else base)
    k=(len(rings)-1)*n
    roof=len(vs);vs.append((x,y,bottom+h*1.04))
    for i in range(n):
        face((k+i,k+(i+1)%n,roof),base if cap is None else cap)
    batch.add(vs,fs,ms)
def height(bvh,x,y):
    hit=bvh.ray_cast(Vector((x,y,5.)),Vector((0,0,-1)),12.)[0]
    return hit.z if hit else 0.
def spill():
    a,b,c,d=Batch(),Batch(),Batch(),Batch()
    # Toe of a fallen lens. Major plates stay to the back left.
    for x,y,w,l,h,r,t in [(-.56,-.39,3.8,1.27,.72,-.16,0),(.68,-.54,2.1,1.06,.54,.24,1),
                          (-1.09,-.9,2.34,1.08,.46,-.26,14),(-.32,-1.23,1.91,.73,.285,.13,1),
                          (.72,-1.14,1.32,.56,.24,.31,4),(-1.51,-1.36,1.26,.66,.23,-.50,0)]:
        block(a,x,y,-.145,w,l,h,r,t,True,10,-.1,.24,cap=pick([1,0,14]))
    for i in range(22):
        x=U(-1.94,1.75);y=-.4-U(0,.66)*(1-abs(x*.36))
        w=U(.47,1.09)
        block(a,x,y,-.07,w,w*U(.47,.86),U(.41,.98)*(1.08-.14*abs(x+.73)),U(-.55,.18),pick([0,4,12,14]),True,8,U(-.23,.14),.26,pick([1,14,0]))
    av=a.tree()
    # Sorted by runout. The longest side follows the crescent at the foot.
    for i in range(168):
        t=U(-1.13,1.15);f=U(.38,1.)
        x=-.23+2.86*sin(t)*f;y=-.52-1.67*cos(t)*f+.11*sin(t*4)
        w=(1.34-f)*U(.15,.55);h=w*U(.23,.66)
        z=max(0.,height(av,x,y))
        block(b,x,y,z-h*U(.24,.53),w,w*U(.41,.91),h,t+U(-1.,1.),pick([0,1,1,2,4,6,12,14]),w>.34,7,.13,.14)
    bv=b.tree()
    for i in range(335):
        t=U(-1.14,1.14);f=U(.75,1.18)
        x=-.26+2.72*sin(t)*f;y=-.48-1.67*cos(t)*f+.115*sin(t*4)
        w=U(.027,.135)*(1.39-.47*f);h=w*U(.23,.56)
        z=max(0.,height(av,x,y),height(bv,x,y))
        block(c,x,y,z-h*.33,w,w*U(.5,.91),h,U(0,pi),pick([0,1,2,4,6,6,7,11,14]),False,5)
    # Detachable sweep. Dark abrasion and a tiny windrow on the outer edge.
    def arc(radius,t):
        return (.36+radius*sin(t),-1.74-radius*cos(t))
    points=[];faces=[];mats=[]
    for k in range(49):
        t=-.85+k*.036
        edge=.008+.047*math.sin(pi*k/48)**.58
        for j,q in enumerate([-.94,-.76,.66,1.45]):
            x,y=arc(.996+q*edge+U(-.003,.003),t)
            points += [(x,y,-.005),(x,y,[.003,.006,.007,.013][j])]
        if k:
            for j in range(3):
                i=k*8+j*2
                faces += [(i-7,i+1,i+3,i-5),(i-8,i-6,i+2,i)]
                mats += [[7,13,6][j],13]
            i=k*8
            faces += [(i-8,i,i+1,i-7),(i-2,i-1,i+7,i+6)]
            mats += [7,6]
    for j in range(0,6,2):
        k=384+j
        faces.extend([(j,j+1,j+3,j+2),(k,k+2,k+3,k+1)]);mats.extend([7,6])
    d.add(points,faces,mats)
    for i in range(73):
        t=U(-.81,.86);x,y=arc(U(1.047,1.16),t)
        w=U(.016,.049)
        block(d,x,y,-.008,w,w*.6,w*.6,t,pick([1,6,7,11]),False,5)
    for data,tag in [(a,'Bench'),(b,'Fall'),(c,'Gravel'),(d,'Sweep')]:data.finish('G03_'+tag)

def sill():
    a,b=Batch(),Batch()
    # Gate: two shoulders, central shallow gap below the fracture.
    for sign in (-1,1):
        for j in range(5):
            x=sign*(.7+.34*j);y=-.25-.18*cos(j*1.14)
            w=U(1.05,1.43)
            block(a,x,y,-.154,w,U(.78,1.34),(.51+.32*sin(j*.91+1.))*U(.94,1.14),sign*.17, pick([0,1,14,12]),True,9,sign*.15,.22,14)
            block(a,x*.9,y-.43,-.124,w*.89,.82,U(.21,.41),sign*.17,13,True,8,sign*.23,.21,1)
    block(a,.08,-.32,-.13,1.85,.89,.236,.13,1,True,9,-.08,.24,2)
    rock=a.tree()
    for j in range(115):
        x=U(-2.51,2.51);y=U(-.94,-1.47)+.17*abs(x-.24)
        w=U(.024,.19)
        if abs(x)<.44:w*=.47
        z=height(rock,x,y)
        block(b,x,y,max(0.,z)-.14*w,w,w*U(.33,.9),w*.41,U(-.64,.48),pick([0,1,2,6,14,12]),False,6)
    a.finish('G01_Sill');b.finish('G01_Chips')
def tide():
    a,b=Batch(),Batch()
    # At zero the old path meets the rim. Lake level -0.415 m.
    for j in range(14):
        x=(j-6.5)*.352
        y=-.35+.19*sin(x*2.35)+.12*sin(5.2*x)
        w=U(.65,1.22)
        block(a,x,y,-.776,w,U(.76,1.05),U(.75,.91),U(-.49,.1),8,True,9,U(-.04,.046),.091,pick([0,8,12,13]),True)
        block(a,x+.16,y-.43,-.93,w*.9,U(.61,.96),U(.52,.77),U(-.33,.35),9,True,7,-.034,.13,8,True)
    base=a.tree()
    for i in range(158):
        x=U(-2.43,2.43);y=U(-1.06,.04)+.21*sin(x*2.35)
        z=height(base,x,y)
        if z==0. or z<-.54:continue
        w=U(.05,.241)
        block(b,x,y,z-.146*w,w,w*U(.41,.84),w*.47,U(-.53,.1),pick([8,12,13] if z>-.06 else [3,9]),False,7,.13,.06,wet=True)
    a.finish('G02_Shelf');b.finish('G02_Fragments')
def calibration():
    vs=[(x,y,z) for z in [0,1] for x,y in [(-.5,-.5),(.5,-.5),(.5,.5),(-.5,.5)]]
    fs=[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
    a=Batch();a.add(vs,fs,[1,7,10,3,0,4]);a.finish('METRE')
def make(code):
    global collection
    start=time.monotonic()
    random.seed(2600+int(code[-2:]))
    collection=bpy.data.collections.new(code)
    sc.collection.children.link(collection)
    builders[code]()
    bpy.context.view_layer.update()
    objs=list(collection.objects)
    allv=[v.co for ob in objs for v in ob.data.vertices]
    lo=[min(v[k] for v in allv) for k in range(3)]
    hi=[max(v[k] for v in allv) for k in range(3)]
    sizes=[round(b-a,5) for a,b in zip(lo,hi)]
    details={'dimensions':sizes,'minimum':lo,'maximum':hi,'triangles':sum(len(o.data.polygons) for o in objs),
             'parts':{o.name:int(o['stone_count']) for o in objs},'seed':2600+int(code[-2:])}
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:o.select_set(True)
    bpy.context.view_layer.objects.active=objs[0]
    bpy.ops.export_scene.gltf(filepath=str(DEST/(code+'.glb')),export_format='GLB',use_selection=True,
                              export_yup=True,export_extras=True,export_animations=False,export_tangents=True)
    details['build_seconds']=round(time.monotonic()-start,3)
    print('BUILD',code,details)
    return details
builders={'G01':sill,'G02':tide,'G03':spill,'M01':calibration}
if any(code not in builders for code in PARTS):
    extra=Path(__file__).with_name('outcrop.py')
    exec(compile(extra.read_text(encoding='utf-8-sig'),str(extra),'exec'))
log={}
for ix,code in enumerate(PARTS):
    log[code]=make(code)
    # Display the sources on a worktable. Exports remain at the origin.
    for obj in collection.objects:obj.location.x=ix*7
(DEST/'stones.json').write_text(json.dumps(log,indent=2),encoding='utf-8')
sc.render.image_settings.file_format='PNG'
for pos,power,tint,rad in [((-3.5,-4,6),740,(1,.86,.72),4),((1,2,4.2),540,(.62,.8,1.),3.8)]:
    obj=bpy.data.objects.new('Broad light',bpy.data.lights.new('Softbox','AREA'))
    sc.collection.objects.link(obj)
    obj.location=pos;obj.rotation_euler=(Vector((0,-1,.1))-Vector(pos)).to_track_quat('-Z','Y').to_euler()
    obj.data.energy=power;obj.data.color=tint;obj.data.shape='DISK';obj.data.size=rad
cam=bpy.data.objects.new('Review',bpy.data.cameras.new('Review'))
sc.collection.objects.link(cam);sc.camera=cam
cam.data.type='ORTHO';cam.data.ortho_scale=6.9;cam.location=(3,-9,5.1)
cam.rotation_euler=(Vector((0,-1.2,.17))-cam.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.wm.save_as_mainfile(filepath=str(DEST/'Strata.blend'))

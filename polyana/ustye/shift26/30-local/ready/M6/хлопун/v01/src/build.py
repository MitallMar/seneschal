"""M6 Clapper. Original 5 hinged lids on a single rooted colony, metre scale."""
import bpy,bmesh,sys,math,random,json,time
from pathlib import Path
from mathutils import Vector as V,Quaternion as Q
from math import sin,cos,tau,pi,sqrt
t0=time.monotonic()
d=Path(sys.argv[-1]);d.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.unit_settings.system='METRIC';s.render.fps=30
R=.286;H=.616
ANGLE=math.radians(94.0)
NARROW=.585
X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
VTX=[];FACES=[];COL=[];GROUPS=[];LANDMARKS=[]
RNG=random.Random(6526)
def rgb(code):
    return [c/12.92 if c<=.04045 else ((c+.055)/1.055)**2.4 for c in [i/255 for i in bytes.fromhex(code)]]
def shade(code,pos,k=1):
    x,y,z=pos
    n=.86+.13*sin(52*x+43*y-28*z)+.07*cos(118*x-51*y+96*z)+RNG.uniform(-.041,.09)
    return tuple(min(1.,v*max(.18,k*n)) for v in rgb(code))+(1.,)
def vertex(p,bone=0):
    VTX.append(V(p));GROUPS.append(bone);return len(VTX)-1
def face(indices,code,k=1):
    FACES.append(tuple(indices))
    COL.append([shade(code,VTX[i],k) for i in indices])
def strip(a,b,c,k=1):
    for i in range(len(a)):
        j=(i+1)%len(a)
        face([a[i],a[j],b[j],b[i]],c[i] if isinstance(c,list) else c,k)
def cap(row,point,code,bone=0):
    i=vertex(point,bone)
    for k,j in enumerate(row):face([i,j,row[(k+1)%len(row)]],code)
def direction(i):
    a=math.radians(-18)+tau*i/5
    return V((sin(a),-cos(a),0))
def base():
    # Rounded mineral cup. The inside descends to an opaque, recessed throat.
    edges=[(.306,.002,'504037'),(.46,.036,'786552'),(.508,.17,'988267'),(.487,.30,'b49b79'),(.507,.385,'80644e'),(.54,.412,'d5b994'),(.49,.497,'ae8d6a'),(.412,.532,'cbb692'),(.336,.554,'8f5342'),(.291,.595,'782b30'),(.266,.613,'a54945'),(.236,.603,'762c31'),(.204,.531,'491825'),(.178,.306,'2c111b'),(.113,.24,'1e1018')]
    rows=[]
    for j,(r,z,mat) in enumerate(edges):
        row=[]
        for i in range(60):
            a=tau*i/60
            relief=1+.026*sin(5*a+.7)+.018*sin(9*a)+(.042 if j<9 else .064)*(-1 if i%2 else 1)
            row.append(vertex((r*cos(a)*relief,r*sin(a)*relief,z+(0 if j==0 else .009*sin(7*a+j*.61)))))
        if rows:strip(rows[-1],row,[mat if i%2 else mat for i in range(60)])
        rows.append(row)
    cap(rows[0],(0,0,.002),'45382f');cap(rows[-1],(0,0,.232),'130e14')
    # Five blunt root buttresses, cut flat against the ground.
    for i in range(5):
        e=direction(i+.475);t=Z.cross(e)
        profile=[(.194,.134,.185),(.326,.213,.232),(.448,.205,.226),(.594,.185,.165),(.727,.134,.095),(.798,.108,.072),(.847,.044,.038)]
        rows=[]
        for j,(x,w,h) in enumerate(profile):
            row=[]
            for n in range(12):
                a=tau*n/12
                u=math.copysign(abs(cos(a))**.81,cos(a))
                v=math.copysign(abs(sin(a))**.77,sin(a))
                zz=max(0.,h*(.80+v))
                if n in (8,9,10):zz=0.
                row.append(vertex(e*x+t*(w*u+.013*sin(j+i*.6))+Z*zz))
            if rows:
                strip(rows[-1],row,['927456','a48566','c2a581','ceb895','b49475','a7896b','8e765d','6c5345','654c40','735948','775d49','896d55'])
            rows.append(row)
        cap(rows[0],e*.166+Z*.13,'765942');cap(rows[-1],e*.858+Z*.034,'a0886d')
# Distance along blade, half width, height of the feeding bed, upturn at edge, thickness of the plate.
PROFILE=[(-.039,.139,.569,.032,.104),(0.,.179,.588,.043,.144),(.088,.222,.563,.081,.152),(.17,.279,.518,.103,.15),(.28,.329,.474,.109,.157),(.415,.349,.476,.107,.166),(.517,.309,.517,.106,.161),(.625,.235,.599,.086,.146),(.713,.163,.672,.074,.111),(.782,.089,.743,.053,.087),(.832,.037,.801,.018,.062)]
def section(x):
    for a,b in zip(PROFILE,PROFILE[1:]):
        if x<=b[0]+1e-8:
            f=min(1.,max(0.,(x-a[0])/(b[0]-a[0])))
            return [a[i]+(b[i]-a[i])*f for i in (1,2,3,4)]
    return PROFILE[-1][1:]
def petal(i):
    e=direction(i);u=Z.cross(e)
    bone=i+1
    def p(x,w,z):
        # Bound each solid to its own 72 degree sector both flat and folded.
        r=(R+x*math.cos(ANGLE)-(z-H)*math.sin(ANGLE))
        bound=min(R+x,r/NARROW)*.705
        w=math.copysign(min(abs(w),max(.002,bound)),w)
        return e*(R+x)+u*w+Z*z
    # Deep wine bed, crushed chalk rim and irregular stepped outer plate.
    top=[-1.,-.91,-.80,-.69,-.55,-.39,-.24,-.11,0.,.11,.24,.39,.55,.69,.80,.91,1.]
    rest=[(.97,.22),(.94,.38),(.96,.43),(.91,.59),(.76,.80),(.58,.88),(.30,.96),(0.,1.),(-.30,.96),(-.58,.88),(-.76,.80),(-.91,.59),(-.96,.43),(-.94,.38),(-.97,.22)]
    colors=['e9d8b8','d6bea0','a84b47','91393e','822e36','792633','6f2431','531525','531525','712233','792633','822e36','91393e','a84b47','d6bea0','e9d8b8']+['c8ac89','ae9071','896b53','d0b38c','b69b7a','a38263','c5a783','c5ac8d','b69b78','b69b78','a38263','c5a783','d0b38c','896b53','ae9071','c8ac89']
    rows=[]
    for j,(x,w,z,lip,h) in enumerate(PROFILE):
        row=[]
        for k,r in enumerate(top):
            zz=z+lip*abs(r)**1.4+.004*sin(3.1*j+5*r+i)*abs(r)
            row.append(vertex(p(x,w*r,zz),bone))
        for r,v in rest:
            zz=z+lip*(1-v)-h*v+.007*sin(9*r+2.17*j+i*.45)
            row.append(vertex(p(x,w*r*(1+.015*sin(j+9*r)),zz),bone))
        if rows:strip(rows[-1],row,colors,.79 if j==1 else 1.)
        rows.append(row)
    cap(rows[0],p(-.059,0,.50),'6d2430',bone)
    cap(rows[-1],p(.844,0,.817),'d8c29e',bone)
    LANDMARKS.append(len(VTX)-1)
    # Three broad herringbone tooth ridges cut across the wine gills.
    for j,(root,tip,width,hue) in enumerate([(.174,.442,.029,'d8bc90'),(.274,.625,.034,'f1dcb4'),(.425,.761,.025,'e1c59e')]):
        for side in (-1,1):
            rows=[]
            for k in range(15):
                f=k/14
                t=root+(tip-root)*f
                w,z,lip,h=section(t)
                r=side*(.06+.636*f**.89)
                y=r*w
                base_z=z+lip*abs(r)**1.4
                a=math.sin(math.pi*f)**.48
                ww=width*(.23+.82*a)
                hh=(.034+.033*(k%2))*(.36+.84*a)
                points=[(t-.38*ww,y-side*.82*ww,base_z-.011),(t-.67*ww,y+side*.79*ww,base_z-.011),(t-.59*ww,y+side*.66*ww,base_z+.018),(t+.013,y+side*.006,base_z+hh),(t+.35*ww,y-side*.69*ww,base_z+.014)]
                row=[vertex(p(a1,b,c),bone) for a1,b,c in points]
                if rows:strip(rows[-1],row,['8f4e3b','b2805e',hue,'e0b988','b9835c'],.95 if k%2 else 1.08)
                rows.append(row)
            face(rows[0],'9d654d');face(rows[-1],'c99e77')
def pulse(t):return t*t*(3-2*t)
def smooth(t):return pulse(max(0.,min(1.,t)))
def shape(name,f):
    if name=='M6_Wait':return math.radians(3.2)*(.5-.5*cos(tau*f/60)),1.
    rise=smooth(f/15)
    preload=smooth((f-15)/12)
    hit=smooth((f-27)/6)
    release=smooth((f-63)/27)
    angle=(math.radians(18*rise+3*preload)*(1-hit)+ANGLE*hit)*(1-release)
    return angle,1.-(1.-NARROW)*hit*(1-release)
base()
for i in range(5):petal(i)
# Raise only the upper crown to hit the nominal 0.88 m rim, keeping every root pad planted.
lift=.88-max(p.z for p in VTX)
for p in VTX:p.z+=lift*smooth((p.z-.18)/.21)
H+=lift
mesh=bpy.data.meshes.new('M6_Surface')
mesh.from_pydata(VTX,[],FACES);assert not mesh.validate()
a=mesh.color_attributes.new(name='Pigment',type='FLOAT_COLOR',domain='CORNER')
for p,colors in zip(mesh.polygons,COL,strict=True):
    for k,color in zip(p.loop_indices,colors,strict=True):a.data[k].color=color
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
bmesh.ops.triangulate(bm,faces=[f for f in bm.faces if len(f.verts)>4])
assert all(e.is_manifold for e in bm.edges)
bm.to_mesh(mesh);bm.free();mesh.update();mesh.calc_loop_triangles()
assert all((VTX[i]-v.co).length<1e-6 for i,v in enumerate(mesh.vertices))
ob=bpy.data.objects.new('M6_Surface',mesh);s.collection.objects.link(ob)
mat=bpy.data.materials.new('M6_LimeAndWine');mat.use_nodes=True;mat.use_backface_culling=True
bs=mat.node_tree.nodes.get('Principled BSDF');bs.inputs['Roughness'].default_value=.817
node=mat.node_tree.nodes.new('ShaderNodeVertexColor');node.layer_name='Pigment'
mat.node_tree.links.new(node.outputs['Color'],bs.inputs['Base Color'])
mesh.materials.append(mat)
data=bpy.data.armatures.new('M6_Rig')
rig=bpy.data.objects.new('M6_Rig',data);s.collection.objects.link(rig)
bpy.context.view_layer.objects.active=rig;rig.select_set(True)
bpy.ops.object.mode_set(mode='EDIT')
names=['M6_Root']+[f'M6_Plate{i+1}' for i in range(5)]
for i,name in enumerate(names):
    b=data.edit_bones.new(name);b.use_deform=True
    if i==0:b.head=(0,0,0);b.tail=(0,.26,0)
    else:
        e=direction(i-1);b.head=e*R+Z*H;b.tail=b.head+e*.72;b.parent=data.edit_bones[names[0]]
    b.align_roll(Z)
bpy.ops.object.mode_set(mode='OBJECT')
for i,name in enumerate(names):
    grp=ob.vertex_groups.new(name=name)
    grp.add([j for j,k in enumerate(GROUPS) if k==i],1.,'REPLACE')
ob.parent=rig
mod=ob.modifiers.new('M6_Crown','ARMATURE');mod.object=rig
rig.show_in_front=True;data.display_type='STICK'
rig.animation_data_create()
acts={}
for name,count in [('M6_Wait',60),('M6_Snap',90)]:
    act=bpy.data.actions.new(name);act.use_fake_user=True
    rig.animation_data.action=act
    for frame in range(count+1):
        angle,width=shape(name,frame)
        for i,b in enumerate(rig.pose.bones):
            b.rotation_mode='QUATERNION'
            b.rotation_quaternion=Q(X,angle if i else 0.)
            b.scale=(width if i else 1.,1.,1.)
            for key in ('location','scale','rotation_quaternion'):b.keyframe_insert(key,frame=frame+1,group=b.name)
    acts[name]=act
rig.animation_data.action=acts['M6_Wait']
s.frame_start=1;s.frame_end=61;s.frame_set(1)
bpy.ops.object.select_all(action='SELECT')
bpy.context.view_layer.update()
meta=dict(vertices=len(VTX),triangles=len(mesh.loop_triangles),dimensions=list(ob.dimensions),closed_angle=94,rig=names,anchors=LANDMARKS,seconds=time.monotonic()-t0)
with (d/'build.json').open('x') as out:json.dump(meta,out,indent=2)
bpy.ops.wm.save_as_mainfile(filepath=str(d/'M6.blend'),compress=True)
bpy.ops.export_scene.gltf(filepath=str(d/'M6.glb'),export_format='GLB',use_selection=True,export_yup=True,export_vertex_color='ACTIVE',export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_force_sampling=True,export_optimize_animation_size=False,export_reset_pose_bones=True,export_anim_slide_to_zero=True,export_materials='EXPORT')
print('BUILT',meta)

"""M4 · blind sail. Original rig and a double-surfaced membrane in Blender metres."""
from pathlib import Path
import math,sys,random,json
from math import sin,cos,pi,tau,sqrt
import bpy,bmesh
from mathutils import Vector as V,Quaternion
D=Path(sys.argv[-1]);D.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.fps=30
sc.unit_settings.system='METRIC'
sc.render.threads_mode='FIXED'
sc.render.threads=2
random.seed(4802)
vs=[];faces=[];colours=[];uvs=[];weights=[]
bones={'Keel':((0,0,0),None)}
for side in [-1,1]:
    def name(k):return k+('_L' if side>0 else '_R')
    for key,start,parent in [('Arm',.10,'Keel'),('Elbow',.71,name('Arm')),('Ray',1.31,name('Elbow'))]:
        bones[name(key)]=((side*start,-.31,0),parent)
    bones[name('Grip')]=((side*.17,-.50,-.05),'Keel')
    bones[name('Claw')]=((side*.28,-1.0,-.17),name('Grip'))
    bones[name('Cup')]=((side*.17,-.53,.1),'Keel')
bones['Tail']=((0,.44,0),'Keel')
def wing(x):
    k='_L' if x>0 else '_R'
    x=abs(x)
    joints=[('Keel','Arm'+k,.134,.112),('Arm'+k,'Elbow'+k,.71,.24),('Elbow'+k,'Ray'+k,1.31,.21)]
    for a,b,orig,rad in joints:
        if x<orig-rad:return {a:1}
        if x<orig+rad:
            t=(x-orig+rad)/(rad*2)
            return {a:1-t,b:t}
    return {'Ray'+k:1}
def rgb(hex,mul=1.):
    return [min(1.,((int(hex[i:i+2],16)/255+.055)/1.055)**2.4*mul) for i in [0,2,4]]+[1.]
def vertex(p,hex,w,uv=(0,0),mul=1.):
    vs.append(V(p));colours.append(rgb(hex,mul));weights.append({w:1} if isinstance(w,str) else w);uvs.append(uv);return len(vs)-1
def face(*f):
    faces.append(f)
def rings(loops,cap=True):
    n=len(loops[0])
    for a,b in zip(loops,loops[1:]):
        for i in range(n):j=(i+1)%n;face(a[i],a[j],b[j],b[i])
    if cap:face(*reversed(loops[0]));face(*loops[-1])
def tube(spine,radii,hex,bone,edges=9):
    loops=[]
    for i,q in enumerate(spine):
        p=V(q)
        d=(V(spine[min(i+1,len(spine)-1)])-V(spine[max(i-1,0)])).normalized()
        a=d.cross(V((0,0,1)) if abs(d.z)<.92 else V((0,1,0))).normalized()
        if i:
            a=(prev-d*prev.dot(d)).normalized()
        prev=a;b=d.cross(a)
        thin,high=(radii[i],radii[i]) if isinstance(radii[i],(int,float)) else radii[i]
        h=hex[i] if isinstance(hex,list) else hex
        wt=bone[i] if isinstance(bone,list) else bone
        loops.append([vertex(p+a*(thin*cos(j*tau/edges))+b*(high*sin(j*tau/edges)),h,wt,(j/edges,i/(len(spine)-1)),.86+.25*sin(j*tau/edges)) for j in range(edges)])
    rings(loops)
def profile(x,y):
    # x from root to tip. y runs from the leading spar to the trailing edge.
    lead=-.76+.74*x-.095*sin(pi*x)+.025*sin(2*pi*x)
    trail=1.026-.87*x+.117*sin(pi*x)+.036*cos(3*pi*x)
    z=.025+.132*sin(pi*x)-.064*x+.085*sin(pi*y)-.103*y
    z+=.018*sin(y*pi*8+.47*x)*sin(pi*y)**.75
    return (lead+(trail-lead)*y,z)
for d in (-1,1):
    tag='_L' if d>0 else '_R'
    loops=[]
    xs=[0,.052,.11,.18,.245,.31,.38,.45,.52,.59,.65,.71,.77,.81,.846,.873,.90,.93,.966,.985,1.]
    for j,t in enumerate(xs):
        arr=[]
        x=d*(.045+t*1.755)
        for side in [1,-1]:
            for k in (range(25) if side==1 else range(24,-1,-1)):
                u=k/24.
                y,z=profile(t,u)
                z+=side*(.014+.031*(1-t)*sin(pi*u))
                if side==1:
                    h='303d59'
                    if t>.879-.051*sin(pi*u):h='bc643b' if j<19 else 'e79752'
                    elif k==0 or k==24:h='1b2234'
                    elif t>.80-.042*sin(pi*u):h='182536'
                else:h='925033' if k not in [0,1,23,24] else 'd38b4e'
                shade=(.74+.23*sin(pi*t)+.18*cos(u*26.)+.11*sin(64.*u+t*2))*random.uniform(.91,1.09)
                if side<0:shade*=.87
                arr.append(vertex((x,y,z),h,wing(x),(t,u),shade))
        loops.append(arr)
    rings(loops)
    for num,v in enumerate([0.,.21,.43,.69,.897,.991]):
        points=[];w=[];r=[]
        for t in xs[:-2]:
            x=d*(.045+t*1.755)
            u=max(0.,min(1.,v*(.32+.68*t)+.053*(1-t)))
            y,z=profile(t,u)
            points.append((x,y,z+.016+.031*(1-t)*sin(pi*u)))
            w.append(wing(x));r.append((.044 if num==0 else .024)*(1.-.86*t))
        tube(points,r,'293042' if num else '1c222f',w,6)
    # Folded amber ear cup, recessed centre and dark base.
    root=V((d*.162,-.52,.092));axis=V((d*.45,-.66,.84)).normalized()
    ex=axis.cross(V((0,1,0))).normalized();ey=axis.cross(ex)
    loops=[]
    for radius,depth,col in [(.053,-.073,'22283a'),(.117,.017,'814426'),(.132,.126,'d68c54'),(.117,.148,'ffbe77'),(.092,.127,'b76538'),(.056,.078,'86402a'),(.028,.052,'552616'),(.006,.05,'351b17')]:
        loops.append([vertex(root+axis*depth+ex*(cos(i*tau/18)*radius)+ey*(sin(i*tau/18)*radius*1.1),col,'Cup'+tag,(i/18,depth+.2)) for i in range(18)])
    rings(loops)
    tube([(d*.1,-.38,-.055),(d*.18,-.56,-.107),(d*.22,-.72,-.179),(d*.263,-.952,-.206),(d*.28,-1.036,-.205)],
         [.069,.116,.099,.085,.057],'25334b','Grip'+tag,12)
    for bias in [-1,1]:
        tube([(d*.28,-.968,-.198),(d*.28+bias*.049,-1.041,-.204),(d*.28+bias*.08,-1.13,-.219),(d*.28+bias*.07,-1.206,-.241),(d*.28+bias*.037,-1.26,-.306)],
          [.054,.059,.042,.026,.004],['493736','aa7953','d2b185','dfc9a1','ffe0aa'],'Claw'+tag,8)
tube([(0,-.967,.004),(0,-.922,.02),(0,-.82,.045),(0,-.71,.057),(0,-.53,.043),(0,-.25,.019),(0,.14,.012),(0,.51,.025),(0,.81,.01),(0,1.06,.024),(0,1.144,.041)],
    [.017,.071,(.121,.092),(.147,.14),(.196,.158),(.175,.133),(.146,.124),(.106,.092),(.064,.061),.035,.004],
    ['472f2d','392e33','263347','2c3545','384155','354158','293449','2e394d','22283d','222634','242635'],
    ['Keel']*7+[{'Keel':.46,'Tail':.54}]+['Tail']*3,16)
tube([(0,y,z) for y,z in [(-.752,.18),(-.49,.212),(-.22,.168),(.12,.15),(.48,.131),(.79,.072),(1.077,.052)]],
     [.005,.021,.022,.021,.016,.009,.003],'ce8450',['Keel']*4+[{'Keel':.46,'Tail':.54}]+['Tail']*2,8)
mesh=bpy.data.meshes.new('Silk and cartilage')
mesh.from_pydata(vs,[],faces);mesh.update()
bm=bmesh.new();bm.from_mesh(mesh)
bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
assert all(e.is_contiguous and e.is_manifold for e in bm.edges)
bm.to_mesh(mesh);bm.free()
assert len(mesh.vertices)==len(vs)
for i,v in enumerate(mesh.vertices):
    assert (v.co-vs[i]).length<1e-6
att=mesh.color_attributes.new(name='Plumage',type='FLOAT_COLOR',domain='POINT')
for t,c in zip(att.data,colours):t.color=c
mesh.color_attributes.active_color=att
tex=mesh.uv_layers.new(name='Local')
for loop in mesh.loops:tex.data[loop.index].uv=uvs[loop.vertex_index]
mat=bpy.data.materials.new('Indigo sail')
mat.use_nodes=True
p=mat.node_tree.nodes.get('Principled BSDF')
p.inputs['Roughness'].default_value=.73
col=mat.node_tree.nodes.new('ShaderNodeVertexColor');col.layer_name='Plumage'
mat.node_tree.links.new(col.outputs['Color'],p.inputs['Base Color'])
mesh.materials.append(mat)
body=bpy.data.objects.new('M4_Foil',mesh);sc.collection.objects.link(body)
for p in mesh.polygons:p.use_smooth=len(p.vertices)==4
arm=bpy.data.armatures.new('Scaffold');rig=bpy.data.objects.new('M4_Rig',arm)
sc.collection.objects.link(rig);bpy.context.view_layer.objects.active=rig
bpy.ops.object.mode_set(mode='EDIT')
for k,(point,parent) in bones.items():
    b=arm.edit_bones.new(k);b.head=point;b.tail=V(point)+V((0,.16,0))
    if parent:b.parent=arm.edit_bones[parent]
bpy.ops.object.mode_set(mode='OBJECT')
for k in bones:body.vertex_groups.new(name=k)
for i,ww in enumerate(weights):
    for k,f in ww.items():body.vertex_groups[k].add([i],f,'REPLACE')
body.parent=rig;body.modifiers.new('Motion','ARMATURE').object=rig
rig.animation_data_create()
def ramp(a,b,t):
    v=max(0.,min(1.,(t-a)/(b-a)))
    return v*v*(3-2*v)
def pose(scene,t):
    wait=scene=='M4_Wait'
    q=0 if wait else ramp(.55,1.33,t)-ramp(2.06,3.15,t)
    tuck=0 if wait else ramp(.82,1.35,t)-ramp(1.95,2.4,t)
    stretch=0 if wait else ramp(.0,.54,t)-ramp(.82,1.31,t)
    wave=sin(pi*t) if wait else 0
    dive=0 if wait else ramp(.3,.87,t)-ramp(1.02,1.38,t)
    rise=0 if wait else ramp(1.92,2.17,t)-ramp(2.64,3.18,t)
    # Shoulder arc, lag at elbow and wrist, then a soft enclosing cup.
    for k,p in rig.pose.bones.items():
        p.location=(0,0,0)
        rot=0;axis=(0,1,0)
        d=-1 if k.endswith('_R') else 1
        if k=='Keel':
            p.location=(0,0,2.48+.071*wave+.15*stretch-1.866*q)
            axis=(1,0,0);rot=.185*dive-.19*rise
        if k=='Tail':axis=(1,0,0);rot=.11*wave-.25*dive+.21*rise
        if k.startswith('Arm'):rot=d*(.16+.185*wave-.27*stretch-.26*rise-.118*tuck)
        if k.startswith('Elbow'):rot=d*(-.15+.056*wave+.10*stretch+.266*tuck+.04*rise)
        if k.startswith('Ray'):rot=d*(.073+.124*wave-.086*stretch+.355*tuck+.24*rise)
        if k.startswith('Cup'):axis=(0,0,1);rot=.123*wave+d*.207*stretch
        if k.startswith('Grip'):axis=(1,0,0);rot=.16*wave+.29*stretch+.25*q
        if k.startswith('Claw'):axis=(1,0,0);rot=.16+.18*tuck
        p.rotation_mode='QUATERNION'
        p.rotation_quaternion=Quaternion(axis,rot)
def animate(clip,n):
    act=bpy.data.actions.new(clip);act.use_fake_user=True
    rig.animation_data.action=act
    for i in range(n+1):
        pose(clip,i/30)
        for k,bone in rig.pose.bones.items():
            for kind in ('rotation_quaternion','location'):bone.keyframe_insert(kind,frame=i+1,group=k)
    for layer in act.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for p in curve.keyframe_points:p.interpolation='LINEAR'
    rig.animation_data.action=None
    return act
first=animate('M4_Wait',60)
animate('M4_Cover',96)
rig.animation_data.action=first
sc.frame_start=1;sc.frame_end=61;sc.frame_set(1)
bpy.ops.wm.save_as_mainfile(filepath=str(D/'M4.blend'))
bpy.ops.export_scene.gltf(filepath=str(D/'M4.glb'),export_format='GLB',export_yup=True,export_skins=True,
     export_animations=True,export_animation_mode='ACTIONS',export_frame_range=False,export_anim_slide_to_zero=True,export_force_sampling=True,export_vertex_color='ACTIVE',export_all_vertex_colors=True)
print('MANTLE',len(vs),len(faces))

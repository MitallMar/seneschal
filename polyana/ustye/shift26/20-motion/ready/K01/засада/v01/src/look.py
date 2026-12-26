"""F01 adult ambush. Same 1.5 scale as the scene. The floor is present only for CPU stills."""
import bpy,sys,time
from pathlib import Path
from mathutils import Vector as V
from math import *
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
out=Path(bpy.data.filepath).parent
mode=sys.argv[sys.argv.index('--')+1]
rig.animation_data.action=bpy.data.actions['K01_Ambush']
rig.scale=(1.5,)*3
scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.cycles.samples=6 if mode=='test' else 10
scene.cycles.max_bounces=1;scene.cycles.use_denoising=False
scene.render.film_transparent=False
scene.render.resolution_x=720;scene.render.resolution_y=480;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.63,.65,.69,1);bg.inputs['Strength'].default_value=.31
cam=bpy.data.cameras.new('Ortho');cam.type='ORTHO';cam.ortho_scale=2.95
obj=bpy.data.objects.new(cam.name,cam);scene.collection.objects.link(obj)
scene.camera=obj
target=V((0,-.242,.32))
def area(e,p,s,col):
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=e;light.shape='DISK';light.size=s;light.color=col
    o=bpy.data.objects.new(light.name,light);scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
area(230,(-1.6,-2.1,3.8),2.75,(1,.91,.79))
area(110,(2,1.3,1.9),2.5,(.77,.86,1))
area(32,(.8,-1.7,.1),1.8,(1,.81,.67))
if mode=='ground':
    bpy.ops.mesh.primitive_plane_add(size=7,location=(0,0,-.00015))
    plane=bpy.context.object
    mat=bpy.data.materials.new('Ground');mat.use_nodes=True
    mat.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=(.155,.145,.12,1)
    plane.data.materials.append(mat)
def snap(name,direction,frame):
    scene.frame_set(frame)
    obj.location=target+V(direction).normalized()*5
    obj.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
    if tuple(direction)==(0,0,1):obj.rotation_euler=(0,0,0)
    scene.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)
start=time.perf_counter()
for i,d in enumerate([(0,-1,.23),(-.39,-1,1.16),(0,0,1)]):
    for frame in ([1,22,43] if mode=='test' else [1,16,22,38,40,43,58]):
        snap(f'Pose_{i}_{frame:02d}',d,frame)
print('CPU_STILLS',time.perf_counter()-start)

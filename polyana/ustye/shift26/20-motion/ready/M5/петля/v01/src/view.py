"""M5 Petlya. Orthographic proof, two CPU threads."""
import bpy,sys,time
from pathlib import Path
from mathutils import Vector as V
from math import *
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
out=Path(bpy.data.filepath).parent
mode=sys.argv[sys.argv.index('--')+1]
rig.animation_data.action=bpy.data.actions['M5_Wait']
rig.scale=(1,)*3
scene.render.engine='CYCLES';scene.cycles.device='CPU'
scene.render.threads_mode='FIXED';scene.render.threads=2
scene.cycles.samples=6 if mode=='test' else 10
scene.cycles.max_bounces=1;scene.cycles.use_denoising=False
scene.render.film_transparent=False
scene.render.resolution_x=640;scene.render.resolution_y=640;scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX';scene.view_settings.look='AgX - Medium High Contrast'
scene.world=bpy.data.worlds.new('Studio');scene.world.use_nodes=True
bg=scene.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.63,.65,.69,1);bg.inputs['Strength'].default_value=.31
cam=bpy.data.cameras.new('Ortho');cam.type='ORTHO';cam.ortho_scale=3.63
obj=bpy.data.objects.new(cam.name,cam);scene.collection.objects.link(obj)
scene.camera=obj
target=V((0,-.119,.47))
def area(e,p,s,col):
    light=bpy.data.lights.new('Softbox','AREA')
    light.energy=e;light.shape='DISK';light.size=s;light.color=col
    o=bpy.data.objects.new(light.name,light);scene.collection.objects.link(o)
    o.location=p;o.rotation_euler=(target-o.location).to_track_quat('-Z','Y').to_euler()
area(380,(-1.6,-2.1,4.6),2.75,(1,.91,.79))
area(150,(2,1.3,3.4),2.5,(.77,.86,1))
area(45,(.8,-2.4,.15),1.8,(1,.81,.67))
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
iso=(.682,-.731,1.15)
if mode=='test':
    for act,frame in [('Wait',1),('Loop',46),('Loop',90),('Loop',109),('Loop',125)]:
        rig.animation_data.action=bpy.data.actions['M5_'+act]
        for j,d in enumerate([iso,(0,0,1)]):
            snap(f'{act}_{j}_{frame:02d}',d,frame)
else:
    for act,frames in [('Wait',[1,25,49,73,97]),('Loop',[1,17,39,58,77,91,104,111,125,137,156,169,193])]:
        rig.animation_data.action=bpy.data.actions['M5_'+act]
        for j,d in enumerate([iso,(0,0,1)]):
            for frame in frames:snap(f'{act}_{j}_{frame:02d}',d,frame)
    for act,frame in [('Wait',1),('Loop',39),('Loop',111),('Loop',125)]:
        rig.animation_data.action=bpy.data.actions['M5_'+act]
        for j,d in enumerate([(0,-1,.03),(-1,0,0),(0,1,0),(1,0,0),(0,0,-1)]):
            snap(f'{act}_{j+2}_{frame:02d}',d,frame)
print('CPU_STILLS',time.perf_counter()-start)

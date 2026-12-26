from pathlib import Path
import bpy,sys,math,json,time
from mathutils import Vector as V
d=Path(sys.argv[-1]);start=time.monotonic()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(d/'M6.glb'))
ob=bpy.data.objects['M6_Surface'];rig=bpy.data.objects['M6_Rig']
for o in s.objects:
    if o.type=='MESH' and o!=ob:o.hide_render=True
s.render.engine='CYCLES';s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=2
s.cycles.samples=6;s.cycles.max_bounces=1;s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=False
s.render.resolution_x=660;s.render.resolution_y=496;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.film_transparent=False;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Slate');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.24,.275,.31,1);bg.inputs['Strength'].default_value=.55
cam=bpy.data.cameras.new('Meter');cam.type='ORTHO'
co=bpy.data.objects.new('Camera',cam);s.collection.objects.link(co);s.camera=co
def area(name,loc,watts,size,color):
    l=bpy.data.lights.new(name,'AREA');l.energy=watts;l.color=color;l.shape='DISK';l.size=size
    o=bpy.data.objects.new(name,l);s.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(V((0,0,.32))-o.location).to_track_quat('-Z','Y').to_euler()
area('Key',(-1.6,-2.1,3.8),245,2.4,(1.,.91,.8))
area('Back',(2,1.3,1.9),115,1.9,(.72,.86,1))
area('Bounce',(.8,-1.7,.1),23,1.8,(1,.81,.67))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
floor=bpy.context.object
fm=bpy.data.materials.new('Stone');fm.use_nodes=True
bs=fm.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.085,.094,.1,1);bs.inputs['Roughness'].default_value=.92
floor.data.materials.append(fm)
views=d/'views';views.mkdir()
def shot(key,frame,direction,span=3.23,target=(0,0,.56),action='M6_Snap'):
    rig.animation_data.action=bpy.data.actions[action]
    s.frame_set(frame)
    cam.ortho_scale=span
    co.location=V(target)+V(direction).normalized()*5
    co.rotation_euler=(-V(direction)).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    s.render.filepath=str(views/(key+'.png'))
    bpy.ops.render.render(write_still=True)
    print(key,flush=True)
camera=(0,-.65606,.75471)
shot('01_ready',0,camera)
shot('02_bud',42,camera)
shot('03_warn',24,camera)
shot('04_close',30,camera)
shot('05_back',78,camera)
shot('06_loop',30,camera,action='M6_Wait')
shot('07_teeth',0,(.59,-1,.71),1.32,(.28,-.35,.518))
shot('08_base',0,(.37,-1,.19),2.71,(0,0,.44))
print('COMPLETE',time.monotonic()-start)

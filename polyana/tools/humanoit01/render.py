"""Blender 5.2 controlled renders and deformation tests for Cinder GLBs.
Use the files produced by inspect_blender.py. No original blend is saved here."""
import bpy as b, sys, json, math, time
from pathlib import Path
from mathutils import Vector, Matrix
from math import radians
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]); name=args[1]; views=args[2:]
tag=name+'Repeat' if 'repeat' in views else name
views=[v for v in views if v!='repeat']
dest=root/'evidence'/'cast'
dest.mkdir(exist_ok=True)
b.ops.wm.open_mainfile(filepath=str(root/'blender'/(name+'.blend')),load_ui=False)
s=b.context.scene
rig=b.data.objects['Skeleton']
assert len(rig.pose.bones)==52
meshes=[o for o in s.objects if o.type=='MESH' and o.name!='Icosphere']
if name in ('CinderAssembly','CinderPlay','CinderStreet','CinderFull'):
    assert len(meshes)==1 and len(meshes[0].data.shape_keys.key_blocks)==52
    assert len(meshes[0].material_slots)==(9 if name=='CinderStreet' else 14)
else:
    assert len(meshes)==9
    assert b.data.objects['Baked hair cards'].parent_bone=='mixamorigHead'
assert all(len(o.data.uv_layers)==1 for o in meshes)
assert all(o.find_armature()==rig for o in meshes if o.name!='Baked hair cards')
assert all(o.data.shape_keys and len(o.data.shape_keys.key_blocks)==52 for o in meshes if o.name in ['Fitted body','Left eye','Right eye','Articulated lashes','Individual brow hairs','Teeth'])
assert all(i.packed_file for i in b.data.images if i.source=='FILE' and i.name!='Render Result')
if 'Icosphere'in b.data.objects: b.data.objects['Icosphere'].hide_render=True
s.render.engine='CYCLES'
pref=b.context.preferences.addons['cycles'].preferences
pref.compute_device_type='OPTIX'
devices=pref.get_devices_for_type('OPTIX')
assert any(d.type=='OPTIX' for d in devices)
for d in devices:d.use=d.type=='OPTIX'
s.cycles.device='GPU'; s.cycles.samples=16; s.cycles.use_denoising=True
s.cycles.transparent_max_bounces=12;s.cycles.max_bounces=4
s.cycles.use_adaptive_sampling=False
s.cycles.seed=1219
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.use_persistent_data=True
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGBA'
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=0
s.world=b.data.worlds.new('Studio ambient')
s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.7,.78,.92,1)
bg.inputs[1].default_value=.44
def new(n,d):
    o=b.data.objects.new(n,d);s.collection.objects.link(o);return o
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
for n,loc,watts,col,size in [
 ('Key',(-2.2,-2.8,3.8),245,(1,.83,.68),2.6),
 ('Fill',(2.3,-1.7,2.1),100,(.7,.85,1),2.8),
 ('Rim',(1.5,1.3,3.4),280,(1,.83,.69),2)]:
    l=b.data.lights.new(n,'AREA');l.energy=watts;l.color=col;l.shape='DISK';l.size=size
    o=new(n,l);o.location=loc;aim(o,(0,0,1.10))
camera=new('Test',b.data.cameras.new('Test'))
camera.data.sensor_fit='VERTICAL';camera.data.sensor_height=24
s.camera=camera
def turn(name,axis,angle):
    pb=rig.pose.bones['mixamorig'+name]
    m=rig.matrix_world@pb.matrix;loc=m.translation.copy()
    pb.matrix=rig.matrix_world.inverted()@Matrix.Translation(loc)@Matrix.Rotation(radians(angle),4,axis)@Matrix.Translation(-loc)@m
    b.context.view_layer.update()
def pose(active):
    for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    b.context.view_layer.update()
    for o in meshes:
        if not o.data.shape_keys:continue
        for key in o.data.shape_keys.key_blocks[1:]:
            key.value=({'jawOpen':.46,'mouthSmileLeft':.26,'mouthSmileRight':.26,'eyeBlinkRight':.42}.get(key.name,0) if active else 0)
    if active:
        turn('Head','Z',22)
        turn('LeftUpLeg','X',-18);turn('RightUpLeg','X',12)
        turn('LeftLeg','X',9);turn('RightLeg','X',17)
        turn('LeftArm','X',11);turn('RightArm','X',-18)
        turn('RightForeArm','X',-23)
    b.context.view_layer.update()
def draw(view):
    # Same sensor, angle, distance, number of samples and color transform for each rig.
    close=view.startswith('head')
    stride=view.endswith('turn') or view in ['step','far','town','side']
    pose(stride)
    a={'full':-15,'step':-15,'head':0,'headturn':9,'far':-22,'town':-22,'side':83,'back':150}.get(view,0)
    distance=1.42 if close else {'town':6,'far':12}.get(view,4.2)
    aimpoint=Vector((0,-.035,1.55 if close else .855))
    camera.location=aimpoint+Vector((math.sin(radians(a))*distance,-math.cos(radians(a))*distance,0 if close else .27))
    aim(camera,aimpoint)
    camera.data.lens=82 if close else (34 if view in ['town','far'] else 52)
    s.render.resolution_x,s.render.resolution_y=(720,720) if close else ((510,690) if view in ['town','far'] else (630,900))
    s.cycles.samples=24 if close else 12
    s.render.filepath=str(dest/(tag+'-'+view+'.png'))
    t=time.monotonic();b.ops.render.render(write_still=True)
    print('HL',name,view,round(time.monotonic()-t,2),flush=True)
for view in views:draw(view)

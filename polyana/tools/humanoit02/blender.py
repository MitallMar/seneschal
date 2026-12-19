"""Isolated Blender 5.2 import, packed re-open, portrait / pose / turn checks on the assembled models."""
import bpy as b, sys, json, math, time
from pathlib import Path
from mathutils import Vector, Matrix
from math import radians
args=sys.argv[sys.argv.index('--')+1:]
root=Path(args[0]); folder=args[1]; views=args[2].split(',')
dest=root/folder/'proof'
dest.mkdir(exist_ok=True)
final=folder=='finished'
presets=json.loads(Path(__file__).with_name('residents.json').read_text(encoding='utf8'))

def prepare(name):
    global s,meshes,rig
    blend=root/'blender'/(name+'.blend')
    if not (final and blend.exists()):
        b.ops.wm.read_factory_settings(use_empty=True)
        assert 'FINISHED' in b.ops.import_scene.gltf(filepath=str(root/folder/(name+'.glb')))
        if 'Icosphere' in b.data.objects:b.data.objects['Icosphere'].hide_render=True
        b.context.view_layer.update()
        if final:
            b.ops.file.pack_all()
            b.ops.wm.save_as_mainfile(filepath=str(blend),compress=True)
    if final:
        b.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    s=b.context.scene
    rig=next(o for o in s.objects if o.type=='ARMATURE')
    assert len(rig.pose.bones)==52
    meshes=[o for o in s.objects if o.type=='MESH' and o.name!='Icosphere']
    assert len(meshes)==1
    o=meshes[0]
    assert len(o.data.shape_keys.key_blocks)==52 and len(o.data.uv_layers)==1
    assert o.find_armature()==rig
    assert all(i.packed_file for i in b.data.images if i.source=='FILE' and i.name!='Render Result')
    o.data.calc_loop_triangles()
    report=dict(name=name,materials=[a.name for a in o.data.materials],colors=[a.name for a in o.data.color_attributes],
        keys=len(o.data.shape_keys.key_blocks)-1,bones=len(rig.pose.bones),
        vertices=len(o.data.vertices),tris=len(o.data.loop_triangles),reopened=final,
        textures=len([i for i in b.data.images if i.packed_file]))
    assert report['tris']==json.loads((root/folder/(name+'-lod.json')).read_text())['newFaces']
    assert report['colors'] and len(report['materials']) in (8,9)
    (dest/(name+'.json')).write_text(json.dumps(report,indent=2))
    print('IMPORTED',report,flush=True)
    return json.loads((root/folder/(name+'.json')).read_text())
def new(n,d):
    o=b.data.objects.new(n,d);s.collection.objects.link(o);return o
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def turn(name,axis,angle):
    pb=rig.pose.bones['mixamorig'+name]
    m=rig.matrix_world@pb.matrix;loc=m.translation.copy()
    pb.matrix=rig.matrix_world.inverted()@Matrix.Translation(loc)@Matrix.Rotation(radians(angle),4,axis)@Matrix.Translation(-loc)@m
    b.context.view_layer.update()

def scene():
    global camera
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
    for n,loc,watts,col,size in [
     ('Key',(-2.2,-2.8,3.8),245,(1,.83,.68),2.6),
     ('Fill',(2.3,-1.7,2.1),100,(.7,.85,1),2.8),
     ('Rim',(1.5,1.3,3.4),280,(1,.83,.69),2)]:
        l=b.data.lights.new(n,'AREA');l.energy=watts;l.color=col;l.shape='DISK';l.size=size
        o=new(n,l);o.location=loc;aim(o,(0,0,1.10))
    camera=new('Test',b.data.cameras.new('Test'))
    camera.data.sensor_fit='VERTICAL';camera.data.sensor_height=24
    s.camera=camera

def pose(view,code):
    for pb in rig.pose.bones:pb.matrix_basis=Matrix.Identity(4)
    b.context.view_layer.update()
    for key in meshes[0].data.shape_keys.key_blocks[1:]:
        key.value=0.
    if view!='base':
        # The source rig is an A-pose. Lower the arms toward the body.
        turn('LeftArm','Y',20);turn('RightArm','Y',-20)
        turn('LeftForeArm','X',-7);turn('RightForeArm','X',-11)
        turn('LeftHand','X',3);turn('RightHand','X',3)
    if view=='full':
        turn('LeftArm','X',[2,-4,-1,3,-7,4,0,-6,3,-4][code-1])
        turn('RightArm','X',[-5,0,-4,-3,6,-3,-5,2,-3,1][code-1])
        turn('Spine1','Z',[1,-4,-2,3,4,2,-3,3,2,-3][code-1])
    if view in ['face','full','close']:
        angle=[-3,7,-4,-9,6,2,-7,7,-1,6][code-1]
        turn('Head','Z',angle)
        smile=[.32,.04,.16,.09,.18,.20,.05,.30,.03,.20][code-1]
        for key in meshes[0].data.shape_keys.key_blocks[1:]:
            key.value={'mouthSmileLeft':smile,'mouthSmileRight':smile*.87}.get(key.name,0)
    if view in ['step','side','motion']:
        turn('Head','Z',22)
        turn('LeftUpLeg','X',-18);turn('RightUpLeg','X',12)
        turn('LeftLeg','X',9);turn('RightLeg','X',17)
        turn('LeftArm','X',11);turn('RightArm','X',-18)
        turn('RightForeArm','X',-23)
        for key in meshes[0].data.shape_keys.key_blocks[1:]:
            key.value={'jawOpen':.36,'eyeBlinkLeft':.58,'eyeBlinkRight':.58}.get(key.name,0)
    b.context.view_layer.update()
def draw(view):
    code=int(name[1:3])
    close=view in ('face','head','motion','close','profile')
    pose(view,code)
    a={'full':[-10,14,-16,11,-14,9,13,-8,14,-15][code-1],'step':-14,'face':-8,'close':22,'side':85,'back':154,'profile':64}.get(view,0)
    distance=1.80 if close else 4.65
    aimpoint=Vector((0,-.045,info['eye'][1]-.027 if close else .988))
    camera.location=aimpoint+Vector((math.sin(radians(a))*distance,-math.cos(radians(a))*distance,.035 if close else .164))
    aim(camera,aimpoint)
    camera.data.lens=83 if close else 51
    s.render.resolution_x,s.render.resolution_y=((850,850) if close else (800,1440)) if final else ((480,480) if close else (442,770))
    s.cycles.samples=(24 if close else 14) if final else (10 if close else 6)
    s.render.filepath=str(dest/(name+'-'+view+'.png'))
    t=time.monotonic();b.ops.render.render(write_still=True)
    print('DONE',name,view,round(time.monotonic()-t,2),flush=True)
for name in args[3:] or [r['id'] for r in presets]:
    info=prepare(name)
    if views!=['check']:
        scene()
        for v in views:draw(v)

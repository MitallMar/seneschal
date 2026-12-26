"""Inspect the actual GLB, including removable nodes. CPU Cycles only."""
import bpy,math,sys,json,time
from pathlib import Path
from mathutils import Vector as V
p=Path(sys.argv[-1]);code=p.stem
started=time.monotonic()
d=p.parent/('framing' if 'framing' in sys.argv else 'views');d.mkdir()
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
bpy.ops.import_scene.gltf(filepath=str(p))
objects={o.name:o for o in s.objects if o.type=='MESH' and o.name.startswith(code)}
for o in s.objects:
    if o.type=='MESH' and o.name not in objects:o.hide_render=True
s.render.engine='CYCLES';s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=2
s.cycles.samples=10;s.cycles.max_bounces=2;s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=False
s.render.resolution_x=896;s.render.resolution_y=602;s.render.resolution_percentage=100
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
    return o
key=area('Key',(-1.6,-2.1,3.8),365,2.4,(1.,.86,.68))
rim=area('Back',(2,1.3,1.9),148,1.9,(.72,.86,1))
bounce=area('Bounce',(.8,-1.7,.1),23,1.8,(1,.81,.67))
bpy.ops.mesh.primitive_plane_add(size=200,location=(0,0,-.002))
floor=bpy.context.object
fm=bpy.data.materials.new('Stone');fm.use_nodes=True
bs=fm.node_tree.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(.085,.094,.1,1);bs.inputs['Roughness'].default_value=.92
floor.data.materials.append(fm)
report={}
def shoot(tag,eye,target,span,hide=(),angle=0,under=False,view=None):
    if 'framing' in sys.argv and not tag.startswith(('04_','05_')):return
    if code=='C04':objects['C04_Line'].data.shape_keys.key_blocks['Slack'].value=1 if tag=='04_part' else 0
    if code=='C01':
        lid=objects['C01_Lid'];lid.rotation_mode='XYZ';lid.rotation_euler.x=math.radians(-angle)
    for name,o in objects.items():o.hide_render=name.split('_',1)[1] in hide
    floor.hide_render=under
    if under:
        bounce.location=(.8,-1.8,-1.5);bounce.data.energy=160
        bounce.rotation_euler=(V(target)-bounce.location).to_track_quat('-Z','Y').to_euler()
    if view: s.render.resolution_x,s.render.resolution_y=view
    cam.ortho_scale=span
    co.location=V(target)+V(eye).normalized()*5
    co.rotation_euler=(-V(eye)).to_track_quat('-Z','Y').to_euler()
    bpy.context.view_layer.update()
    s.render.filepath=str(d/(tag+'.png'))
    bpy.ops.render.render(write_still=True)
    report[tag]=dict(eye=eye,target=target,span=span,hidden=hide,angle=angle)
    print(tag,flush=True)
sizes={'C01':(1.74,.32,(.167,-.26,.39),.52),'C02':(2.64,.211,(-.45,-.21,.34),.75),'C03':(2.92,.413,(.58,-.06,.61),.65),'C04':(3.58,.82,(0,-.08,1.08),.86)}
actions={'C01':(('Lock',),('Lid','Tag','Lock','Stores')),'C02':(('Roll','Pillow','Cover','Mat','Repair'),('Deck','Roll','Pillow','Cover','Mat','Repair')),'C03':(('Panel','Binding'),('Panel','Binding','Brace')),'C04':(('Signal',),('Signal','Line','Cord'))}
span,z,detail,crop=sizes[code]
target=(0,0,z)
eye=(.78,-1.45,.91)
shoot('01_complete',eye,target,span)
shoot('02_detail',(-.34,-1,.38),detail,crop)
shoot('03_reverse',(-.82,1.12,.60),target,span)
if code=='C01':
    shoot('04_open',(.51,-1,1.14),(0,.068,.59),2.56,actions[code][0],104)
    shoot('05_empty',eye,(0,.078,.558),2.56,('Lock','Stores','Tag'),104)
else:
    shoot('04_part',eye,target,span,actions[code][0])
    shoot('05_frame',eye,target,span,actions[code][1])
shoot('06_ground',(.71,-.86,1.35),target,5.25)
shoot('07_below',(.52,-.72,-1),target,span*1.35,under=True)
report['seconds']=round(time.monotonic()-started,2)
with (d/'shots.json').open('x') as out:json.dump(report,out,indent=2)
print('COMPLETE',report['seconds'])

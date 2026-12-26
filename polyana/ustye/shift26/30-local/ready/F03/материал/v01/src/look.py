"""CPU Cycles review of unchanged F03 geometry in two illuminants, both clips and the rest pose."""
import bpy,sys,json,time,math,hashlib
import numpy as np
from pathlib import Path
from mathutils import Vector
start=time.monotonic()
args=sys.argv[sys.argv.index('--')+1:]
p,d=Path(args[0]),Path(args[1])
d.mkdir(parents=True,exist_ok=False)
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.render.fps=30
bpy.ops.import_scene.gltf(filepath=str(p))
rig,=[o for o in s.objects if o.type=='ARMATURE']
body,=[o for o in s.objects if o.type=='MESH' and o.name=='F03_Surface']
assert len(rig.data.bones)==34 and len(bpy.data.actions)==3
body.data.calc_loop_triangles()
assert len(body.data.loop_triangles)==9880
for o in s.objects:
    if o.type=='MESH' and o!=body:o.hide_render=True
maps=[dict(name=i.name,space=i.colorspace_settings.name,dimensions=list(i.size),packed=bool(i.packed_file)) for i in bpy.data.images if i.packed_file]
if 'source' not in args:assert len(maps)==3 and {m['space'] for m in maps}=={'sRGB','Non-Color'}
cfg=dict(version=bpy.app.version_string,joints=len(rig.data.bones),clips={a.name:list(a.frame_range) for a in bpy.data.actions},textures=maps,shots=[])
s.render.engine='CYCLES';s.cycles.device='CPU';s.render.threads_mode='FIXED';s.render.threads=2
s.cycles.samples=12;s.cycles.max_bounces=2;s.cycles.use_denoising=True
s.cycles.denoiser='OPENIMAGEDENOISE';s.cycles.denoising_use_gpu=False
s.render.resolution_x=864;s.render.resolution_y=602;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB'
s.render.film_transparent=False;s.view_settings.view_transform='AgX';s.view_settings.look='AgX - Medium High Contrast'
s.world=bpy.data.worlds.new('Slate');s.world.use_nodes=True
bg=s.world.node_tree.nodes.get('Background')
bg.inputs['Color'].default_value=(.165,.196,.231,1)
bg.inputs['Strength'].default_value=.31
cam=bpy.data.cameras.new('Meter');cam.type='ORTHO'
co=bpy.data.objects.new('Camera',cam);s.collection.objects.link(co);s.camera=co
def area(name,loc,watts,size,color):
    l=bpy.data.lights.new(name,'AREA');l.energy=watts;l.color=color;l.shape='DISK';l.size=size
    o=bpy.data.objects.new(name,l);s.collection.objects.link(o)
    o.location=loc;o.rotation_euler=(Vector((0,-.1,.23))-o.location).to_track_quat('-Z','Y').to_euler()
    return o
key=area('Key',(-1.6,-2.1,3.8),245,2.4,(1.,.92,.8))
rim=area('Back',(2,1.3,1.9),115,1.9,(.72,.86,1))
bounce=area('Bounce',(.8,-1.7,.1),26,1.8,(1,.81,.67))
bottom=area('Below',(-.85,-.37,-2.),41,2.3,(.8,.89,1))
lamp=area('Lamp',(-1.2,-1.,.68),0,.38,(1,.57,.29))
def shoot(tag,eye,target=(0,-.10,.36),span=2.28,clip=None,frame=0,light=0):
    if clip:
        rig.data.pose_position='POSE'
        rig.animation_data.action=bpy.data.actions['F03_'+clip]
        s.frame_set(frame)
    else:rig.data.pose_position='REST'
    if light:
        key.data.energy=31;rim.data.energy=44;bounce.data.energy=8;bottom.data.energy=13
        lamp.location.x=light*1.12
        lamp.rotation_euler=(Vector((0,-.1,.23))-lamp.location).to_track_quat('-Z','Y').to_euler()
        lamp.data.energy=74
    else:
        key.data.energy=245;rim.data.energy=115;bounce.data.energy=26;bottom.data.energy=41;lamp.data.energy=0
    cam.ortho_scale=span
    co.location=Vector(target)+Vector(eye).normalized()*4.2
    co.rotation_euler=(-Vector(eye)).to_track_quat('-Z','Y').to_euler()
    if tuple(eye)==(0,0,1):co.rotation_euler=(0,0,0)
    bpy.context.view_layer.update()
    ev=body.evaluated_get(bpy.context.evaluated_depsgraph_get())
    pts=np.empty(len(ev.data.vertices)*3,np.float32);ev.data.vertices.foreach_get('co',pts)
    cfg['shots'].append(dict(tag=tag,direction=eye,span=span,clip=clip,frame=frame,lamp=light,points=hashlib.sha256(pts.tobytes()).hexdigest()))
    s.render.filepath=str(d/(tag+'.png'))
    bpy.ops.render.render(write_still=True)
    print('SHOT',tag,round(time.monotonic()-start,1),flush=True)
shoot('01_high',(-.48,-1,.58))
shoot('02_crown',(0,0,1),(0,-.085,.33),1.96)
shoot('03_under',(.24,-.6,-1),(0,-.1,.4),2.5)
shoot('04_snatch',(-.4,-1,.315),(0,-.15,.32),2.26,'Snatch',26)
shoot('05_step',(.47,-1,.53),(0,-.12,.36),2.21,'Sidestep',10)
shoot('06_lamp_left',(-.48,-1,.58),light=-1)
shoot('07_lamp_right',(-.48,-1,.58),light=1)
shoot('08_hook',(-.7,-1,.32),(-.535,-.46,.698),.59)
shoot('09_side',(.83,-.35,.27),(.26,-.04,.27),.7,'Brake',7)
cfg['seconds']=round(time.monotonic()-start,2)
with (d/'check.json').open('x',encoding='utf-8') as f:json.dump(cfg,f,ensure_ascii=False,indent=2)
print('COMPLETE',cfg['seconds'])

"""Isolated cycles inspection of the cage."""
import bpy,sys
from mathutils import Vector
from pathlib import Path
from math import sin,cos,radians
args=sys.argv[sys.argv.index('--')+1:]
out=Path(bpy.data.filepath).parent
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=3 if 'quick' in args else 8
sc.cycles.device='CPU'
sc.cycles.max_bounces=2
sc.cycles.use_denoising=True
sc.render.resolution_percentage=78 if 'quick' in args else 100
sc.view_settings.view_transform='Khronos PBR Neutral'
sc.world=bpy.data.worlds.new('Studio')
sc.world.color=(.69,.67,.67)
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.24,.23,.24,1)
for src in bpy.data.materials:
    color=tuple(src.diffuse_color)
    rough=src.roughness
    src.use_nodes=True
    bs=src.node_tree.nodes.get('Principled BSDF')
    if bs:
        bs.inputs['Base Color'].default_value=color
        bs.inputs['Roughness'].default_value=rough
        bs.inputs['Specular IOR Level'].default_value=.31
def point(o,target):
    o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()
for xyz,p,w,rgb in [((2,2.4,3.8),212,2.2,(1,.91,.80)),((-1,-2,2.4),127,2,(.92,.94,1)),((-2,2,.8),55,1.8,(.98,.93,.91))]:
    bpy.ops.object.light_add(type='AREA',location=xyz)
    o=bpy.context.object
    o.data.energy=p
    o.data.size=w
    o.data.color=rgb
    point(o,(0,0,.62))
bpy.ops.object.camera_add()
cam=bpy.context.object
cam.data.type='ORTHO'
sc.camera=cam
views=[
  ('snout',(.28,1,.21),(0,.88,.79),.515,835,783),
  ('eye',(1,.7,.27),(.076,.841,.826),.235,680,535),
  ('pawsole',(.23,.33,-1),(.158,.452,.053),.27,560,550),
  ('side',(1,0,0),(0,-.035,.55),2.42,1120,570),
  ('front',(0,1,0),(0,0,.55),1.22,438,608),
  ('top',(.001,0,1),(0,-.035,.55),2.42,1120,400),
  ('turn',(1,1.3,1.29),(0,-.035,.565),2.40,984,980),
  ('face',(1,1,.46),(0,.826,.803),.65,902,716),
  ('profile',(1,.03,.03),(0,.826,.793),.58,902,715),
  ('paw',(1,.98,.44),(.158,.384,.093),.447,650,460),
  ('back',(-.71,-1,.58),(0,-.02,.58),1.86,940,770),
  ('mouth',(.06,1,-.38),(0,.965,.723),.298,670,550)]
if 'pose' in args:
    rig=next(o for o in sc.objects if o.type=='ARMATURE')
    views=[]
    for arg in args:
        if '-' not in arg: continue
        act,fr=arg.split('-')
        views.append((arg,(1,.19,.19),(0,-.02,.52),2.85,1420,740))
for name,axis,center,width,W,H in views:
    if 'pose' in args:
        act,fr=name.split('-')
        a=bpy.data.actions[act];rig.animation_data.action=a;rig.animation_data.action_slot=a.slots[0]
        sc.frame_set(int(fr))
    if name not in args: continue
    if 'jaw' in args:
        ob=bpy.context.scene.objects['Jaw'].evaluated_get(bpy.context.evaluated_depsgraph_get())
        center=sum((v.co for v in ob.data.vertices),Vector())/len(ob.data.vertices)+Vector((0,.027,.063))
        center.x=0.
        width=.64
        W=800;H=740
        axis=(1,.11,.08) if not 'mouth' in args else (.22,1,-.38)
        name+='-cavity' if 'mouth' in args else '-lip'
    cam.location=Vector(center)+Vector(axis).normalized()*4
    point(cam,center)
    cam.data.ortho_scale=width
    sc.render.resolution_x=W;sc.render.resolution_y=H
    sc.render.filepath=str(out/(name+'.png'))
    bpy.ops.render.render(write_still=True)

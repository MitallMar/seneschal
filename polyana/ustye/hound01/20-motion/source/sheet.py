"""Lightweight contact sheets from actual weighted mesh. Blender CPU Cycles."""
import math,sys,bpy
from pathlib import Path
from mathutils import Vector,Matrix
from math import *
argv=sys.argv[sys.argv.index('--')+1:]
out=Path(argv[0]).resolve()
yaw=float(argv[1]) if len(argv)>1 else 0
tilt=float(argv[2]) if len(argv)>2 else 4
poses=argv[3:] or ['run,0,3,6,9,12,15,18,21,24,27,30,33','prepare,0,30','strike,11,17','miss,20,25,32,42']
poses=[(g.split(',')[0],int(i)) for g in poses for i in g.split(',')[1:]]
sc=bpy.context.scene
rig,=[o for o in sc.objects if o.type=='ARMATURE']
mesh,=[o for o in sc.objects if o.type=='MESH']
sc.render.engine='CYCLES'
sc.cycles.device='CPU'
sc.cycles.samples=5
sc.cycles.max_bounces=2
sc.cycles.use_denoising=False
sc.world=bpy.data.worlds.new('World')
sc.world.color=(.49,.53,.58)
sc.view_settings.view_transform='Standard'
sc.view_settings.exposure=0
for m in mesh.data.materials:
    if m:
        col=m.diffuse_color[:]
        m.use_nodes=True
        m.node_tree.nodes.get('Principled BSDF').inputs['Base Color'].default_value=col
cam=bpy.data.cameras.new('Sheet')
c=bpy.data.objects.new('Camera',cam)
sc.collection.objects.link(c)
sc.camera=c
cam.type='ORTHO'
cols=4
rows=ceil(len(poses)/cols)
cam.ortho_scale=2.90*cols
c.location=(0,0,19)
sc.render.resolution_x=cols*450
sc.render.resolution_y=rows*252
sc.render.resolution_percentage=100
for vec,strength in [((.66,1.1,1.3),3.7),((-.4,-.14,-1.7),3.0)]:
    lamp=bpy.data.lights.new('Sun',type='SUN')
    lamp.energy=strength
    lamp.angle=.25
    o=bpy.data.objects.new('Sun',lamp)
    sc.collection.objects.link(o)
    o.rotation_euler=Vector(vec).to_track_quat('Z','Y').to_euler()
for idx,(name,frame) in enumerate(poses):
    a=bpy.data.actions[name]
    rig.animation_data.action=a
    rig.animation_data.action_slot=a.slots[0]
    sc.frame_set(frame)
    ob=mesh.evaluated_get(bpy.context.evaluated_depsgraph_get())
    collider=bpy.data.meshes.new_from_object(ob)
    obj=bpy.data.objects.new(name,collider)
    sc.collection.objects.link(obj)
    center=Vector(((idx%cols-.5*(cols-1))*2.90,(.5*(rows-1)-idx//cols)*1.624,0))
    rot=Matrix.Rotation(radians(-90+tilt),4,'X')@Matrix.Rotation(radians(-90+yaw),4,'Z')
    obj.matrix_world=Matrix.Translation(center)@rot@Matrix.Translation((0,0,-.655))
mesh.hide_render=True
sc.render.filepath=str(out)
bpy.ops.render.render(write_still=True)

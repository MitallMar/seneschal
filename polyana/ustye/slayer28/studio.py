import bpy,sys,math
from pathlib import Path
from mathutils import Vector
w=Path(sys.argv[-1])
bpy.ops.wm.open_mainfile(filepath=str(w/'Sword.blend'),load_ui=False)
s=bpy.context.scene
s.render.engine='CYCLES';s.cycles.samples=6;s.cycles.use_denoising=True
s.render.resolution_percentage=100;s.render.resolution_x=1200;s.render.resolution_y=650
s.world=bpy.data.worlds.new('Studio');s.world.color=(.055,.065,.08)
def light(loc,tgt,power,col,length,width):
    bpy.ops.object.light_add(type='AREA',location=loc)
    ob=bpy.context.object;ob.rotation_euler=(Vector(tgt)-ob.location).to_track_quat('-Z','Y').to_euler()
    data=ob.data;data.shape='RECTANGLE';data.size=width;data.size_y=length;data.energy=power;data.color=col
light((.55,-1.3,1.9),(0,0,1.1),48,(1,.91,.78),3,.6)
light((-.98,-.6,.7),(0,0,1.1),52,(.68,.78,1),2,.5)
light((.35,.55,.3),(0,0,.4),75,(1,.8,.54),1,.4)
light((-.33,-1.8,.22),(0,0,.33),15,(1,1,1),.6,.21)
bpy.ops.object.camera_add()
cam=s.camera=bpy.context.object
cam.data.type='ORTHO'
for label,ctr,scale,ang in [('Hero',1.1,2.25,1.17),('Detail',.30,.64,1.32)]:
    cam.location=(.83,-3,ctr+.37)
    cam.rotation_euler=((Vector((0,0,ctr))-cam.location).to_track_quat('-Z','Y')).to_euler()
    cam.rotation_euler.rotate_axis('Z',ang)
    cam.data.ortho_scale=scale
    s.render.filepath=str(w/(label+'.png'))
    bpy.ops.render.render(write_still=True)

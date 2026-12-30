"""An independent spot check in Cycles after opening the delivered Blender file. No save."""
import bpy,sys,json
from pathlib import Path
from mathutils import Vector
out=Path(sys.argv[-1])
out.mkdir()
s=bpy.context.scene
s.frame_set(84)
s.render.engine='CYCLES'
s.cycles.samples=6
s.cycles.use_denoising=True
s.render.threads_mode='FIXED'
s.render.threads=6
s.render.resolution_x=1200
s.render.resolution_y=1000
s.render.resolution_percentage=100
s.render.film_transparent=True
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGBA'
s.render.filepath=str(out/'Blender.png')
s.world=bpy.data.worlds.new('Studio')
s.world.color=(.38,.38,.38)
s.world.use_nodes=True
s.world.node_tree.nodes.get('Background').inputs[0].default_value=(.37,.37,.37,1.)
for ob in s.objects:
    if ob.type=='MESH' and not ob.vertex_groups:ob.hide_render=True
pivot=Vector((0,.03,1.76))
def place(ob,vec):
    s.collection.objects.link(ob)
    ob.location=pivot+Vector(vec)
    ob.rotation_euler=(pivot-ob.location).to_track_quat('-Z','Y').to_euler()
cam=bpy.data.cameras.new('QA')
cam.type='ORTHO'
cam.ortho_scale=.977
s.camera=bpy.data.objects.new('QA',cam)
place(s.camera,(1.22,-2.14,1.33))
for n,power,size,rgb,loc in [('Key',185,1.7,(1.,.92,.8),(-1.5,-1.7,2.4)),
                              ('Edge',222,1.3,(.66,.86,1.),(.7,1.8,1.9)),
                              ('Fill',70,1.5,(1.,.78,.6),(2.,-1.6,-.6))]:
    light=bpy.data.lights.new(n,'AREA')
    light.energy=power
    light.size=size
    light.color=rgb
    place(bpy.data.objects.new(n,light),loc)
bpy.context.view_layer.update()
(out/'camera.json').write_text(json.dumps(dict(frame=84,projection='ORTHO',width=cam.ortho_scale,
       transform=[list(row) for row in s.camera.matrix_world],image=[1200,1000]),indent=2),'utf8')
assert bpy.ops.render.render(write_still=True)=={'FINISHED'}

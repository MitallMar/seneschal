"""Isolated test on a copy of the forge flue, separate UV layer and a transparent render."""
from pathlib import Path
from mathutils import Vector
import bpy,sys
argv=sys.argv[sys.argv.index('--')+1:];dest=Path(argv[0])/'neural'
data=bpy.context.scene
target=bpy.data.objects['forge_Stack']
for ob in data.objects:
    ob.hide_render=ob!=target;ob.select_set(ob==target)
bpy.context.view_layer.objects.active=target
target.location=(2.27,-.12,-2.94)
bpy.ops.object.transform_apply(location=True,rotation=False,scale=False)
bpy.ops.object.camera_add(location=(4.5,-9.6,6.7))
cam=bpy.context.object
cam.rotation_euler=(Vector((0,0,2.61))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.type='ORTHO';cam.data.ortho_scale=6.75;data.camera=cam
data.render.engine='CYCLES';data.cycles.samples=6;data.cycles.use_denoising=True
data.render.resolution_x=data.render.resolution_y=1024
data.render.resolution_percentage=100
data.render.image_settings.file_format='PNG';data.render.image_settings.color_mode='RGBA';data.render.film_transparent=True
data.world=bpy.data.worlds.new('Studio');data.world.use_nodes=True;data.world.node_tree.nodes['Background'].inputs[1].default_value=1.44
bpy.ops.object.light_add(type='AREA',location=(-3,-5,9))
l=bpy.context.object;l.data.energy=930;l.data.shape='DISK';l.data.size=6
l.rotation_euler=(Vector((0,0,3))-l.location).to_track_quat('-Z','Y').to_euler()
data.view_settings.view_transform='AgX';data.view_settings.look='AgX - Medium High Contrast'
def render(f):
    data.render.filepath=str(dest/f)
    bpy.ops.render.render(write_still=True)
arg=argv[1]
if arg=='before':render('reference.png')
if arg=='pbr':
    render('pbr.png')
    raise SystemExit(0)
bpy.ops.object.select_all(action='DESELECT')
target.select_set(True);bpy.context.view_layer.objects.active=target
mesh=target.data
mesh.materials.clear()
mesh.color_attributes.remove(mesh.color_attributes['Wear'])
bpy.ops.object.mode_set(mode='EDIT')
bpy.ops.mesh.select_all(action='SELECT')
bpy.ops.mesh.remove_doubles(threshold=.00005)
bpy.ops.uv.smart_project(angle_limit=.78,island_margin=.009,correct_aspect=False,scale_to_bounds=True)
bpy.ops.object.mode_set(mode='OBJECT')
print('TRIAL',len(mesh.vertices),len(mesh.polygons),flush=True)
if arg=='before':
    m=bpy.data.materials.new('Layout');m.use_nodes=True;mesh.materials.append(m)
    bpy.ops.export_scene.gltf(filepath=str(dest/'source.glb'),use_selection=True,export_animations=False)
else:
    m=bpy.data.materials.new('GA sample');m.use_nodes=True
    nd=m.node_tree.nodes;im=nd.new('ShaderNodeTexImage');im.image=bpy.data.images.load(str(next((dest/'samples').glob('chimney_base*.png'))))
    bs=nd['Principled BSDF'];bs.inputs['Roughness'].default_value=.84
    m.node_tree.links.new(im.outputs[0],bs.inputs['Base Color'])
    mesh.materials.append(m)
    render('gameasset.png')
    bpy.ops.export_scene.gltf(filepath=str(dest/'GameAsset.glb'),use_selection=True,export_animations=False)

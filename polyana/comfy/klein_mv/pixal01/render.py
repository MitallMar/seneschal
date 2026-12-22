"""Blender background. Fixed mesh and Z axis, orbit the camera, no edits."""
import sys,json
from pathlib import Path
import bpy
from mathutils import Vector

d=Path(sys.argv[-1])
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
assert bpy.ops.import_scene.gltf(filepath=str(d/'model.glb'))=={'FINISHED'}
bpy.context.view_layer.update()
obj,=[ob for ob in sc.objects if ob.type=='MESH']
mesh=obj.data
assert mesh.uv_layers and mesh.materials
for mat in mesh.materials:
    tree=mat.node_tree
    bsdf,=[n for n in tree.nodes if n.type=='BSDF_PRINCIPLED']
    tex=bsdf.inputs['Base Color'].links[0].from_node
    assert tex.type=='TEX_IMAGE' and tex.image.size[0]
    tree.nodes.active=tex
center=sum((obj.matrix_world@Vector(c) for c in obj.bound_box),Vector())/8
bpy.ops.object.camera_add()
sc.camera=cam=bpy.context.object
cam.data.type='ORTHO'
cam.data.ortho_scale=1.10*max(obj.dimensions)
sc.render.engine='BLENDER_WORKBENCH'
sc.display.render_aa='16'
sh=sc.display.shading
sh.light,sh.studio_light,sh.color_type='STUDIO','paint.sl','TEXTURE'
sh.show_cavity,sh.cavity_type=True,'WORLD'
sh.cavity_ridge_factor,sh.cavity_valley_factor=.45,.55
sh.show_object_outline=False
sc.view_settings.view_transform='Standard'
sc.render.resolution_percentage=100
sc.render.resolution_x=sc.render.resolution_y=1024
sc.render.film_transparent=True
sc.render.image_settings.color_mode='RGBA'
axes={'F':(0,-1,0),'L':(1,0,0),'B':(0,1,0),'R':(-1,0,0)}
for key,xyz in axes.items():
    cam.location=center+Vector(xyz)*4
    cam.rotation_euler=(-Vector(xyz)).to_track_quat('-Z','Y').to_euler()
    sc.render.filepath=str(d/(key+'.png'))
    bpy.ops.render.render(write_still=True)
(d/'mesh.json').write_text(json.dumps(dict(blender=bpy.app.version_string,triangles=len(mesh.loop_triangles),
    extent=list(obj.dimensions),center=list(center),ortho=cam.data.ortho_scale,axes=axes,
    base_color=list(tex.image.size)),indent=2))

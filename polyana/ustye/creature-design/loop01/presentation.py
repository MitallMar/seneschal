"""Readable viewport on first open, without any startup scripts or external links."""
import bpy,sys
from pathlib import Path
import numpy as np
from mathutils import Vector
sys.dont_write_bytecode=True
target=Path(sys.argv[-1])
assert not target.exists()
scene=bpy.context.scene
stand='Gauge | two shins' in bpy.data.collections
bpy.context.preferences.filepaths.save_version=0
for obj in scene.objects:
    if obj.type!='MESH' or obj.name=='Petlya' or not len(obj.data.materials):continue
    mesh=obj.data
    if mesh.color_attributes.active_color: continue
    tint=mesh.materials[0].diffuse_color
    layer=mesh.color_attributes.new(name='Swatch',type='BYTE_COLOR',domain='CORNER')
    layer.data.foreach_set('color',np.tile(np.array(tuple(tint),dtype=np.float32),len(mesh.loops)))
    mesh.color_attributes.active_color=layer
for area in bpy.context.screen.areas:
    if area.type!='VIEW_3D':continue
    sp=area.spaces.active
    sp.overlay.show_overlays=False
    sp.shading.type='SOLID';sp.shading.color_type='VERTEX'
    sp.shading.show_cavity=True;sp.shading.cavity_type='WORLD'
    sp.shading.show_shadows=True
    sp.shading.background_type='VIEWPORT'
    sp.shading.background_color=(.038,.052,.061)
    sp.region_3d.view_perspective='ORTHO'
    sp.region_3d.view_location=(-.035,-.126,.21) if stand else (.01,0,.06)
    sp.region_3d.view_distance=2.16 if stand else 1.94
    sp.region_3d.view_rotation=(Vector((-.9,3.15,-2.16)) if stand else Vector((-3.5,.35,-4.2))).to_track_quat('-Z','Y')
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=bpy.data.objects['PetlyaRig']
bpy.data.objects['PetlyaRig'].select_set(True)
scene.frame_set(158 if stand else 1)
scene.sync_mode='FRAME_DROP'
for n,k in [('Open',1),('Widen',53),('Reach',107),('Hold',148),('Release',217),('Return',301)]:
    scene.timeline_markers.new(n,frame=k)
bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)

"""Blender comparison. Four independent GLBs, same grey, no external textures."""
import bpy
from pathlib import Path
from mathutils import Vector
r=Path("outputs/spade01").resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
names=['01 · Pixal3D','02 · Pixal3D → Direct3D','03 · Blender','04 · Blender → Direct3D']
for i,path in enumerate([r.parent/'gear07pixal/case7/model.glb',r.parent/'gear07d3/case7/model.glb',r/'base.glb',r/'refined.glb']):
    bpy.ops.object.select_all(action='DESELECT')
    bpy.ops.import_scene.gltf(filepath=str(path))
    o,=[x for x in bpy.context.selected_objects if x.type=='MESH']
    o.name=names[i]
    o.data.materials.clear()
    if o.data.has_custom_normals:
        bpy.context.view_layer.objects.active=o
        bpy.ops.mesh.customdata_custom_splitnormals_clear()
    for p in o.data.polygons:p.use_smooth=True
    o.location.x+=(i-1.5)*.49
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.outliner.orphans_purge(do_recursive=True)
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            a=area.spaces.active
            a.overlay.show_overlays=False
            a.shading.type='SOLID';a.shading.light='STUDIO';a.shading.studio_light='paint.sl'
            a.shading.color_type='SINGLE';a.shading.single_color=(.61,.59,.56)
            a.shading.show_cavity=True
            a.region_3d.view_rotation=Vector((-.38,1,-.15)).to_track_quat('-Z','Y')
            a.region_3d.view_perspective='ORTHO'
            a.region_3d.view_distance=1.55
            a.region_3d.view_location=(0,0,0)
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(r/'Compare.blend'))
bpy.ops.wm.open_mainfile(filepath=str(r/'Compare.blend'))
obs=sorted(bpy.context.visible_objects,key=lambda o:o.location.x)
assert [o.name for o in obs]==names
assert not any(i.source=='FILE' and i.filepath for i in bpy.data.images)
print([len(o.data.loop_triangles) for o in obs])

"""Reopen the delivered GLB in Blender, pack materials and set an inspection view."""
from pathlib import Path
import sys
import bpy
from mathutils import Vector

path = Path(sys.argv[-1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
mesh, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
bpy.context.view_layer.update()
center = sum((mesh.matrix_world @ Vector(v) for v in mesh.bound_box), Vector())/8
distance = max(mesh.dimensions)
assert distance > 0 and mesh.data.uv_layers and mesh.data.materials
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            view = area.spaces.active
            view.overlay.show_overlays = False
            view.shading.type = 'SOLID'
            view.shading.light = "STUDIO"
            view.shading.color_type = "TEXTURE"
            view.shading.studio_light = "paint.sl"
            view.region_3d.view_distance = distance*1.9
            view.region_3d.view_location = center
            view.region_3d.view_rotation = Vector((-.46, 1, -.28)).to_track_quat("-Z","Y")
            view.region_3d.view_perspective = "ORTHO"
bpy.ops.file.pack_all()
dest = path.with_suffix(".blend")
bpy.ops.wm.save_as_mainfile(filepath=str(dest))
bpy.ops.wm.open_mainfile(filepath=str(dest))
mesh, = [o for o in bpy.context.scene.objects if o.type == "MESH"]
images = [im for im in bpy.data.images if im.packed_file]
assert len(images) >= 3 and all(min(im.size) > 0 for im in images)
print("VERIFIED", len(mesh.data.polygons), "polygons", len(images), "packed images", list(mesh.dimensions))

"""Separate Blender study, shape keys and clay previews in matching views."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(sys.argv[-1])
p = root / "cache/amber"
bpy.ops.wm.open_mainfile(filepath=str(root / "results/Anna_C1.blend"), load_ui=False)
s = bpy.context.scene
assert s.unit_settings.scale_length == 1
ob = next(o for o in s.objects if o.name.startswith("Анна • B1"))
delta = np.load(p / "blender_delta.npy")
assert len(delta) == len(ob.data.vertices)
ob.shape_key_add(name="Basis")
key = ob.shape_key_add(name="Anna • Elf")
key.slider_max = 2
for i in np.flatnonzero(np.linalg.norm(delta, axis=1) > 0):
    key.data[int(i)].co += Vector(delta[i])
key.value = 1
s.render.filepath = "//Anna_C1_Elf.png"
bpy.ops.wm.save_as_mainfile(filepath=str(p / "Anna_C1_Elf.blend"), compress=True)
s.render.engine = "BLENDER_WORKBENCH"
s.display.shading.light = "STUDIO"
s.display.shading.color_type = "SINGLE"
s.display.shading.single_color = (0.63, 0.43, 0.32)
s.display.shading.show_cavity = True
s.display.shading.cavity_type = "BOTH"
s.display.shading.show_object_outline = False
s.display.render_aa = "8"
s.view_settings.view_transform = "Standard"
s.render.resolution_percentage = 100
s.render.resolution_x = 1024
s.render.resolution_y = 480
cam = s.camera
cam.data.type = "ORTHO"
for name, axis, center, scale in [
    ("front", (0, -1, 0), (0.004, 0, 0.24), 0.354),
    ("left", (-0.91, -0.77, 0), (-0.09, 0.03, 0.24), 0.21),
    ("side", (0.91, -0.77, 0), (0.09, 0.03, 0.24), 0.21),
]:
    cam.data.ortho_scale = scale
    cam.location = Vector(center) + Vector(axis).normalized()
    cam.rotation_euler = (-Vector(axis)).to_track_quat("-Z", "Y").to_euler()
    for i, weight in enumerate([1, 0.65, 1.35, 0]):
        key.value = weight
        s.render.filepath = str(p / f"{name}{i}.png")
        bpy.ops.render.render(write_still=True)

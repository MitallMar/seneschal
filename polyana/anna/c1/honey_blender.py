"""Create the static Blender study with packed iris albedo, editable ears and studio reflections."""

import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

root = Path(sys.argv[1] if "--" not in sys.argv else sys.argv[-1])
bpy.ops.wm.open_mainfile(
    filepath=str(root / "cache/amber/Anna_C1_Elf.blend"), load_ui=False
)
s = bpy.context.scene
assert s.unit_settings.scale_length == 1
o = next(o for o in s.objects if o.name.startswith("Глаза"))
o.name = "Анна • медовые глаза"
m = o.data.materials[0]
m.name = "Анна • медовая радужка"
tree = m.node_tree
nodes = tree.nodes
tex = next(n for n in nodes if n.type == "TEX_IMAGE")
bs = next(n for n in nodes if n.type == "BSDF_PRINCIPLED")
tex.image = bpy.data.images.load(str(root / "cache/honey/T_AnnaIris_11.png"))
tex.image.pack()
tex.extension = "EXTEND"
tex.location = (-670, 220)
v = np.array([list(t.co) for t in o.data.vertices]) * 1000
uv = np.zeros((len(v), 2))
for side in [-1, 1]:
    mask = v[:, 0] * side > 0
    mid = (v[mask].min(0) + v[mask].max(0)) * 0.5
    print("center mm", mid)
    uv[mask] = 0.5 + (v[mask][:, [0, 2]] - mid[[0, 2]]) / 16.25
o.data.uv_layers.active.data.foreach_set(
    "uv", uv[[l.vertex_index for l in o.data.loops]].astype("f").ravel()
)


def node(name, x, y):
    n = nodes.new("ShaderNode" + name)
    n.location = (x, y)
    return n


coord = node("TexCoord", -960, -45)
dist = node("VectorMath", -710, -45)
dist.operation = "DISTANCE"
dist.inputs[1].default_value = (0.5, 0.5, 0)
tree.links.new(coord.outputs["UV"], dist.inputs[0])
r = node("ValToRGB", -470, -50)
tree.links.new(dist.outputs["Value"], r.inputs[0])
r.color_ramp.elements[0].position = 0.461
r.color_ramp.elements[1].position = 0.515
mix = node("MixRGB", -185, 200)
tree.links.new(r.outputs[0], mix.inputs[0])
tree.links.new(tex.outputs[0], mix.inputs[1])
mix.inputs[2].default_value = (0.37, 0.32, 0.30, 1)
tree.links.new(mix.outputs[0], bs.inputs["Base Color"])
bs.inputs["Roughness"].default_value = 0.155
bs.inputs["Specular IOR Level"].default_value = 0.32
bs.location = (30, 235)
cam = s.camera
cam.location = (0.004, -1, 0.244)
cam.rotation_euler = (
    (Vector((0.004, 0, 0.244)) - cam.location).to_track_quat("-Z", "Y").to_euler()
)
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.34
s.render.resolution_x = s.render.resolution_y = 1400
s.render.filepath = "//Anna_C1_Honey_Blender.png"
s.cycles.samples = 10
s.cycles.use_denoising = True
s.cycles.max_bounces = 3
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
assert all(i.packed_file for i in bpy.data.images if i.source == "FILE" and i.users)
bpy.ops.wm.save_as_mainfile(
    filepath=str(root / "results/Anna_C1_Honey.blend"), compress=True
)
bpy.ops.render.render(write_still=True)

"""Bake an ear-only position lookup from the final sculpt. No character UV changes."""

import sys
from pathlib import Path

import bpy as b
import numpy as np

root = Path(sys.argv[-1]) / "cache"
p = root / "f6skin"
data = np.load(root / "f6/key.npz")
pos = data["F"]
uv = data["uv"].copy()
faces = data["tri"]
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 1
s.cycles.use_denoising = False
s.render.bake.margin_type = "EXTEND"
s.render.bake.margin = 6
s.render.bake.target = "IMAGE_TEXTURES"
s.render.bake.use_clear = True
mesh = b.data.meshes.new("Ears")
u = uv[:, :, 0].mean(1)
v = uv[:, :, 1].mean(1)
left = (u > 0.0625) & (u < 0.1875)
right = (u > 0.8125) & (u < 0.9375)
selection = (left | right) & (v > 0.4375) & (v < 0.6875)
uv[:, :, 0] = uv[:, :, 0] * 4 - np.where(left, 0.25, 2.75)[:, None]
uv[:, :, 1] = uv[:, :, 1] * 4 - 1.75
selection &= ((uv >= 0) & (uv <= 1)).all((1, 2))
mesh.from_pydata((pos * 0.001).tolist(), [], faces[selection].tolist())
mesh.uv_layers.new(name="EarAtlas").data.foreach_set(
    "uv", uv[selection].astype("f").ravel()
)
att = mesh.attributes.new("Local", "FLOAT_VECTOR", "POINT")
x, y, z = pos.T
values = np.stack([np.abs(x - 3) - 60, y + 40, z - 150], axis=1) * 0.006
att.data.foreach_set("vector", values.astype("f").ravel())
mesh.update()
obj = b.data.objects.new("F6", mesh)
s.collection.objects.link(obj)
obj.select_set(True)
b.context.view_layer.objects.active = obj
mat = b.data.materials.new("Reference position")
mat.use_nodes = True
mesh.materials.append(mat)
tree = mat.node_tree
nodes = tree.nodes
nodes.clear()
attr = nodes.new("ShaderNodeAttribute")
attr.attribute_name = "Local"
emit = nodes.new("ShaderNodeEmission")
tree.links.new(attr.outputs["Vector"], emit.inputs[0])
tree.links.new(emit.outputs[0], nodes.new("ShaderNodeOutputMaterial").inputs[0])
im = b.data.images.new("T_EarPoint", 1024, 1024, float_buffer=True, is_data=True)
dest = nodes.new("ShaderNodeTexImage")
dest.image = im
nodes.active = dest
assert "FINISHED" in b.ops.object.bake(type="EMIT")
im.file_format = "OPEN_EXR"
im.filepath_raw = str(p / "T_EarPoint.exr")
im.save()
im.pack()
print("ATLAS", selection.sum(), len(faces))
# Sample a clean patch of Anna's skin from the packed colour source.
b.data.objects.remove(obj, do_unlink=True)
b.ops.mesh.primitive_plane_add(size=2)
b.context.object.data.materials.append(mat)
tex = nodes.new("ShaderNodeTexImage")
tex.image = b.data.images.load(str(root.parent / "results/D_anchor.png"))
tex.interpolation = "Closest"
coord = nodes.new("ShaderNodeTexCoord")
size = nodes.new("ShaderNodeVectorMath")
size.operation = "MULTIPLY_ADD"
size.inputs[1].default_value = (0.125, 0.125, 1)
size.inputs[2].default_value = (2160 / 4096, 1 - 1194 / 4096, 0)
tree.links.new(coord.outputs["UV"], size.inputs[0])
tree.links.new(size.outputs[0], tex.inputs[0])
tree.links.new(tex.outputs[0], emit.inputs[0])
b.ops.object.camera_add(location=(0, 0, 2))
s.camera = b.context.object
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 2
s.render.resolution_x = s.render.resolution_y = 512
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.dither_intensity = 0
s.cycles.pixel_filter_type = "BOX"
s.view_settings.view_transform = "Standard"
s.render.filepath = str(p / "T_EarPores.png")
assert "FINISHED" in b.ops.render.render(write_still=True)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(p / "Surface.blend"), compress=True)

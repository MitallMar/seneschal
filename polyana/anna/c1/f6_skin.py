"""Bake the two F6 skin attributes in Blender and run the original colour nodes on the Nose map."""

import hashlib
import sys
from pathlib import Path

import bpy as b

p = Path(sys.argv[-1]) / "cache/f6"
src = p / "source.blend"
assert (
    hashlib.sha256(src.read_bytes()).hexdigest()
    == "8bb500d1c8f62ba7d031d2019837e3bf3faf317c6b9a5781736956cd2bf21d79"
)
b.ops.wm.open_mainfile(filepath=str(src), load_ui=False)
s = b.context.scene
(o,) = [
    x for x in s.objects if x.type == "MESH" and x.data.attributes.get("RearSkinXYZ")
]
for x in list(s.objects):
    if x != o:
        b.data.objects.remove(x, do_unlink=True)
b.context.view_layer.objects.active = o
o.select_set(True)
o.hide_render = False
o.hide_set(False)
m = o.data.materials[0]
tree = m.node_tree
nodes = tree.nodes
link = tree.links.new
out = nodes["Material Output"]
emit = nodes.new("ShaderNodeEmission")
link(emit.outputs[0], out.inputs[0])
s.render.engine = "CYCLES"
s.cycles.samples = 1
s.cycles.use_denoising = False
s.cycles.device = "CPU"
s.render.bake.use_selected_to_active = False
s.render.bake.target = "IMAGE_TEXTURES"
s.render.bake.margin_type = "EXTEND"
s.render.bake.margin = 5
s.render.bake.use_clear = True
for attr, port in (("RearSkinXYZ", "Vector"), ("LobeBlend", "Fac")):
    (n,) = [n for n in nodes if n.type == "ATTRIBUTE" and n.attribute_name == attr]
    sock = n.outputs[port]
    targets = [l.to_socket for l in sock.links]
    link(sock, emit.inputs[0])
    im = b.data.images.new(attr, 2048, 2048, float_buffer=True, is_data=True)
    t = nodes.new("ShaderNodeTexImage")
    t.image = im
    t.interpolation = "Closest"
    t.location = n.location
    nodes.active = t
    assert "FINISHED" in b.ops.object.bake(type="EMIT")
    im.pack()
    for socket in targets:
        link(t.outputs[0], socket)
    nodes.remove(n)
tex = nodes["Image Texture"]
tex.image = b.data.images.load(str(p.parent / "nose/T_Ala_88.png"))
tex.interpolation = "Closest"
link(nodes["Principled BSDF"].inputs["Base Color"].links[0].from_socket, emit.inputs[0])
emit.location = (160, 480)
b.ops.mesh.primitive_plane_add(size=2)
b.context.object.data.materials.append(m)
b.data.objects.remove(o, do_unlink=True)
b.ops.object.camera_add(location=(0, 0, 2))
s.camera = b.context.object
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 2
s.render.resolution_x = s.render.resolution_y = 2048
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.image_settings.color_depth = "8"
s.render.dither_intensity = 0
s.render.use_compositing = False
s.cycles.pixel_filter_type = "BOX"
s.view_settings.view_transform = "Standard"
s.view_settings.look = "None"
s.view_settings.exposure = 0
s.view_settings.gamma = 1
s.render.filepath = str(p / "T_F6.png")
assert "FINISHED" in b.ops.render.render(write_still=True)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(p / "RearSkin.blend"), compress=True)

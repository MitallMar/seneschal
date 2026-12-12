"""Blender material study. Render three strengths of a procedural lid layer in UV space."""

import sys
from pathlib import Path

import bpy as b

root = Path(sys.argv[-1])
out = root / "cache/lids"
b.ops.wm.read_factory_settings(use_empty=True)
s = b.context.scene
s.render.engine = "CYCLES"
s.cycles.samples = 1
s.cycles.use_denoising = False
s.cycles.pixel_filter_type = "BOX"
s.render.resolution_x = s.render.resolution_y = 2048
s.render.resolution_percentage = 100
s.render.image_settings.file_format = "PNG"
s.render.image_settings.color_mode = "RGB"
s.render.dither_intensity = 0
s.view_settings.view_transform = "Standard"
b.ops.object.camera_add(location=(0, 0, 2))
s.camera = b.context.object
s.camera.data.type = "ORTHO"
s.camera.data.ortho_scale = 2
b.ops.mesh.primitive_plane_add(size=2)
m = b.data.materials.new("Anna • Lid layer")
m.use_nodes = True
b.context.object.data.materials.append(m)
tree = m.node_tree
tree.nodes.clear()


def node(kind):
    n = tree.nodes.new("ShaderNode" + kind)
    i = len(tree.nodes)
    n.location = (210 * (i % 13), -340 * (i // 13))
    return n


def put(n, i, v):
    if isinstance(v, b.types.NodeSocket):
        tree.links.new(v, n.inputs[i])
    else:
        n.inputs[i].default_value = v


def calc(op, a, bval=0):
    n = node("Math")
    n.operation = op
    put(n, 0, a)
    put(n, 1, bval)
    return n.outputs[0]


def sub(a, c):
    return calc("SUBTRACT", a, c)


def add(a, c):
    return calc("ADD", a, c)


def mul(a, c):
    return calc("MULTIPLY", a, c)


def ramp(a, start, end):
    n = node("MapRange")
    n.interpolation_type = "SMOOTHSTEP"
    put(n, 0, a)
    put(n, 1, start)
    put(n, 2, end)
    return n.outputs[0]


def mix(a, c, w):
    n = node("MixRGB")
    put(n, 0, w)
    put(n, 1, a)
    put(n, 2, c)
    return n.outputs[0]


def tint(r, g, blue):
    return tuple(((v / 255.0 + 0.055) / 1.055) ** 2.4 for v in (r, g, blue)) + (1.0,)


coord = node("TexCoord").outputs["UV"]
src = node("TexImage")
src.image = b.data.images.load(str(out / "T_Head_BC.png"))
src.interpolation = "Closest"
put(src, 0, coord)
uv = node("SeparateXYZ")
put(uv, 0, coord)
px = mul(uv.outputs[0], 2048)
py = mul(sub(1, uv.outputs[1]), 2048)
x = sub(calc("ABSOLUTE", sub(px, 1024)), 253)
x2 = mul(x, x)
# Two UV islands reflected around the middle of the atlas.
top = add(685, mul(x2, 0.0038))
bottom = add(768, mul(x2, 0.00052))
h = sub(py, top)
dist = sub(bottom, py)
width = ramp(calc("ABSOLUTE", x), 84, 119)
weight = mul(sub(1, width), mul(ramp(h, -5, 19), ramp(dist, 0, 9)))
crease = sub(py, add(704, mul(x2, 0.0037)))
color = mix(tint(178, 114, 89), tint(197, 134, 111), ramp(crease, 0, 26))
color = mix(
    color, tint(142, 84, 66), mul(0.65, sub(1, ramp(calc("ABSOLUTE", crease), 0, 8)))
)
color = mix(color, tint(131, 71, 55), sub(1, ramp(dist, 5, 39)))
color = mix(color, tint(87, 41, 34), sub(1, ramp(dist, 3, 14)))
noise = node("TexNoise")
put(noise, 0, coord)
put(noise, "Scale", 740)
put(noise, "Detail", 2)
grain = node("VectorMath")
grain.operation = "SCALE"
put(grain, 0, color)
put(grain, "Scale", add(0.89, mul(0.22, noise.outputs["Fac"])))
strength = node("Value")
strength.label = "Lid blend"
base = mix(src.outputs[0], grain.outputs[0], mul(weight, strength.outputs[0]))
em = node("Emission")
put(em, 0, base)
dest = node("OutputMaterial")
put(dest, 0, em.outputs[0])
for i, amount in enumerate((0.65, 0.88, 1.0)):
    strength.outputs[0].default_value = amount
    s.render.filepath = str(out / f"T_Lids_{i}.png")
    result = b.ops.render.render(write_still=True)
    assert "FINISHED" in result and Path(s.render.filepath).is_file()
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(out / "Lid_material.blend"), compress=True)

"""Blender material study. Render three strengths of a local nasal alar correction in UV space."""

import hashlib
import sys
from pathlib import Path

import bpy as b

root = Path(sys.argv[-1])
out = root / "cache/nose"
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
m = b.data.materials.new("Anna • Nasal alae")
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


path = root / "cache/lids/T_Lids_1.png"
assert (
    hashlib.sha256(path.read_bytes()).hexdigest()
    == "a3752385ed3a96c0ff0eb6db5da0a8f7cdd025dec1724478e67f954ba47c370d"
)
assert not (out / "Alae.blend").exists()
image = b.data.images.load(str(path))
coord = node("TexCoord").outputs["UV"]
uv = node("SeparateXYZ")
put(uv, 0, coord)
x = sub(mul(uv.outputs[0], 2048), 0.5)
y = sub(mul(sub(1, uv.outputs[1]), 2048), 0.5)


def sample(dx):
    offset = node("VectorMath")
    offset.operation = "ADD"
    put(offset, 0, coord)
    put(offset, 1, (dx / 2048, 0, 0))
    tex = node("TexImage")
    tex.image = image
    tex.interpolation = "Closest"
    put(tex, 0, offset.outputs[0])
    return tex.outputs[0]


def stripe(x0, y0, linear, square, start, end, inner, outer):
    t = sub(y, y0)
    center = add(x0, mul(t, add(linear, mul(square, t))))
    across = sub(1, ramp(calc("ABSOLUTE", sub(x, center)), inner, outer))
    along = mul(ramp(y, start, start + 6), sub(1, ramp(y, end - 6, end)))
    return mul(across, along)


# Two independent short arcs on the outer wings. Stay clear of the nasal apertures.
left = stripe(904.6, 1015, -0.65, 0.038, 1000, 1030, 3.0, 6.6)
right = stripe(1147.2, 1028, 0.46, -0.041, 1017, 1039, 2.1, 4.6)
strength = node("Value")
strength.label = "Outer wing correction"
base = sample(0)
for mask, distance in ((left, 8), (right, 6)):
    nearby = mix(sample(-distance), sample(distance), 0.5)
    base = mix(base, nearby, mul(mask, strength.outputs[0]))
em = node("Emission")
put(em, 0, base)
put(node("OutputMaterial"), 0, em.outputs[0])
for amount in (65, 88, 100):
    strength.outputs[0].default_value = amount / 100
    s.render.filepath = str(out / f"T_Ala_{amount}.png")
    assert "FINISHED" in b.ops.render.render(write_still=True)
b.ops.file.pack_all()
b.ops.wm.save_as_mainfile(filepath=str(out / "Alae.blend"), compress=True)

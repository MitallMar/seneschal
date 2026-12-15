"""One reversible shader for the sculpt study. All source maps stay in the graph."""

import bpy
import numpy as np


def look(m, key):
    a = np.load("tones.npz")
    mat = m.materials[0]
    tree = mat.node_tree

    def node(t):
        n = tree.nodes.new("ShaderNode" + t)
        return n

    def link(q, v):
        if isinstance(v, bpy.types.NodeSocket):
            tree.links.new(v, q)
        else:
            q.default_value = v

    def field(name):
        x = a[name].astype(np.float32)
        vec = x.ndim == 2
        data = m.attributes.new("M03_" + name, "FLOAT_VECTOR" if vec else "FLOAT", "POINT")
        data.data.foreach_set("vector" if vec else "value", x.ravel())
        n = node("Attribute")
        n.attribute_name = data.name
        return n.outputs["Vector" if vec else "Fac"]

    def split(src):
        n = node("SeparateXYZ")
        link(n.inputs[0], src)
        return n.outputs[:]

    def math(op, x, y=0):
        n = node("Math")
        n.operation = op
        link(n.inputs[0], x)
        link(n.inputs[1], y)
        return n.outputs[0]

    def mul(x, y):
        return math("MULTIPLY", x, y)

    def add(x, y):
        return math("ADD", x, y)

    def color(t, x, y, mode="MIX"):
        n = node("MixRGB")
        n.blend_type = mode
        for i, v in enumerate([t, x, y]):
            link(n.inputs[i], v)
        return n.outputs[0]

    def ramp(x, p, q):
        n = node("MapRange")
        n.clamp = True
        for i, v in enumerate([x, p, q]):
            link(n.inputs[i], v)
        return n.outputs[0]

    def noise(coords, sc, detail):
        n = node("TexNoise")
        for k, v in [("Vector", coords), ("Scale", sc), ("Detail", detail)]:
            link(n.inputs[k], v)
        return n.outputs["Fac"]

    def rgba(r, g, b):
        return (r, g, b, 1)

    orig = tree.nodes["Principled BSDF"]
    img = tree.nodes["Image Texture"].outputs[0]
    mat.name = "Smart 1 | Original + B"
    factor = node("Value")
    factor.label = "M03 | Surface blend"
    val = factor.outputs[0]
    val.default_value = 1
    driver = val.driver_add("default_value").driver
    driver.type = "AVERAGE"
    var = driver.variables.new()
    var.name = "morph"
    var.type = "SINGLE_PROP"
    var.targets[0].id_type = "KEY"
    var.targets[0].id = m.shape_keys
    var.targets[0].data_path = key.path_from_id("value")
    skin, eye, tooth = split(field("part"))
    x, z, b = split(field("uv3"))
    coords = node("TexCoord").outputs["Generated"]
    freckle = noise(coords, 109, 2)
    pores = noise(coords, 505, 1.3)
    broad = noise(coords, 9.5, 4)
    tone = field("tone")
    tone = color(0.067, tone, img, "OVERLAY")
    tone = color(0.25, tone, broad, "OVERLAY")
    tone = color(0.44, tone, pores, "OVERLAY")
    # freckles fade towards neck, restricted to face
    mid = ramp(math("ABSOLUTE", add(z, 22)), 33, 6)
    freckles = mul(mul(mid, skin), ramp(freckle, 0.61, 0.802))
    tone = color(mul(0.68, freckles), tone, rgba(0.052, 0.018, 0.006))
    # Eyebrows with a soft boundary and broken hair-like texture
    wav = node("VectorMath")
    wav.operation = "MULTIPLY"
    link(wav.inputs[0], coords)
    link(wav.inputs[1], (2.4, 0.4, 1.8))
    grain = noise(wav.outputs[0], 122, 1)
    browshape = add(math("ABSOLUTE", b), mul(0.99, add(grain, -0.5)))
    brow = mul(field("browmask"), ramp(browshape, 1.07, 0.35))
    tone = color(brow, tone, rgba(0.033, 0.019, 0.010))
    # Procedural irises on existing two eyeballs. Dark limbus with a lighter amber centre
    r = math("SQRT", add(mul(x, x), mul(z, z)))
    an = math("ARCTAN2", x, z)
    rays = math("SINE", add(mul(an, 68), mul(freckle, 3.8)))
    iris = color(add(0.53, mul(0.28, rays)), rgba(0.053, 0.031, 0.009), rgba(0.211, 0.122, 0.025))
    iris = color(ramp(r, 4.35, 6.1), iris, rgba(0.011, 0.006, 0.003))
    iris = color(ramp(r, 3.28, 3.02), iris, rgba(0.002, 0.001, 0.0008))
    white = color(0.08, rgba(0.246, 0.195, 0.144), img)
    eyes = color(ramp(r, 6.21, 6.50), iris, white)
    eyes = color(mul(0.79, ramp(z, -1.8, 4.6)), eyes, rgba(0.022, 0.012, 0.008), "MULTIPLY")
    tone = color(eye, tone, eyes)
    # Principled dielectric over the morph with a wider lobe on skin
    finish = node("BsdfPrincipled")
    link(finish.inputs["Base Color"], tone)
    link(finish.inputs["Roughness"], add(0.52, add(mul(-0.45, eye), mul(-0.13, tooth))))
    link(finish.inputs["Specular IOR Level"], add(0.33, mul(-0.137, eye)))
    link(finish.inputs["Subsurface Weight"], mul(0.125, skin))
    link(finish.inputs["Subsurface Scale"], 0.006)
    bump = node("Bump")
    link(bump.inputs["Distance"], 0.00044)
    link(bump.inputs["Strength"], mul(0.51, skin))
    link(bump.inputs["Height"], pores)
    nrm = node("VectorTransform")
    nrm.vector_type = "NORMAL"
    nrm.convert_from = "OBJECT"
    nrm.convert_to = "WORLD"
    link(nrm.inputs[0], field("normals"))
    mixnor = color(field("balance"), node("NewGeometry").outputs["Normal"], nrm.outputs[0])
    normalize = node("VectorMath")
    normalize.operation = "NORMALIZE"
    link(normalize.inputs[0], mixnor)
    link(bump.inputs["Normal"], normalize.outputs[0])
    link(finish.inputs["Normal"], bump.outputs[0])
    out = tree.nodes["Material Output"]
    mix = node("MixShader")
    for i, v in enumerate([val, orig.outputs[0], finish.outputs[0]]):
        link(mix.inputs[i], v)
    link(out.inputs[0], mix.outputs[0])
    # Arrange graph by distance to output.
    levels = {}

    def layout(n, l):
        if levels.get(n, -1) >= l:
            return
        levels[n] = l
        for i in n.inputs:
            for a in i.links:
                layout(a.from_node, l + 1)

    layout(out, 0)
    rows = {}
    for n, l in levels.items():
        n.location = (740 - 315 * l, 400 - rows.get(l, 0))
        rows[l] = rows.get(l, 0) + (830 if n.type == "BSDF_PRINCIPLED" else 485)

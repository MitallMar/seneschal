"""Vertex colour check for expression only. No UV, maps or donor surfaces."""

import bpy
import numpy as np


def step(v):
    u = np.clip(v, 0, 1)
    return u * u * (3 - 2 * u)


def bell(x, w):
    return np.exp(-np.square(x / w))


def paint(obj):
    m = obj.data
    v = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", v)
    x, y, z = v.reshape(-1, 3).T
    c = np.empty((len(x), 4), "f")
    c[:, 3] = 1

    def tint(color, strength):
        c[:, :3] += np.clip(strength, 0, 1)[:, None] * (np.array(color) - c[:, :3])

    eye = obj.name.startswith("Eye")
    tooth = obj.name.startswith("Ivory")
    if eye:
        x = x * 17.9 + 0.76 * np.sign(obj.location.x)
        z = z * 14.6 - 0.78
        r = np.sqrt(x * x + z * z)
        a = np.arctan2(z, x)
        c[:, :3] = [0.207, 0.169, 0.128]
        tint([0.024, 0.012, 0.006], step((6.82 - r) / 0.55))
        tint(
            [0.28, 0.146, 0.034],
            step((6 - r) / 1.07)
            * (0.74 + 0.15 * np.sin(47 * a + np.cos(r * 4)) + 0.09 * np.cos(76 * a)),
        )
        tint([0.003, 0.002, 0.001], step((3.47 - r) / 0.66))
        tint([0.009, 0.004, 0.002], 0.73 * step((z + 2.7) / 7))
    elif tooth:
        c[:, :3] = [0.52, 0.411, 0.262]
        tint([0.84, 0.706, 0.46], 0.82 * step((z * 300 - 89) / 10))
        tint([0.25, 0.17, 0.086], 0.75 * step((92 - z * 300) / 4))
    else:
        x = abs(x) * 300
        d = -y * 300
        z = z * 300
        front = step((d - 25) / 28)
        c[:, :3] = [0.187, 0.192, 0.082]
        tint([0.105, 0.129, 0.054], 0.65 * step((115 - z) / 80))
        tint([0.276, 0.142, 0.061], 0.71 * step((x - 68) / 21))
        tint(
            [0.32, 0.152, 0.073],
            front
            * (
                0.34 * bell(x - 46, 15) * bell(z - 132, 11) + 0.61 * bell(x, 18) * bell(z - 120, 14)
            ),
        )
        tint([0.048, 0.025, 0.014], front * bell(x - 31, 22) * bell(z - 156, 13))
        tint([0.109, 0.061, 0.025], front * 0.44 * bell(x - 32, 26) * bell(z - 172, 7))
        ridge = 173 + 0.24 * (x - 30) - 0.013 * (x - 37) ** 2
        w = 4.2 - 0.058 * (x - 15)
        grain = 0.31 * np.sin(x * 5 - z * 1.6) + 0.25 * np.cos(x * 7.7 - z * 2.7)
        brow = (
            step((x - 10) / 10)
            * step((59 - x) / 13)
            * step((w + 1.6 + grain - abs(z - ridge)) / 3.7)
        )
        tint([0.045, 0.024, 0.011], front * brow * 0.94)
        h = z - 155.52 - 0.103 * (x - 32)
        a = np.clip(1 - ((x - 32) / 15) ** 2, 0, 1)
        line = bell(h - 5.24 * a**0.88 - 0.26, 1.08) + 0.38 * bell(h + 4.02 * a**0.91, 0.85)
        tint([0.014, 0.006, 0.003], front * line * step((18 - abs(x - 32)) / 4))
        h = z - (89.7 + 0.52 * bell(x - 7, 5.4) - 0.68 * bell(x - 22, 5) + 0.78 * bell(x - 27, 3))
        peak = 7.7 + 1.94 * bell(x - 6.4, 4.8) - 0.016 * np.maximum(x - 7, 0) ** 2
        lip = (
            step((peak + 1 - h) / 2.55)
            * step((h + 13 - 0.016 * x * x) / 3.3)
            * step((25.7 - x) / 5.5)
            * front
        )
        tint([0.226, 0.095, 0.073], lip)
        tint([0.135, 0.045, 0.025], lip * step((h + 2) / 6))
        tint([0.048, 0.014, 0.009], front * bell(h, 0.6) * step((26 - x) / 5))
    attr = m.color_attributes.new("Pigment", "FLOAT_COLOR", "POINT")
    attr.data.foreach_set("color", c.ravel())
    mat = bpy.data.materials.new("Pigment | " + obj.name)
    tree = mat.node_tree
    p = tree.nodes["Principled BSDF"]
    n = tree.nodes.new("ShaderNodeVertexColor")
    n.layer_name = attr.name
    n.location = (-340, 300)
    tree.links.new(n.outputs[0], p.inputs["Base Color"])
    p.inputs["Roughness"].default_value = 0.095 if eye else (0.36 if tooth else 0.515)
    p.inputs["Specular IOR Level"].default_value = 0.085 if eye else 0.34
    m.materials.append(mat)
    return mat


def switch(on):
    for o in bpy.context.scene.objects:
        if o.type == "MESH":
            o.material_slots[0].link = "OBJECT"
            o.material_slots[0].material = o.data.materials[int(on)]

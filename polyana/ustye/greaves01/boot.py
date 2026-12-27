"""Articulated test version of the Gear26 walking boot, measured directly on Rig01."""

import json
import struct
from copy import deepcopy

import numpy as np
from base import RECIPE, directions, legs, points, ramp, require, unit
from equipment.glb import YUP, Glb
from sections import rings, smooth


def upper(leg, n=48, blend=1.0, extra_ease=1.0):
    cfg = RECIPE["boot"]
    A = leg.ankle[2]
    L = leg.L
    top = A + L * cfg["shaft"]
    fold = top - cfg["fold"]
    bottom = -cfg["sole"]
    # One open shell with continuous welt, heel, two bindings and rolled leather top.
    knots = [
        (bottom, 3, "sole"),
        (bottom + 2, 6, "sole"),
        (-2, 6, "sole"),
        (0, 6, "sole"),
        (1, 6.6, "welt"),
        (4, 6.6, "welt"),
        (5, 5, "welt"),
        (6, 2, "shoe"),
    ]
    knots.extend((z, 0, "shoe") for z in np.linspace(13, A + 37, 18))
    knots.extend(
        [
            (A + 41, 1, "shaft"),
            (A + 46, 1.4, "shaft"),
            (A + 47, 3.8, "binding"),
            (A + 49, 4, "binding"),
            (A + 61, 4, "binding"),
            (A + 63, 3.8, "binding"),
            (A + 64, 1, "shaft"),
        ]
    )
    knots.extend((z, 1.2 * np.sin(z * 0.12), "shaft") for z in np.linspace(A + 72, fold - 32, 12))
    knots.extend(
        [
            (fold - 28, 1, "shaft"),
            (fold - 27, 3.8, "binding"),
            (fold - 25, 4, "binding"),
            (fold - 11, 4, "binding"),
            (fold - 10, 1, "shaft"),
            (fold - 3, 1, "shaft"),
            (fold, 4, "welt"),
            (fold + 1, 7.8, "welt"),
            (fold + 5, 7.8, "welt"),
            (fold + 6, 7, "cuff"),
            (top - 6, 7, "cuff"),
            (top - 2, 6, "hem"),
            (top, 4, "hem"),
            (top + 0.5, 0.4, "hem"),
            (top - 1, -1.2, "inside"),
            (top - 8, -1.4, "inside"),
        ]
    )
    tri = leg.wedges(leg.boot)
    stations = np.linspace(7, top + 3, 100)
    planes = rings(tri, stations, n=96)
    normals = directions(np.arange(96) * 360 / 96)
    footprint = tri.reshape(-1, 3)
    footprint = footprint[footprint[:, 2] < A * 0.50, :2]
    base = (footprint @ normals.T).max(0)
    # Room for toes, heel cup and bend. Ignore holes between the toes.
    planes = np.maximum(
        planes, base[None, :] - (np.maximum(stations - A * 0.24, 0) ** 2 / (A * 0.22))[:, None]
    )
    planes = smooth(planes, 1.15, 1.8)
    radial = directions(np.arange(n) * 360 / n)
    palette = {
        "sole": (42, 33, 30),
        "welt": (175, 107, 54),
        "shoe": (116, 63, 38),
        "binding": (70, 37, 25),
        "shaft": (121, 68, 39),
        "cuff": (90, 49, 32),
        "hem": (194, 138, 76),
        "inside": (52, 30, 22),
    }
    vertices = []
    cols = []
    faces = []
    for i, (z, extra, material) in enumerate(knots):
        extent = np.array([np.interp(z, stations, col) for col in planes.T])
        mid = np.array([(extent[24] - extent[72]) * 0.5, (extent[48] - extent[0]) * 0.5])
        ratio = (extent[48] + extent[0]) / (extent[24] + extent[72])
        rays = unit(radial * np.array([1.0, ratio]))
        envelope = (
            extent
            + cfg["ease"]
            + extra
            + 2.7 * (1 - ramp(z, 25, 100))
            + extra_ease * (1 - ramp(abs(z - A), 0.018 * leg.H, 0.056 * leg.H))
        )
        radius = ((envelope - mid @ normals.T) / np.maximum(0.00001, rays @ normals.T)).min(1)
        ring = mid + rays * radius[:, None]
        dust = np.sin(radial[:, 0] * 13 + z * 0.13) * 4 + np.sin(radial[:, 1] * 25 - z * 0.31) * 3
        color = np.clip(np.array(palette[material])[None, :] + dust[:, None], 0, 255)
        if material == "shoe":
            cap = ramp(-ring[:, 1], 0.97 * leg.H * 0.08, leg.H * 0.091)
            color *= 1 - 0.32 * cap[:, None]
        vertices.append(np.c_[ring, np.full(n, z)])
        cols.append(color)
        if i:
            for j in range(n):
                b = (i - 1) * n + j
                c = (i - 1) * n + (j + 1) % n
                faces.extend([[b, c, b + n], [b + n, c, c + n]])
    # Triangulate across width so the toe can bend with the skin.
    for j in range(n // 2):
        a, b, c, d = j, j + 1, (-j - 1) % n, (-j) % n
        if a != d:
            faces.append([a, d, c])
        if b != c:
            faces.append([a, c, b])
    verts = points(leg.boot, np.concatenate(vertices))
    f = np.array(faces)
    if leg.sign < 0:
        f = f[:, ::-1]
    # The boot uses the same ankle and toe joints as its wearer.
    wt = ramp(verts[:, 2] - leg.ankle[2], 0.028 * leg.H * blend, -0.022 * leg.H * blend)
    tt = ramp(verts[:, 1] - leg.ball[1], 0.015 * leg.H, -0.018 * leg.H)
    weights = np.c_[1 - wt, wt * (1 - tt), wt * tt, np.zeros_like(tt)]
    return verts, f, np.concatenate(cols), weights


def build_boot(body, dest, **options):
    old = body.g
    skin = deepcopy(old.j["skins"][0])
    nodes = deepcopy(old.nodes)
    for node in nodes:
        if "mesh" in node:
            node["name"] = "E19_Walking"
    buf = bytearray()
    access = []
    views = []

    def add(data, ty, component=5126):
        while len(buf) % 4:
            buf.append(0)
        data = np.ascontiguousarray(data, {5126: "<f4", 5125: "<u4", 5123: "<u2"}[component])
        views.append({"buffer": 0, "byteOffset": len(buf), "byteLength": data.nbytes})
        rec = {
            "componentType": component,
            "type": ty,
            "count": len(data),
            "bufferView": len(views) - 1,
        }
        if ty == "VEC3":
            rec.update(min=data.min(0).tolist(), max=data.max(0).tolist())
        access.append(rec)
        buf.extend(data.tobytes())
        return len(access) - 1

    skin["inverseBindMatrices"] = add(old.arr(skin["inverseBindMatrices"]), "MAT4")
    V = []
    F = []
    C = []
    W = []
    J = []
    for l in legs(body):
        v, f, c, weights = upper(l, **options)
        F.append(f + sum(map(len, V)))
        V.append(v)
        C.append(c)
        W.append(weights)
        J.append(np.tile([skin["joints"].index(i) for i in [*l.bones[1:], l.bone]], (len(v), 1)))
    v = np.concatenate(V)
    f = np.concatenate(F)
    tri = v[f]
    normals = np.zeros_like(v)
    ns = unit(np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0]))
    for j in range(3):
        np.add.at(normals, f[:, j], ns)
    require(np.min(np.linalg.norm(normals, axis=1)) > 0.01, "invalid boot normals")
    attrs = {
        "POSITION": add(v @ YUP * 0.001, "VEC3"),
        "NORMAL": add(unit(normals) @ YUP, "VEC3"),
        "COLOR_0": add((np.concatenate(C) / 255) ** 2.2, "VEC3"),
        "JOINTS_0": add(np.concatenate(J), "VEC4", 5123),
        "WEIGHTS_0": add(np.concatenate(W), "VEC4"),
    }
    prim = {"attributes": attrs, "indices": add(f.ravel(), "SCALAR", 5125), "material": 0}
    material = {
        "name": "E19_Leather",
        "doubleSided": True,
        "pbrMetallicRoughness": {"roughnessFactor": 0.65, "metallicFactor": 0.035},
    }
    doc = {
        "asset": {"version": "2.0", "generator": "EQ14 boot fixture"},
        "nodes": nodes,
        "scene": 0,
        "scenes": old.j["scenes"],
        "skins": [skin],
        "buffers": [{"byteLength": len(buf)}],
        "bufferViews": views,
        "accessors": access,
        "meshes": [{"name": "Boots", "primitives": [prim]}],
        "materials": [material],
    }
    data = json.dumps(doc, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode()
    data += b" " * (-len(data) % 4)
    dest.write_bytes(
        struct.pack("<4sIII4s", b"glTF", 2, 28 + len(buf) + len(data), len(data), b"JSON")
        + data
        + struct.pack("<I4s", len(buf), b"BIN\0")
        + buf
    )
    g = Glb(dest)
    q, t, _ids, _ww, ibm = g.skin()
    require(
        np.max(np.abs(q - v)) < 0.001 and np.array_equal(f, t) and np.allclose(ibm, body.ibm),
        "boot round trip",
    )
    return g

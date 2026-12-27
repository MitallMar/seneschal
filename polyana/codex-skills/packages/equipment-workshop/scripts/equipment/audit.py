"""Independent Blender contact and repeat checks, in world-space metres."""

import json

import bpy
import numpy as np
from mathutils import Vector as V
from mathutils.bvhtree import BVHTree


def ts(o):
    m = o.data
    m.calc_loop_triangles()
    v = [o.matrix_world @ x.co for x in m.vertices]
    faces = [tuple(f.vertices) for f in m.loop_triangles]
    return BVHTree.FromPolygons(v, faces, all_triangles=True), np.array(v), faces


def load(file):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(file))
    return {o.name: ts(o) for o in bpy.context.scene.objects if o.type == "MESH"}


def gaps(parts):
    graph = {i: set() for i in parts}
    for i, (b, x, _) in parts.items():
        for k, (c, y, _) in parts.items():
            if (
                k <= i
                or (x.max(0) + 0.00035 < y.min(0)).any()
                or (y.max(0) + 0.00035 < x.min(0)).any()
            ):
                continue
            if (
                b.overlap(c)
                or any(c.find_nearest(v, 0.00035)[0] is not None for v in x)
                or any(b.find_nearest(v, 0.00035)[0] is not None for v in y)
            ):
                graph[i].add(k)
                graph[k].add(i)
    groups = []
    while graph:
        q = [next(iter(graph))]
        g = set()
        while q:
            i = q.pop()
            if i in g:
                continue
            g.add(i)
            q.extend(graph.pop(i))
        groups.append(sorted(g))
    return sorted(groups, key=len, reverse=True)


def audit(path, suffix):
    parts = load(path / ("raw" + suffix + ".glb"))
    recipe = json.loads((path / "recipe.json").read_text(encoding="utf-8"))
    clusters = gaps(parts)
    selfx = {}
    area = []
    for i, (b, v, fs) in parts.items():
        # Sculta exports the shared vertices of flat-shaded facets per face.
        index = [{tuple(t) for t in v[list(face)]} for face in fs]
        hits = [(p, q) for p, q in b.overlap(b) if p < q and not index[p] & index[q]]
        if hits:
            selfx[i] = len(hits)
        pts = v[np.array(fs)]
        area.extend(
            0.5 * np.linalg.norm(np.cross(pts[:, 1] - pts[:, 0], pts[:, 2] - pts[:, 0]), axis=1)
        )
    v = np.concatenate([x for _, x, _ in parts.values()])
    holes = []
    if "opening" in recipe.get("anchors_mm", {}):
        cx, _, cz = [v / 1000 for v in recipe["anchors_mm"]["opening"]]
        dx = 0.013 if recipe["shape"] == "fork" else 0.023
        for x in (cx - dx, cx, cx + dx):
            for dz in [-0.008, 0, 0.008]:
                z = cz + dz
                block = [
                    i
                    for i, (b, _, _) in parts.items()
                    if b.ray_cast(V((x, -0.15, z)), V((0, 1, 0)), 0.3)[0] is not None
                ]
                holes += block
    print(
        "AUDIT",
        path.name,
        suffix,
        "loose",
        clusters[1:],
        "self",
        selfx,
        "bad",
        sum(x < 1e-12 for x in area),
        "aperture_block",
        set(holes),
        "mm",
        np.round(np.ptp(v, axis=0) * 1e3, 1),
    )
    return {
        "parts": len(parts),
        "triangles": len(area),
        "loose": clusters[1:],
        "self_intersection": selfx,
        "degenerate": int(sum(x < 1e-12 for x in area)),
        "aperture_block": holes,
        "dimensions": np.round(np.ptp(v, axis=0) * 1e3, 2).tolist(),
    }

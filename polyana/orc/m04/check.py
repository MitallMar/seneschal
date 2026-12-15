"""Audit at sampled key weights in Blender, plus continuous area lower bound."""

import hashlib
import json
import sys
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m03"))
from scan import m, o, capture, array

base = np.load("base.npz")
for k, t in capture().items():
    assert np.array_equal(base[k], t), k
maps = sorted(
    hashlib.sha256(i.packed_file.data).hexdigest()
    for i in bpy.data.images
    if i.packed_file and tuple(i.size) == (4096, 4096)
)
assert maps == Path("maps.txt").read_text().splitlines()
M = base["matrix"]
g = np.load("groups.npy")
t = base["tri"]


def world(v):
    return (v @ M[:3, :3].T + M[:3, 3]) * [300, -300, 300]


X = world(base["co"])


def area(y):
    def normals(v):
        p = v[t]
        return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])

    def dot(n, p):
        return np.sum(n * p, axis=1)

    n = normals(X)
    end = dot(n, normals(y)) / dot(n, n)
    mid = dot(n, normals(0.5 * (X + y))) / dot(n, n)
    b = 4 * mid - end - 3
    c = end - b - 1
    z = np.clip(-b / (2 * np.where(c > 1e-12, c, 1)), 0, 1)
    q = np.minimum(np.minimum(end, 1), 1 + z * (b + z * c))
    return float(q.min()), int((q <= 0).sum())


def pairs(y):
    b = BVHTree.FromPolygons(y.tolist(), t.tolist(), all_triangles=True)
    return {(i, j) for i, j in b.overlap(b) if i < j and not set(t[i]) & set(t[j])}


part = g[t[:, 0]]


def skin(p):
    return {(i, j) for i, j in p if part[i] == part[j] == 0}


def kind(p):
    counts = {}
    for i, j in p:
        k = "-".join(map(str, sorted((part[i], part[j]))))
        counts[k] = counts.get(k, 0) + 1
    return counts


def evaluated(k, u, Y):
    k.value = u
    bpy.context.view_layer.update()
    mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    for name, l, attr, dtype, count in [
        ("loops", mesh.loops, "vertex_index", np.int32, 1),
        ("edges", mesh.edges, "vertices", np.int32, 2),
        ("start", mesh.polygons, "loop_start", np.int32, 1),
        ("uv", mesh.uv_layers.active.data, "uv", np.float32, 2),
    ]:
        assert np.array_equal(array(l, attr, count, dtype), base[name]), name
    v = world(array(mesh.vertices, "co", 3))
    err = float(np.max(abs(v - ((1 - u) * X + u * Y))))
    assert err < 0.00015
    return v, err


tags = sys.argv[sys.argv.index("--") + 1 :]
final = tags == ["final"]
if final:
    assert not o.modifiers and len(m.shape_keys.key_blocks) == 5
    keys = m.shape_keys.key_blocks
    assert np.array_equal(array(keys[0].data, "co", 3), base["co"])
    for k in keys[1:]:
        k.value = 0
    tags = "SRLG"
tips = [np.where(g == part_id)[0][X[g == part_id, 2].argmax()] for part_id in [1, 5]]
lip = [
    int(np.argmin(np.linalg.norm(X - [side * 48, 112, 112], axis=1) + 1000 * (g != 0)))
    for side in [-1, 1]
]
orig = pairs(X)
print("SOURCE", len(orig), len(skin(orig)), kind(orig))
out = {}
for idx, tag in enumerate(tags, 1):
    Y = np.load(tag + ".npy")
    if final:
        key = keys[idx]
        assert key.name[0] == tag
        Y0 = world(array(key.data, "co", 3))
    else:
        Y0 = Y
    rows = []
    for u in np.linspace(0, 1, 21 if final else 3):
        v, err = evaluated(key, u, Y) if final else (X + u * (Y - X), 0)
        p = pairs(v)
        new = skin(p - orig)
        rows.append(
            dict(
                u=u,
                pairs=len(p),
                skin=len(skin(p)),
                newSkin=len(new),
                new=len(p - orig),
                contacts=kind(p - orig),
                tipLip=(v[tips] - v[lip]).tolist(),
                error=err,
            )
        )
        if new and not final:
            loc = np.array([X[t[i, 0]] for i, j in new])
            print(
                "NEW", tag, u, len(new), loc.min(0).round(1), loc.max(0).round(1), sorted(new)[:4]
            )
    if final:
        key.value = 0
    out[tag] = dict(area=area(Y0), rows=rows)
    print(
        tag, area(Y0), "max new skin", max(r["newSkin"] for r in rows), "end", rows[-1], flush=True
    )
if final:
    Path("audit.json").write_text(json.dumps(out, indent=2))

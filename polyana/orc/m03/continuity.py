"""Additional evaluation on the serialized key, including Blender's evaluated triangulation."""

import json
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from mathutils.bvhtree import BVHTree
from scan import array, capture, m, o

a = np.load("base.npz")
for k, t in capture().items():
    assert np.array_equal(a[k], t), k
g = np.load("groups.npy")
v = (a["co"] @ a["matrix"][:3, :3].T + a["matrix"][:3, 3]) * [300, -300, 300]
assert len(m.shape_keys.key_blocks) == 2 and not o.modifiers
assert len([i for i in bpy.data.images if i.packed_file and i.size[0] == 4096]) == 4


def skin_hits(V, T):
    H = BVHTree.FromPolygons(V.tolist(), T.tolist(), all_triangles=True)
    return {
        tuple(sorted((tuple(sorted(T[i])), tuple(sorted(T[j])))))
        for i, j in H.overlap(H)
        if i < j and not set(T[i]) & set(T[j])
    }


rows = []
for i in range(21):
    k = i * 0.05
    m.shape_keys.key_blocks[1].value = k
    bpy.context.view_layer.update()
    mesh = o.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    for name, l, attr, dtype, count in [
        ("loops", mesh.loops, "vertex_index", np.int32, 1),
        ("edges", mesh.edges, "vertices", np.int32, 2),
        ("start", mesh.polygons, "loop_start", np.int32, 1),
        ("uv", mesh.uv_layers.active.data, "uv", np.float32, 2),
    ]:
        assert np.array_equal(array(l, attr, count, dtype), a[name]), name
    Y = (array(mesh.vertices, "co", 3) @ a["matrix"][:3, :3].T + a["matrix"][:3, 3]) * [
        300,
        -300,
        300,
    ]
    err = np.max(abs(Y - ((1 - k) * v + k * np.load("target.npy"))))
    assert err < 0.00015
    mesh.calc_loop_triangles()
    t = array(mesh.loop_triangles, "vertices", 3, np.int32)
    pairs = skin_hits(Y, t[g[t[:, 0]] == 0])
    if not i:
        orig = pairs
    rows.append([int(round(100 * k)), len(pairs), len(pairs - orig), float(err)])
print("Skin: percent, pairs, new pairs, deviation", rows[::5], "max new", max(r[2] for r in rows))
# Signed area dotted onto original normal is quadratic for fixed reference triangles.
t = a["tri"]


def normals(z):
    p = z[t]
    return np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])


def dot(x, y):
    return np.sum(x * y, axis=-1)


N = normals(v)


def score(Z):
    return dot(normals(Z), N) / np.maximum(dot(N, N), 1e-20)


q1 = score(Y)
mid = score((Y + v) * 0.5)
b = 4 * mid - q1 - 3
c = q1 - b - 1
at = np.clip(-b / (2 * np.where(c > 1e-12, c, 1)), 0, 1)
mins = np.minimum(np.minimum(q1, 1.0), 1 + at * (b + c * at))
print("min projected oriented area ratio", mins.min(), "nonpositive", sum(mins <= 0))
print("stats", len(Y), len(m.edges), len(m.polygons), len(m.loops), len(t))
print("spans", np.ptp(v, axis=0), np.ptp(Y, axis=0))
Path("keys.json").write_text(json.dumps(dict(rows=rows, minimum=float(mins.min())), indent=2))

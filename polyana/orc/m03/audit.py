"""Paired mesh audit of neutral original and evaluated shape keys, Blender only."""

import sys
from collections import Counter
from pathlib import Path

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).parent))
from scan import array, capture, m, o

a = np.load("base.npz")
for k, t in capture().items():
    assert np.array_equal(a[k], t), k
g = np.load("groups.npy")
v = (a["co"] @ a["matrix"][:3, :3].T + a["matrix"][:3, 3]) * [300, -300, 300]
args = sys.argv[sys.argv.index("--") + 1 :]
t = a["tri"]
e = a["edges"]


def hit(points, tri):
    h = BVHTree.FromPolygons(points.tolist(), tri.tolist(), all_triangles=True)
    return {(i, j) for i, j in h.overlap(h) if i < j and not set(tri[i]) & set(tri[j])}


def area(X):
    r = X[t]
    return np.cross(r[:, 1] - r[:, 0], r[:, 2] - r[:, 0])


def norm(A):
    return np.linalg.norm(A, axis=-1)


base = area(v)
original = hit(v, t)


def groups(p):
    return dict(Counter("%s-%s" % tuple(sorted([g[t[i, 0]], g[t[j, 0]]])) for i, j in p))


print("baseline", len(original), groups(original))


def qa(X, key):
    hits = hit(X, t)
    new = hits - original
    for i, j in sorted(new)[:4]:
        print(
            "new", i, j, v[t[i]].mean(0).round(2), X[t[i]].mean(0).round(2), g[t[i, 0]], g[t[j, 0]]
        )
    cur = area(X)
    ratio = norm(cur) / np.maximum(norm(base), 1e-10)
    flips = (np.sum(cur * base, axis=1) < 0) & (norm(base) > 1e-8)
    stretch = norm(X[e[:, 0]] - X[e[:, 1]]) / np.maximum(norm(v[e[:, 0]] - v[e[:, 1]]), 1.0e-10)
    print(
        key,
        len(hits),
        len(new),
        groups(new),
        "reversed vs base",
        flips.sum(),
        "small",
        sum(ratio < 0.03),
        "edge range",
        np.percentile(stretch, [0, 1, 50, 99, 100]).round(3),
    )
    np.savez(
        "audit_" + key + ".npz",
        new=np.array(sorted(new)),
        flip=np.where(flips)[0],
        hits=np.array(sorted(hits)),
    )


if args[0] in ("quick", "test"):
    qa(np.load("target.npy"), "test")
else:
    for s in [0, 0.25, 0.5, 0.75, 1]:
        m.shape_keys.key_blocks[1].value = s
        bpy.context.view_layer.update()
        obj = o.evaluated_get(bpy.context.evaluated_depsgraph_get())
        Y = array(obj.data.vertices, "co", 3)
        qa((Y @ a["matrix"][:3, :3].T + a["matrix"][:3, 3]) * [300, -300, 300], "%03d" % (s * 100))

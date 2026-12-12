"""Run in Blender after f6_source.py. Map F6 from fitted B1 to UE neutral in mm."""

import json
import sys
from pathlib import Path

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree

c = Path(sys.argv[-1]) / "cache"
p = c / "f6"
src = np.load(p / "key.npz")
b = np.load(c / "b1.npz")
a, f = np.unique(b["F"][b["skin"]], return_inverse=True)
tri = f.reshape(-1, 3)
assert np.array_equal(src["tri"], tri)
assert np.array_equal(src["uv"], b["uv"][b["skin"]])
pose = np.load(c / "pose.npz")
axes = np.array([1, -1, 1])
v = b["V"][a] * axes


def to_ue(x):
    return ((x - pose["t"]) @ pose["R"] / pose["scale"]) * axes


def vertices(i):
    return np.array(json.loads((c / f"honey/verts{i}.json").read_text())) * 10


err = abs(to_ue(src["B"]) - v).max()
assert err < 0.0001
old = (src["orig"] - src["B"]) * axes
delta = to_ue(src["F"]) - to_ue(src["B"])
u = vertices(0)
tree = KDTree(len(u))
for i, x in enumerate(u):
    tree.insert(x, i)
tree.balance()
d0 = np.zeros_like(u)
past = np.zeros_like(u)
for i, x in json.loads((c / "amber/ears.json").read_text()).items():
    past[int(i)] = np.array(x) * 10
index = []
for x, dx, dh in zip(v, delta, old, strict=True):
    _, j, d = tree.find(x)
    assert d < 0.001 and abs(past[j] - dh).max() < 0.00012, (x, j, d, past[j], dh)
    if np.any(d0[j]):
        assert abs(d0[j] - dx).max() < 0.0001
    index.append(j)
    d0[j] = dx
assert abs(d0[index] - delta).max() < 0.0001
print("BASIS", len(index), len(set(index)), err)
tips = np.array([np.argmin(src["F"][:, 0]), np.argmax(src["F"][:, 0])])
target = to_ue(src["F"])[tips]
assert target[0, 0] < -190 and target[1, 0] > 194
bv = BVHTree.FromPolygons(v.tolist(), tri.tolist(), all_triangles=True)
for lod in range(8):
    w = vertices(lod)
    shift = np.zeros_like(w) if lod else d0
    if lod:
        for i, x in enumerate(w):
            if abs(x[0]) < 50 or not (1490 < x[2] < 1690) or not -105 < x[1] < 40:
                continue
            q, _, k, d = bv.find_nearest(x)
            if d > 7:
                continue
            ids = tri[k]
            weights = np.array(poly_3d_calc([Vector(pt) for pt in v[ids]], q))
            shift[i] = weights @ delta[ids]
        # Pin the extreme of each coarse helix. Distribute the residual over its distal end.
        for side, tip in zip((-1, 1), target, strict=True):
            pts = w + shift
            near = np.flatnonzero((side * pts[:, 0] > 120) & (side * shift[:, 0] > 20))
            at = near[np.argmax(side * pts[near, 0])]
            r = np.clip((side * pts[near, 0] - 120) / (side * pts[at, 0] - 120), 0, 1)
            shift[near] += r[:, None] ** 2 * (tip - pts[at])
    changed = np.flatnonzero(np.linalg.norm(shift, axis=1) > (0.01 if lod else 0.0001))
    loc = w[changed]
    assert np.all(
        (abs(loc[:, 0]) > 49)
        & (loc[:, 2] > 1490)
        & (loc[:, 2] < 1690)
        & (loc[:, 1] < 40)
        & (loc[:, 1] > -105)
    )
    new = w + shift
    ends = new[[new[:, 0].argmin(), new[:, 0].argmax()]]
    assert abs(ends - target).max() < 0.001
    print("F6", lod, len(w), len(changed), ends.round(2).tolist())
    (p / f"ear{lod}.json").write_text(
        json.dumps({int(i): (shift[i] / 10).tolist() for i in changed})
    )

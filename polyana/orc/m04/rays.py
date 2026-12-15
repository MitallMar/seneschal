"""Blender BVH. Sample the first visible face along a common radius on both meshes."""

import sys
import numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector

a = np.load("base.npz")
X = (a["co"] @ a["matrix"][:3, :3].T + a["matrix"][:3, 3]) * [300, -300, 300]
g = np.load("groups.npy")
t = a["tri"]
t = t[g[t[:, 0]] == 0]
anna = np.load("donor.npz")


def tree(v, t):
    return BVHTree.FromPolygons(v.tolist(), t.tolist(), all_triangles=True)


def cast(b, c, u):
    p, n, k, d = b.ray_cast(c + 250 * u, -u, 249)
    if p is None or n.dot(u) > -0.16:  # flipped normals in analysis frame
        return None
    # Another sheet in the outer 24 mm makes the radius ambiguous.
    if b.ray_cast(p - 0.012 * u, -u, 24)[0] is not None:
        return None
    return 250 - d, -n.dot(u), p


def field(Y, D, center):
    r = np.linalg.norm(Y - center, axis=1)
    U = (Y - center) / r[:, None]
    x, d, z = X.T
    valid = (g == 0) & (d > 18) & (abs(x) < 94) & (z > 46) & (z < 289)
    # Exclude mouth cavity and inner rims, neck and ear roots.
    valid &= ~((abs(x) < 58) & (z > 84) & (z < 143) & (d < 88))
    valid &= ~((abs(x) < 57) & (z < 64) & (d < 89))
    values = np.zeros(len(Y))
    trust = values.copy()
    b = tree(Y, t)
    c = Vector(center)
    for i in np.flatnonzero(valid):
        u = Vector(U[i])
        p = cast(b, c, u)
        if not p or abs(p[0] - r[i]) > 0.035:
            continue
        q = cast(D, c, u)
        if not q or q[2].y < 13 or abs(q[2].x) > 72 or q[2].z < 56:
            continue
        values[i] = q[0] - p[0]
        trust[i] = min(q[1], p[1])
    return dict(raw=values, confidence=trust, u=U, eligible=valid)


for name in sys.argv[sys.argv.index("--") + 1 :]:
    Y = np.load(name + ".npy")
    O = np.array([0.0, 0.0, 156.0])
    if name == "S":
        # Known enlargement and inverse in the original analysis frame.
        same = ((X * 1.35) / 1.35) @ anna["smart"][:3, :3].T + anna["smart"][:3, 3]
        test = field(Y, tree(same, t), O)
        assert np.count_nonzero(test["confidence"]) > 3000
        print("null", np.max(abs(test["raw"])), np.count_nonzero(test["confidence"]))
        assert np.max(abs(test["raw"])) < 0.001
    for suffix, dc in [("", [0, 0, 0]), ("_shift", [0, 4, -3])]:
        a = field(Y, tree(anna["v"], anna["t"]), O + dc)
        np.savez(name + suffix + "_rays.npz", **a)
        v = a["raw"][a["confidence"] > 0]
        print(name, suffix, len(v), a["eligible"].sum(), np.percentile(v, [0, 10, 50, 90, 100]))

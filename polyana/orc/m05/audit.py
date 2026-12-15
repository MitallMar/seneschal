"""Blender background audit of the reopened M05 scene. No changes written to scene."""

import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

objects = [o for o in bpy.context.scene.objects if o.type == "MESH"]
assert len(objects) == 5
head = next(o for o in objects if o.name == "B | Field")


def unpack(o):
    m = o.data
    v = np.empty(len(m.vertices) * 3, "f")
    m.vertices.foreach_get("co", v)
    v = v.reshape(-1, 3)
    if o == head:
        assert np.array_equal(v, np.load("M05.npz")["v"] / 300)
    M = np.array(o.matrix_world)
    v = ((v @ M[:3, :3].T + M[:3, 3]) * 300).astype("f")
    m.calc_loop_triangles()
    t = np.empty(len(m.loop_triangles) * 3, "i")
    m.loop_triangles.foreach_get("vertices", t)
    t = t.reshape(-1, 3)
    if o == head:
        assert np.array_equal(t, np.load("M05.npz")["f"])
    assert m.color_attributes.get("Pigment") is not None
    assert o.material_slots[0].material.name.startswith("Pigment")
    return v, t


def topology(v, t):
    n = len(v)
    e = t.astype("int64").ravel()
    f = np.roll(t, -1, 1).ravel().astype("int64")
    edges = np.sort(np.minimum(e, f) * n + np.maximum(e, f))
    pairs, ct = np.unique(edges, return_counts=True)
    flipped = (np.sort(e * n + f) != np.sort(f * n + e)).sum()
    a, b, c = v[t].transpose(1, 0, 2)
    normals = np.cross(b - a, c - a)
    print(
        "V E F Euler",
        n,
        len(pairs),
        len(t),
        n - len(pairs) + len(t),
        "boundary",
        sum(ct == 1),
        "nonmanifold edges",
        sum(ct > 2),
        "orientation mismatch",
        flipped,
        "zero area",
        int((np.linalg.norm(normals, axis=1) == 0).sum()),
        "volume cm3",
        round(float((a * normals).sum() / 6000), 3),
        flush=True,
    )


def compact(v, t):
    u, rev = np.unique(t.reshape(-1), return_inverse=True)
    return BVHTree.FromPolygons(v[u].tolist(), rev.reshape(-1, 3).tolist(), all_triangles=True)


def hits(v, t):
    z = v[t, 2]
    lo, hi = z.min(1), z.max(1)
    pairs = set()
    for a in np.arange(-5, 255, 6):
        ix = np.flatnonzero((lo <= a + 6) & (hi >= a))
        if not len(ix):
            continue
        tree = compact(v, t[ix])
        for i, j in tree.overlap(tree):
            if i >= j:
                continue
            u, w = ix[i], ix[j]
            if not set(t[u]) & set(t[w]):
                pairs.add((u, w))
    print("nonadjacent skin intersections", len(pairs), list(pairs)[:6], flush=True)


v, t = unpack(head)
topology(v, t)
x, y, z = v.T
d = -y
x = abs(x)
h = z - 155.52 - 0.103 * (x - 32)
a = np.clip(1 - ((x - 32) / 15) ** 2, 0, 1)
out = (h > 5.24 * a**0.88 + 0.6) | (h < -4.02 * a**0.91 - 0.6) | (x > 47.6) | (x < 16.4)
q = ((x - 32.3) / 17.9) ** 2 + ((d - 57.8) / 15.2) ** 2 + ((z - 156) / 14.6) ** 2
print("anterior skin inside eye outside opening", sum(out & (q < 1) & (d > 57.8)), flush=True)
for o in objects:
    if o == head:
        continue
    V, T = unpack(o)
    mask = np.all((v >= V.min(0) - 2) & (v <= V.max(0) + 2), 1)
    cut = t[mask[t].any(1)]
    pairs = compact(v, cut).overlap(compact(V, T))
    print(o.name, "skin contact pairs", len(pairs), "top", V[V[:, 2].argmax()])
    topology(V, T)
hits(v, t)


# Independent frontal depth comparison of the two completed fields.
def sample(v, t):
    b = compact(v, t[v[t, 1].min(1) < -20])
    xyz = [(x, z) for z in range(63, 196, 2) for x in range(0, 55, 2)]
    a = np.array(
        [
            pt.y if (pt := b.ray_cast((x, -155, z), (0, 1, 0))[0]) is not None else np.nan
            for x, z in xyz
        ]
    )
    return np.array(xyz), -a


p, g = sample(v, t)
plain = np.load("plain.npz")
_, base = sample(plain["v"], plain["f"])
delta = g - base
x, z = p.T
for title, mask in [
    ("midface", (x < 46) & (z >= 80)),
    ("cheek", (x >= 25) & (x <= 48) & (z >= 110) & (z <= 145)),
    ("jaw", (x < 36) & (z <= 80)),
    ("bridge", (x < 10) & (z > 142) & (z < 165)),
    ("lip", (x < 19) & (z >= 85) & (z < 99)),
]:
    a = delta[mask & np.isfinite(delta)]
    print(
        title,
        len(a),
        "mean abs",
        round(abs(a).mean(), 3),
        "5 50 95 signed",
        np.percentile(a, [5, 50, 95]).round(3),
    )

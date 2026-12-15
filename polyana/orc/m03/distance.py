"""Sample two local signed distance grids on the deformed Smart 1, without remeshing."""

import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree

V = np.load("coarse.npy")
# In X,D,Z space the winding is reflected. Restore outward normals.
t = np.load("base.npz")["tri"][:, ::-1]
skin = t[np.load("groups.npy")[t[:, 0]] == 0]
tree = BVHTree.FromPolygons(V.tolist(), skin.tolist(), all_triangles=True)


def sdf(x, y, z):
    p = Vector((x, y, z))
    q, n, i, d = tree.find_nearest(p)
    return d if (p - q).dot(n) >= 0 else -d


for name, x0, x1, y0, y1, z0, z1 in [
    ("brow", -72, 72, 37, 106, 145, 222),
    ("chin", -52, 52, 48, 110, 24, 90),
]:
    bounds = (x0, y0, z0)
    D = np.array(
        [
            [[sdf(x, y, z) for z in range(z0, z1 + 1)] for y in range(y0, y1 + 1)]
            for x in range(x0, x1 + 1)
        ],
        dtype=np.float32,
    )
    print(name, D.shape, "outside", D[-1, -1, -1], flush=True)
    np.savez("grid_" + name + ".npz", origin=bounds, field=D)

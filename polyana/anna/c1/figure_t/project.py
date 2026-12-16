"""Interpolate the three body offsets onto the other three stock meshes. Blender background."""

from mathutils import Vector
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
from pathlib import Path
import numpy as np
import sys, json

w = Path(sys.argv[-2])
raw = Path(sys.argv[-1]).read_bytes()
n = int.from_bytes(raw[:4], "little")
p = np.frombuffer(raw, "<f4", 3 * n, 4).reshape(-1, 3)
t = np.frombuffer(raw, "<u4", offset=4 + 48 * n).reshape(-1, 3)


def read(lod):
    ref = json.loads((w / f"ref{lod}.json").read_text())
    return np.array([ref[str(i)] for i in range(len(ref))])


v = read(0)
x, y, z = v.T
k = np.clip((134 - z) / 4, 0, 1)
a = np.zeros_like(v)
a[:, 1] = (
    1.8
    * np.clip((y - 5) / 8, 0, 1)
    * np.exp(-(((z - 124.6) / 6.7) ** 2))
    * np.clip((18 - abs(x)) / 6, 0, 1)
    * k
    * k
    * (3 - 2 * k)
)
src = {"AnnaBustE": a}
for name, tag in [("Slimt8", "t8"), ("Curvea4T", "a4T")]:
    tab = json.loads((w / f"Body_{tag}.json").read_text())
    val = np.array([tab[str(i)] for i in range(len(v))])
    assert np.abs(val[:, 0] - v).max() < 0.0001
    src[name] = val[:, 1].copy()
for arr in src.values():
    arr[np.linalg.norm(arr, axis=1) <= 0.001] = 0


def save(lod, data):
    with (w / f"morph{lod}.json").open("x") as f:
        json.dump(
            {
                key: {
                    i: d.tolist()
                    for i, d in enumerate(arr)
                    if np.linalg.norm(d) > 0.001
                }
                for key, arr in data.items()
            },
            f,
        )
    print(
        "FIGURE transfer",
        lod,
        [
            (key, round(float(np.linalg.norm(d, axis=1).max()), 4))
            for key, d in data.items()
        ],
    )


save(0, src)
tree = KDTree(len(v))
for i, pt in enumerate(v):
    tree.insert(pt, i)
tree.balance()
match = [tree.find(pt) for pt in p]
assert max(row[2] for row in match) < 0.001
tri = np.array([row[1] for row in match])[t]
bvh = BVHTree.FromPolygons(v.tolist(), tri.tolist(), all_triangles=True)
axes = [Vector(x) for x in np.eye(3)]
for lod in range(1, 4):
    q = read(lod)
    dist = []
    result = {name: np.zeros_like(q) for name in src}
    for i, pt in enumerate(q):
        point, normal, j, dd = bvh.find_nearest(pt)
        dist.append(dd)
        ids = tri[j]
        weights = np.array(barycentric_transform(point, *map(Vector, v[ids]), *axes))
        assert np.isfinite(weights).all() and weights.min() > -0.01
        for key, arr in src.items():
            result[key][i] = weights @ arr[ids]
    print("FIGURE projection cm", lod, np.percentile(dist, [50, 99, 100]))
    save(lod, result)

"""Vertex offsets for C1. Distances in mm, independently matched by position."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
from scipy.spatial import cKDTree

root = Path(sys.argv[1])
p = root / "cache/amber"
u = np.array(json.loads((p / "verts0.json").read_text())) * 10
b = np.load(root / "cache/b1.npz")
d, idx = cKDTree(u).query(b["V"] * [1, -1, 1])
assert d.max() < 0.001
F = idx[b["F"][b["skin"]]]
e = np.unique(
    np.sort(np.vstack([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]), axis=1), axis=0
)
edges = coo_matrix(
    (np.linalg.norm(u[e[:, 0]] - u[e[:, 1]], axis=1), e.T), shape=(len(u), len(u))
).tocsr()
x, y, z = u.T


def ease(t):
    t = t.clip(0, 1)
    return t * t * (3 - 2 * t)


delta = np.zeros_like(u)
for side, center, extent in [(-1, [-103, -32, 1602], 43), (1, [110, -38, 1609], 36)]:
    seed = np.argmin(np.linalg.norm(u - center, axis=1))
    dist = dijkstra(edges, directed=False, indices=seed)
    q = side * x - 0.35 * y
    dz = z - center[2]
    # A tapered extension of the outer helix, with the lobe and ear canal anchored.
    taper = np.sqrt((dz + 1) ** 2 + 5) - np.sqrt(5)
    w = (q - q[seed] + 24 - taper * 0.69) / 24
    w = np.maximum(w, 0) ** 1.48 * ease((49 - dist) / 18)
    w /= w.max()
    delta[:, 0] += side * w * extent
    delta[:, 1] -= w * extent * 0.38
    lift = 9 * ease((55 - dist) / 28) * ease((z - 1565) / 35) if side < 0 else 0
    delta[:, 2] += lift + w * (1617 - center[2] - (9 if side < 0 else 0) - 0.36 * dz)
    print(
        side, seed, u[seed], (u + delta)[np.argmax(w)], np.sum(w > 0), dist[w > 0].max()
    )
deform = u + delta
ratio = np.linalg.norm(deform[e[:, 0]] - deform[e[:, 1]], axis=1) / np.maximum(
    0.00001, np.linalg.norm(u[e[:, 0]] - u[e[:, 1]], axis=1)
)
print("edge", np.percentile(ratio[abs(ratio - 1) > 0.0001], [0, 10, 50, 95, 100]))
A = np.unique(b["F"][b["skin"]])
np.save(p / "blender_delta.npy", delta[idx[A]] * [1, -1, 1] * 0.001)
changes = {i: list(a / 10) for i, a in enumerate(delta) if np.linalg.norm(a) > 0.0001}
(p / "ears.json").write_text(json.dumps(changes))
print("changed", len(changes))

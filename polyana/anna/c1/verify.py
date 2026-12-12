import json
import sys
from pathlib import Path

import numpy as np
from mathutils.bvhtree import BVHTree

root = Path(sys.argv[-1])
cache = root / "cache"
src = np.load(cache / "b1.npz")
V = np.load(cache / "positions_mm.npy")
F = src["F"][src["skin"]]
idx = np.unique(F)
ref = np.load(cache / "reference.npz")
a = BVHTree.FromPolygons(ref["V"].tolist(), ref["F"].tolist(), all_triangles=True)
b = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
d = []
for x, y, z in V[idx]:
    if not (abs(x - 5) < 68 and y < -72 and 125 < z < 303):
        continue
    pt = b.ray_cast((x, -300, z), (0, 1, 0))[0]
    if pt and abs(pt[1] - y) < 0.2:
        d.append(a.find_nearest((x, y, z))[3])
print(len(d), np.percentile(d, [50, 90, 99]))
assert len(d) > 7000 and np.median(d) < 2
(root / "results/fit.json").write_text(
    json.dumps(
        {
            "samples": len(d),
            "median_mm": float(np.median(d)),
            "p90_mm": float(np.percentile(d, 90)),
        },
        indent=2,
    )
)

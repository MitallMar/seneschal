"""Blender background. Check non-neighbor intersections with the affected surface."""

from mathutils.bvhtree import BVHTree
from pathlib import Path
import numpy as np, json, sys

run = sys.argv[-1]
w = Path(__file__).parent
base = w.parents[1] / "Anna_C1/UE59_ChinLab/Saved/ChinQA"
result = {}


def scan(p, t, changed):
    region = (np.abs(p[:, 0]) < 90) & (p[:, 1] > -10) & (p[:, 2] < 1550) & (p[:, 2] > 1320)
    sel = np.flatnonzero(region[t].any(1) | changed)
    f = t[sel]
    idx, inv = np.unique(f, return_inverse=True)
    bvh = BVHTree.FromPolygons(
        p[idx].tolist(), inv.reshape(-1, 3).tolist(), all_triangles=True, epsilon=0.0
    )
    pairs = [
        (int(sel[i]), int(sel[j]))
        for i, j in bvh.overlap(bvh)
        if (changed[sel[i]] or changed[sel[j]]) and not set(f[i]).intersection(f[j])
    ]
    return pairs


for row in json.loads((w / f"lab/{run}/geometry.json").read_text()):
    tag = row["tag"]
    data = (base / f"{run}_{tag}.bin").read_bytes()
    n = int.from_bytes(data[:4], "little")
    v, d, a, b = np.frombuffer(data, "<f4", 12 * n, 4).reshape(4, n, 3) * 10
    t = np.frombuffer(data, "<u4", offset=4 + 48 * n).reshape(-1, 3)
    changed = (d != 0).any(1)[t].any(1)
    result[tag] = [scan(x, t, changed) for x in (a, b)]
    if tag.startswith("lod") or any(result[tag]):
        print(tag, *map(len, result[tag]), flush=True)
(w / f"lab/{run}/contact.json").write_text(json.dumps(result))
print("Checked", len(result))

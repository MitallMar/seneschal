"""Transfer the ear field to lower face LODs, without modifying their topology."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

p = Path(sys.argv[1]) / "cache/honey"


def verts(i):
    return np.array(json.loads((p / f"verts{i}.json").read_text())) * 10


v = verts(0)
assert np.allclose(
    v, 10 * np.array(json.loads((p.parent / "amber/verts0.json").read_text()))
)
tree = cKDTree(v)
delta = np.zeros_like(v)
for i, t in json.loads((p.parent / "amber/ears.json").read_text()).items():
    delta[int(i)] = np.array(t) * 10
for lod in range(1, 8):
    w = verts(lod)
    d, idx = tree.query(w, k=6)
    weight = 1 / np.maximum(d, 0.0001) ** 2
    shift = np.sum(delta[idx] * weight[:, :, None], axis=1) / weight.sum(1)[:, None]
    shift[np.abs(w[:, 0]) < 73] = 0
    move = np.linalg.norm(shift, axis=1) > 0.01
    assert np.all((w[move, 2] > 1540) & (w[move, 2] < 1660) & (w[move, 1] < 28))
    print(
        lod,
        len(w),
        move.sum(),
        np.round(np.percentile(d[move, 0], [50, 95, 100]), 3),
        np.round((w + shift)[move, 0].min(), 2),
        np.round((w + shift)[move, 0].max(), 2),
    )
    (p / f"ear{lod}.json").write_text(
        json.dumps({int(i): (shift[i] / 10).tolist() for i in np.flatnonzero(move)})
    )

"""Подгонка B1 к проекционным камерам Анны. Геометрия и UV остаются неизменными."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

root = Path(sys.argv[-1])
cache = root / "cache"
src = np.load(cache / "b1.npz")
V = src["V"].astype("d")
F = src["F"][src["skin"]]
idx = np.unique(F)
ref = np.load(cache / "reference.npz")
A = ref["V"]
N = ref["N"]
assert len(idx) == 24414
nose = V[V[:, 1].argmin()]
tip = A[A[:, 1].argmin()]
tree = cKDTree(A)
# Начальная оценка из паспорта переноса FBX, без привязки к расположению старого проекта.
meta = json.loads(
    (
        root.parents[1] / "02_Наша_версия/05_MetaHuman/B1_bake/step4_report.json"
    ).read_text(encoding="utf-8-sig")
)
scale = meta["fbx_to_anna_transform"]["scale"]
R = np.eye(3)
center = tip.copy()
for step in range(40):
    P = (V - nose) @ R.T * scale + center
    W = P[idx]
    x, y, z = W.T
    valid = (y < -50) & (abs(x - 5) < 80) & (z > 131) & (z < 325)
    Q = W[valid]
    dist, j = tree.query(Q)
    n = N[j]
    residual = ((Q - A[j]) * n).sum(1)
    w = (1 / (1 + (dist / max(1.6, 6 - step * 0.5)) ** 2))[:, None]
    design = np.c_[np.cross(Q - center, n), n]
    d = np.linalg.lstsq(design * w, -residual * w.ravel(), rcond=None)[0]
    R = Rotation.from_rotvec(d[:3]).as_matrix() @ R
    center += d[3:]
    if np.linalg.norm(d) < 1e-5:
        break
P = (V - nose) @ R.T * scale + center
print("scale", scale, "rotation", R, "center", center)
for k in [3, 4]:
    pt = P[np.unique(src["F"][src["mat"] == k])]
    print("eye", k, pt.min(0), pt.max(0))
np.save(cache / "positions_mm.npy", P.astype("f"))
np.savez(cache / "pose.npz", R=R, scale=scale, t=center - R @ nose * scale)

"""Растр DiffuseUV по углам, начало массива на верхней строке PNG."""

import sys
from pathlib import Path

import numpy as np

root = Path(sys.argv[-1])
cache = root / "cache"
size = 4096
src = np.load(cache / "b1.npz")
V = np.load(cache / "positions_mm.npy")
F = src["F"][src["skin"]]
uv = src["uv"][src["skin"]].astype("d")
uv[:, :, 1] = 1 - uv[:, :, 1]
uv = uv * size - 0.5
Q = V[F]
fn = np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])
N = np.zeros_like(V)
for i in range(3):
    np.add.at(N, F[:, i], fn)
N /= np.maximum(np.linalg.norm(N, axis=1, keepdims=True), 1.0e-10)
lo = np.maximum(np.floor(uv.min(1)).astype(int), 0)
hi = np.minimum(np.ceil(uv.max(1)).astype(int), size - 1)
count = (hi - lo + 1).prod(axis=1)
assert np.all(count >= 0)
a = uv[:, 0]
u = uv[:, 1] - a
v = uv[:, 2] - a
det = u[:, 0] * v[:, 1] - u[:, 1] * v[:, 0]
G = np.full((size * size,), -1, "i")
weights = np.zeros((size * size, 2), "f")
bounds = np.searchsorted(np.cumsum(count), np.arange(0, count.sum(), 900000))
for start, end in zip(bounds, np.r_[bounds[1:], len(F)]):
    if start == end:
        continue
    ids = np.arange(start, end)
    ids = ids[abs(det[ids]) > 1e-8]
    t = np.repeat(ids, count[ids])
    r = np.arange(len(t)) - np.repeat(np.cumsum(count[ids]) - count[ids], count[ids])
    yy, xx = np.divmod(r, hi[t, 0] - lo[t, 0] + 1)
    xx += lo[t, 0]
    yy += lo[t, 1]
    dx = xx - a[t, 0]
    dy = yy - a[t, 1]
    b = (dx * v[t, 1] - dy * v[t, 0]) / det[t]
    c = (u[t, 0] * dy - u[t, 1] * dx) / det[t]
    keep = (b >= -1e-6) & (c >= -1e-6) & (b + c <= 1.000001)
    q = yy[keep] * size + xx[keep]
    G[q] = t[keep]
    weights[q, 0] = b[keep]
    weights[q, 1] = c[keep]
idx = np.flatnonzero(G >= 0).astype("i")
print("texels", len(idx), "fraction", len(idx) / size**2, flush=True)
xyz = np.empty((len(idx), 3), "f")
nor = np.empty_like(xyz)
for j in range(0, len(idx), 400000):
    s = slice(j, j + 400000)
    q = idx[s]
    tri = F[G[q]]
    bc = weights[q]
    w = np.c_[1 - bc.sum(1), bc]
    for out, inp in ((xyz, V), (nor, N)):
        out[s] = (w[:, :, None] * inp[tri]).sum(1)
nor /= np.maximum(np.linalg.norm(nor, axis=1, keepdims=True), 1e-8)
x, y, z = xyz.T
mask = (y < -109) & (abs(x - 6) < 18) & (abs(z - 215) < 12)
print("nose", mask.sum(), nor[mask, 1].mean())
assert mask.sum() > 1000 and nor[mask, 1].mean() < -0.25
np.savez(cache / "uv.npz", idx=idx, P=xyz, N=nor)

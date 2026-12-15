"""Spatially regularized scalar radius changes. No tangential correction."""

import sys
import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.linalg import spsolve
from geom import X, E, T, smoothstep as step


def length(x):
    return np.linalg.norm(x, axis=-1)


def protect(Y, u, r, eligible):
    # Project onto a local lower bound for signed triangle area, scalar DOFs only.
    v = X[T]
    n = np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0])
    area = length(n)
    n /= area[:, None]
    v = Y[T]
    ref = np.sum(n * np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), 1)
    floor = np.minimum(0.105 * area, 0.91 * ref)
    for _ in range(40):
        v = (Y + r[:, None] * u)[T]
        gap = floor - np.sum(n * np.cross(v[:, 1] - v[:, 0], v[:, 2] - v[:, 0]), 1)
        ix = np.flatnonzero(gap > 0)
        if not len(ix):
            break
        j = T[ix]
        grad = np.cross(v[ix][:, [1, 2, 0]] - v[ix][:, [2, 0, 1]], n[ix, None, :])
        dr = np.sum(grad * u[j], 2) * eligible[j]
        corr = dr * ((gap[ix] + 0.012 * area[ix]) / np.maximum(1e-10, np.sum(dr**2, 1)))[:, None]
        r += np.bincount(j.ravel(), weights=corr.ravel(), minlength=len(r)) / np.maximum(
            1, np.bincount(j.ravel(), minlength=len(r))
        )
    return r


def solve(name, suffix):
    Y = np.load(name + ".npy")
    a = np.load(name + suffix + "_rays.npz")
    raw, h, u, eligible = (a[k] for k in ("raw", "confidence", "u", "eligible"))
    x, d, z = X.T
    x = abs(x)
    R = name == "S"
    margin = step((d - 18) / 42) * step((94 - x) / 19) * step((z - 46) / 32) * step((289 - z) / 40)
    lip = step((61 - x) / 15) * step((z - 76) / 24) * step((153 - z) / 19)
    eye = step((25 - abs(x - 41)) / 12) * step((19 - abs(z - 200)) / 11)
    margin *= (1 - lip * step((108 - d) / 19)) * (1 - 0.82 * eye)
    w = step((h - 0.16) / 0.43) * step((57 - abs(raw)) / 18)
    # No rays from other components. Neighbours are original mesh edges only.
    i, j = E.T
    diff = length(Y[i] - Y[j])
    strength = (3.6 if R else 2.45) ** 2 / np.maximum(diff, 0.018) ** 2
    W = coo_matrix((strength, (i, j)), shape=(len(X),) * 2).tocsr()
    W = W + W.T
    L = diags(np.asarray(W.sum(1)).ravel()) - W
    mass = w + 0.022 + 2.5 * (~eligible) + 0.44 * (1 - margin)
    H = L + diags(mass)
    limit = 23 if R else 8
    alpha = 0.86 if R else 0.79
    rhs = w * margin * alpha
    delta = spsolve(H, np.column_stack([rhs * limit * np.tanh(raw / limit), rhs]))
    dr, mask = delta.T
    taper = step((d - 18) / 20) * step((94 - x) / 9) * step((z - 46) / 17) * step((289 - z) / 21)
    taper *= 1 - step((80 - x) / 22) * step((z - 60) / 24) * step((163 - z) / 20) * step(
        (118 - d) / 30
    )
    taper *= 1 - step((65 - x) / 10) * step((76 - z) / 12) * step((101 - d) / 12)
    # Protect the open temple slit from the effect of grazing ray changes.
    taper *= 1 - step((x - 52) / 11) * step((z - 218) / 16) * step((60 - d) / 13)
    dr *= taper * eligible
    mask *= taper * eligible
    # A tiny returning nasal fold is prone to self-contact even at mid-weight.
    for sign in (-1, 1):
        dist = length(X - [19.75 * sign, 91.5, 181])
        blend = step((15 - dist) / 9)
        sel = dist < 6
        dr += (np.mean(dr[sel]) - dr) * blend
    # The two banks of the same pre-existing slit must move together.
    for ids in (
        [22428, 22429, 22430, 22432],
        [22403, 22404, 22405],
        [22433, 22434, 22435],
        [9646, 9647, 9648],
        [9639, 9640],
        [9484, 9485],
        [9489, 9490],
        [16554, 16555],
        [16558, 16559],
    ):
        if eligible[ids].all():
            dr[ids] = dr[ids].mean()
    dr = protect(Y, u, dr.copy(), eligible)
    V = Y + u * dr[:, None]
    used = h > 0
    print(
        name,
        suffix,
        "valid",
        used.sum(),
        "of",
        eligible.sum(),
        "change",
        np.percentile(dr[used], [0, 10, 50, 90, 100]),
        "MAE radius",
        abs(raw[used]).mean(),
        abs((raw - dr)[used]).mean(),
        "outside",
        abs(dr[~eligible]).max(),
    )
    np.savez(name + suffix + "_field.npz", dr=dr, mask=mask)
    return V


for name in sys.argv[1:]:
    v = solve(name, "")
    s = solve(name, "_shift")
    a = np.load(name + "_rays.npz")
    ix = (a["confidence"] > 0) & (np.load(name + "_shift_rays.npz")["confidence"] > 0)
    print("5mm sensitivity", ix.sum(), np.percentile(length(v - s)[ix], [50, 95, 100]))
    np.save({"S": "R", "L": "G"}[name] + ".npy", v)

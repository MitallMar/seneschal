"""Analyse cross sections in cm and compare normal directions on the tunic."""

import numpy as np


def section(p, t, z):
    a = p[t].reshape(-1, 3)
    b = p[t[:, [1, 2, 0]]].reshape(-1, 3)
    k = (a[:, 2] < z) & (b[:, 2] >= z)
    v = b[k] - a[k]
    return a[k] + v * ((z - a[k, 2]) / v[:, 2])[:, None]


a, b = [np.load(f"t8/{label}Tunic.npz") for label in "ES"]


def norm(g):
    x, y, z = g["p"][g["f"]].transpose(1, 0, 2)
    return np.cross(y - x, z - x)


bad = (norm(a) * norm(b)).sum(1) <= 0
print(np.where(bad), b["p"][b["f"][bad]].mean(1) / 10)
for z, k in [(119, "Body"), (119, "Tunic"), (91, "Trousers"), (68, "Trousers")]:
    for l in "ES":
        g = np.load("t8/" + l + ".npz")
        p = section(g[k], g[k + "_t"], z)
        if z == 119:
            p = p[abs(p[:, 0]) < 20]
        print(z, k, l, np.ptp(p, axis=0))

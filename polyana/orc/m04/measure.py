"""Blender background. Indexed calipers and fixed independent frontal samples."""

import numpy as np
from mathutils.bvhtree import BVHTree

a = np.load("base.npz")
X = (a["co"] @ a["matrix"][:3, :3].T + a["matrix"][:3, 3]) * [300, -300, 300]
g = np.load("groups.npy")
t = a["tri"]
t = t[g[t[:, 0]] == 0]


def index(p):
    return int(np.argmin(np.linalg.norm(X - p, axis=1) + 1000 * (g != 0)))


calipers = [
    [index([side * x, d, z]) for side in (-1, 1)]
    for x, d, z in [(90, 35, 181), (94, 20, 110), (31, 105, 169), (60, 95, 113)]
]
lips = [index(p) for p in [[0, 125, 130], [0, 129, 110]]]
print("cheek jaw nose mouth lips", calipers, lips)
# Probe sites not included in the RBF landmark list. F6 still supplies the depth field.
samples = [
    (side * x, z)
    for x, z in [
        (18, 192),
        (42, 181),
        (27, 169),
        (49, 137),
        (36, 119),
        (12, 106),
        (34, 80),
        (18, 66),
    ]
    for side in [-1, 1]
]


def sample(V, F):
    tree = BVHTree.FromPolygons(V.tolist(), F.tolist(), all_triangles=True)
    return np.array([tree.ray_cast((x, 200, z), (0, -1, 0))[0].y for x, z in samples])


anna = np.load("donor.npz")
ref = sample(anna["v"], anna["t"])
for name in ["Basis", "S", "R", "M03", "L", "G"]:
    V = X if name == "Basis" else np.load(name + ".npy")
    widths = np.ptp(V[calipers, 0], axis=1)
    print(
        name,
        "widths",
        widths.round(2),
        "ratios",
        np.round(widths[1:] / widths[0], 3),
        "lip depth from eye pole plane",
        np.round(V[lips, 1] - (73.5 if name == "Basis" else 69), 2),
    )
    if name != "Basis":
        errors = np.abs(sample(V, t) - ref)
        print(
            "depth abs errors",
            errors.reshape(-1, 2).mean(1).round(2),
            "mean",
            round(errors.mean(), 3),
        )
    if name in ["R", "G"]:
        Y = np.load(("S" if name == "R" else "L") + ".npy")
        d = V - Y
        print(
            "max motion",
            np.linalg.norm(d, axis=1).max(),
            "ears and other parts",
            abs(d[(abs(X[:, 0]) >= 94) | (g != 0)]).max(),
        )
        assert np.allclose(np.cross(Y - [0, 0, 156], d), 0, atol=1.0e-8)
        assert np.all(d[(abs(X[:, 0]) >= 94) | (g != 0)] == 0)

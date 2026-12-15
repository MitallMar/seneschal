"""Tools in a local analysis frame: X right, D towards camera, Z up."""

import numpy as np
from scipy.sparse import coo_matrix, diags
from scipy.sparse.csgraph import connected_components

data = np.load("base.npz")
M = data["matrix"]
T = data["tri"]
E = data["edges"]
X = (data["co"] @ M[:3, :3].T + M[:3, 3]) * [300, -300, 300]
A = coo_matrix((np.ones(len(E)), E.T), shape=(len(X),) * 2).tocsr()
A = A + A.T
N, G = connected_components(A, directed=False)
assert N == 7 and (np.bincount(G) == [22874, 458, 544, 26, 1209, 458, 1187]).all()
P = diags(1 / np.asarray(A.sum(axis=1)).ravel()) @ A


def smoothstep(x):
    a = np.clip(x, 0.0, 1.0)
    return a * a * (3 - 2 * a)


def section(V, ax, value):
    a = V[T]
    a = a[((a[:, :, ax].min(1) <= value) & (a[:, :, ax].max(1) > value))]
    b = np.roll(a, 1, 1)
    q = (a[:, :, ax] <= value) & (b[:, :, ax] > value)
    p = a[q]
    r = b[q]
    return p + (r - p) * ((value - p[:, ax]) / (r[:, ax] - p[:, ax]))[:, None]


def report(V, Z):
    points = V[G == 0]
    print("z  x_max,dep, d_min  center -> front depth per 10")
    for z in Z:
        q = section(V, 2, z)
        q = q[q[:, 0] >= -0.1]
        q = q[
            ((q[:, 1] > 18) | (q[:, 0] < 99))
            & ((q[:, 1] > 12) | (q[:, 0] < 92) | (z > 225) | (z < 135))
        ]
        if not len(q):
            continue

        def nearest(x):
            p = q[abs(q[:, 0] - x) < 3]
            return "    " if not len(p) else "%4i" % round(p[:, 1].max())

        print(
            "%3d %5.1f %5.1f %5.1f" % (z, q[:, 0].max(), q[q[:, 0].argmax(), 1], q[:, 1].min()),
            "".join(nearest(x) for x in range(0, 101, 10)),
        )


if __name__ == "__main__":
    report(
        X,
        [
            12,
            35,
            42,
            50,
            60,
            75,
            90,
            100,
            110,
            115,
            120,
            125,
            133,
            145,
            155,
            165,
            175,
            185,
            192,
            198,
            202,
            206,
            210,
            215,
            220,
            225,
            230,
            240,
            250,
            265,
            280,
            290,
        ],
    )
    for g in [0, 5, 6]:
        v = X[G == g]
        print("part", g, "extrema", v[v.argmax(0)].round(2))
    print("centerline")
    q = section(X, 0, 0.1)
    print(q[(q[:, 1] > 80) & (q[:, 2] < 240)][::2, 1:].round(1).T)

"""Limit strain near short edges, then check oriented area along the morph."""

import numpy as np
from geom import E, G, P, T, X, smoothstep
from sculpt import bell

S = smoothstep


def form(Y):
    x, d, z = Y.T
    s = np.sign(x)
    x = abs(x)
    R = Y.copy()
    front = S((d - 25) / 35)
    # Ala, border of the nose, tip
    R[:, 1] -= front * (
        3.25 * bell(x - 9, 6.9) * bell(z - 126, 11) + 1.3 * bell(x, 10) * bell(z - 131, 13)
    )
    R[:, 1] += front * (
        3.1 * bell(x - 22, 7) * bell(z - 119, 11) + 2.5 * bell(x - 25, 10) * bell(z - 130, 13)
    )
    R[:, 2] += front * (
        1.4 * bell(x, 10) * bell(z - 130, 10) - 2.5 * bell(x - 16, 9) * bell(z - 128, 7)
    )
    R[:, 0] += (
        front
        * s
        * (0.9 * bell(x - 18, 6) * bell(z - 117, 11) - 1.9 * bell(x - 9, 6) * bell(z - 133, 9))
    )
    # Mouth corners relax at rest, narrow philtrum, smooth cheek
    skin = G == 0
    R[:, 1] += (
        front
        * skin
        * (
            3.3 * bell(x - 25, 9) * bell(z - 94, 6)
            + 2.8 * bell(x - 17, 8) * bell(z - 96, 7)
            + 2.1 * bell(x - 3, 13) * bell(z - 95, 4)
        )
    )
    R[:, 1] += (
        front
        * skin
        * (1.6 * bell(x - 3, 11) * bell(z - 84, 4) - 1.9 * bell(x - 7, 12) * bell(z - 75, 6))
    )
    R[:, 1] += (
        front
        * skin
        * (3.0 * bell(x - 31, 10) * bell(z - 95, 15) + 1.8 * bell(x - 42, 10) * bell(z - 105, 16))
    )
    R[:, 1] -= front * 1.6 * bell(x - 37, 17) * bell(z - 134, 9)
    R[:, 2] += (
        front
        * skin
        * (1.6 * bell(x - 28, 8) * bell(z - 88, 9) - 1.5 * bell(x - 13, 6) * bell(z - 90, 4))
    )
    R[:, 0] -= s * 1.9 * bell(x - 23, 13) * bell(z - 58, 14) * front
    tooth = (G == 1) | (G == 5)
    R[:, 1] += tooth * (1.0 + 1.9 * bell(z - 97, 5)) * S((z - 83) / 10)
    R[:, 0] -= s * tooth * 1.5 * bell(z - 100, 7)
    R[:, 1] += front * 2.7 * bell(x - 34, 30) * bell(z - 179, 14)
    R[:, 2] += front * bell(x - 33, 20) * bell(z - 156, 7) * (0.75 - 0.05 * (x - 32))
    # feature-preserving fairing at cheek and temple
    w = (
        front
        * skin
        * np.maximum.reduce(
            [
                0.32 * bell(x - 32, 8) * bell(z - 108, 12),
                0.23 * bell(x - 28, 10) * bell(z - 131, 9),
                0.43 * bell(x - 51, 13) * bell(z - 144, 4),
                0.185 * bell(x - 17, 9) * bell(z - 125, 6),
            ]
        )
    )
    for i in range(13):
        R += w[:, None] * (P @ R - R)
    # Blend back towards the smooth base, retaining the reduced nose tip.
    alpha = 0.18 + 0.49 * bell(z - 124, 14) * bell(x, 15) + 0.43 * bell(z - 148, 12)
    R = Y + (R - Y) * alpha[:, None]
    R[:, 1] -= front * (
        2.5 * bell(x - 28, 25) * bell(z - 171, 11) + 0.85 * bell(x - 4, 9) * bell(z - 120, 7)
    )
    R[:, 1] += front * 2.7 * bell(x - 28, 30) * bell(z - 205, 23)
    R[:, 1] += (
        skin
        * front
        * (1.9 * bell(x - 18, 8) * bell(z - 92, 8) + 1.4 * bell(x - 22, 10) * bell(z - 87, 5))
    )
    R[:, 1] -= tooth * 1.65 * bell(z - 87, 3.8)
    R[:, 0] += s * 1.6 * bell(x - 21, 13) * bell(z - 66, 12) * front
    R[:, 0] += s * 1.25 * bell(x - 61, 18) * bell(z - 91, 22)
    R[:, 0] += s * 1.5 * bell(x - 13, 5) * bell(z - 136, 11) * front
    R[:, 2] += front * bell(x - 30, 17) * bell(z - 151, 7) * 0.62
    # Blend alar rims into the face and retain a rounder tip.
    R[:, 2] += front * (
        1.9 * bell(x, 8) * bell(z - 124, 8) - 1.6 * bell(x - 15, 8) * bell(z - 128, 9)
    )
    R[:, 1] += front * (
        1.45 * bell(x, 8) * bell(z - 124, 10) - 0.85 * bell(x - 15, 8) * bell(z - 130, 10)
    )
    R[:, 1] += front * (2.1 * bell(x - 21, 9) * bell(z - 117, 10) * S((94 - d) / 16))
    R[:, 1] += front * 1.65 * bell(x - 26, 11) * bell(z - 110, 11)
    R[:, 2] += front * 0.58 * bell(x - 29, 9) * bell(z - 89, 9)
    R[:, 1] += (
        front
        * skin
        * (2.25 * bell(x - 25, 8) * bell(z - 92, 8) + 1.4 * bell(x, 13) * bell(z - 84, 5))
    )
    R[:, 1] -= front * 1.3 * bell(x - 4, 9) * bell(z - 99, 5)
    R[:, 1] -= front * 1.6 * bell(x - 12, 13) * bell(z - 170, 12)
    R[:, 1] += front * 1.2 * bell(x - 48, 12) * bell(z - 166, 9)
    R[:, 0] += s * 1.7 * bell(x - 67, 14) * bell(z - 180, 31)
    R[:, 2] -= front * 0.49 * bell(x - 32, 13) * bell(z - 161, 5)
    R[:, 2] -= front * 0.6 * bell(x - 28, 9) * bell(z - 152, 4)
    R[:, 1] += tooth * 0.6 * bell(z - 96, 7)
    R[:, 0] -= tooth * s * 0.85 * bell(z - 89, 7)
    R[:, 0] -= 0.78 * front * s * bell(x - 19, 7) * bell(z - 121, 8)
    R[:, 1] -= front * 1.1 * bell(x - 38, 19) * bell(z - 176, 12)
    R[:, 1] += front * 2.7 * bell(x - 15, 34) * bell(z - 209, 28)
    R[:, 1] += front * 1.7 * bell(x - 10, 15) * bell(z - 64, 11)
    R[:, 0] += s * 1.6 * bell(x - 27, 14) * bell(z - 58, 17) * front
    R[:, 1] += tooth * 1.0 * bell(z - 91, 7)
    R[:, 2] += front * 1.2 * bell(x - 20, 12) * bell(z - 159, 8)
    R[:, 2] += front * bell(x - 33, 11) * bell(z - 161, 6) * 0.79
    R[:, 2] += front * 0.72 * bell(x - 41, 9) * bell(z - 157, 6)
    R[:, 1] += front * 1.35 * bell(x - 29, 16) * bell(z - 149, 8)
    R[:, 1] -= front * 1.45 * bell(x - 8, 20) * bell(z - 169, 10)
    R[:, 1] += front * 1.5 * bell(x - 10, 15) * bell(z - 138, 10)
    R[:, 1] += front * 1.15 * bell(x - 12, 9) * bell(z - 95, 4)
    R[:, 2] -= front * 0.6 * bell(x - 23, 9) * bell(z - 89, 6)
    R[:, 1] += front * skin * 1.0 * bell(x - 27, 9) * bell(z - 89, 7)
    R[:, 1] += tooth * 0.6 * bell(z - 88, 4)
    R[:, 1] += front * 1.6 * bell(x - 26, 15) * bell(z - 64, 11)
    # Relax the old split at the temple without changing the UV seam
    for ids in (
        (22428, 22429, 22430, 22432),
        (22403, 22404, 22405),
        (22433, 22434, 22435),
        (9646, 9647, 9648),
        (9639, 9640),
        (9484, 9485),
        (9489, 9490),
    ):
        i = list(ids)
        R[i] = R[i].mean(0) + (X[i] - X[i].mean(0)) * 0.16
    return R


def guard(Y):
    R = Y.copy()

    def tri_norm(r):
        return np.cross(r[:, 1] - r[:, 0], r[:, 2] - r[:, 0])

    def length(a):
        return np.linalg.norm(a, axis=1)

    n = tri_norm(X[T])
    parent = length(n)
    normals = n / np.maximum(parent[:, None], 1e-10)
    a, b = E.T
    orig = length(X[a] - X[b])
    for j in range(12):
        # restrict tiny edges from opening up in the relaxation
        d = R[a] - R[b]
        norm = length(d)
        bad = (norm > orig * 1.95) & (G[a] == 0)
        q = d[bad] * (0.47 * (1 - orig[bad] * 1.92 / norm[bad]))[:, None]
        np.add.at(R, a[bad], -q)
        np.add.at(R, b[bad], q)
        # minimal correction towards positive projected area
        proj = np.sum(tri_norm(R[T]) * normals, axis=1)
        ids = np.where((proj < 0.038 * parent) & (parent > 1.0e-7))[0]
        if not len(ids) and not len(q):
            break
        for i in ids:
            r = R[T[i]]
            grad = np.cross(r[[1, 2, 0]] - r[[2, 0, 1]], normals[i])
            gap = parent[i] * 0.048 - np.dot(np.cross(r[1] - r[0], r[2] - r[0]), normals[i])
            if gap > 0:
                R[T[i]] += grad * gap / np.sum(grad**2)
    return R

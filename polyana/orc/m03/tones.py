"""Vertex fields on Smart 1, defined entirely by object coordinates and connected components."""

import numpy as np
from geom import G, P, T, X, smoothstep
from sculpt import bell

S = smoothstep


def masks(Y):
    u, v, h = X.T
    x, d, z = Y.T
    u = abs(u)
    x = abs(x)
    front = S((d - 25) / 25)
    skin = G == 0
    eye = (G == 4) | (G == 6)
    tooth = (G == 1) | (G == 5)
    lips = (G == 0) * front * S((d - 64) / 12) * S((25 - x) / 6)
    a = 9.4 * bell(x, 24) + 1.9 * bell(x - 6, 5)
    b = 12.55 * bell(x, 21)
    lipline = 89.2 + 1.05 * bell(x - 9, 6)
    lips *= S((lipline + a - z + 1) / 2.8) * S((z - lipline + b + 1) / 3.0)
    # Soft tissue pigmentation, no projection from illustrations
    c = np.tile([0.199, 0.193, 0.083], (len(X), 1))

    def tint(color, strength):
        nonlocal c
        c += strength[:, None] * (np.array(color) - c)

    tint([0.126, 0.142, 0.065], 0.54 * bell(z - 55, 52))
    tint(
        [0.31, 0.162, 0.085],
        0.35 * bell(x - 42, 18) * bell(z - 129, 12) * front
        + 0.66 * bell(x, 16) * bell(z - 122, 13) * front,
    )
    tint([0.31, 0.16, 0.075], 0.6 * S((x - 69) / 13))
    orbit = front * bell(x - 32, 21) * bell(z - 156, 13)
    tint([0.053, 0.028, 0.017], 0.82 * orbit)
    tint([0.1, 0.068, 0.025], 0.42 * bell(z - 171, 6) * bell(x - 31, 21) * front)
    tint([0.232, 0.104, 0.082], lips * (1 - 0.12 * S((z - 88) / 4)))
    tint([0.159, 0.060, 0.038], 0.5 * lips * bell(z - 92, 5))
    tint([0.023, 0.008, 0.004], S((70 - d) / 8) * S((d - 8) / 15) * bell(z - 86, 18) * bell(x, 21))
    # Eyelid and brow fields in target coordinates
    line = S((v - 65) / 6) * S((u - 20) / 9) * S((63 - u) / 8) * skin
    line *= bell(h - (204.1 - 0.017 * (u - 41) ** 2 + 0.075 * (u - 41)), 1.6) + 0.22 * bell(
        h - (196 + 0.016 * (u - 41) ** 2), 1.2
    )
    tint([0.02, 0.012, 0.008], np.clip(line * 1.25, 0, 1))
    height = 174.9 - 0.013 * (x - 39) ** 2 + 1.1 * bell(x - 16, 9)
    brow = (z - height) / (4.25 - 0.051 * (x - 18))
    brow = np.clip(brow, -5, 5)
    tip = S((h - 110) / 30)
    tint([0.448, 0.345, 0.190], tooth * 1.0)
    tint([0.665, 0.553, 0.356], tooth * tip)
    tint([0.025, 0.008, 0.005], ((G == 2) | (G == 3)) * 1.0)
    # Local coordinates over each existing eye shell, plus independent brow height
    coords = np.stack([x - 31.55, z - 156.65, np.clip(brow, -5, 5)], 1)
    # Estimate a smooth corneal highlight on the two original eye components.
    # A local material-space normal avoids the broken facets of the source shells.
    face = Y[T]
    raw = -np.cross(face[:, 1] - face[:, 0], face[:, 2] - face[:, 0])
    normals = np.zeros_like(Y)
    for idx in T.T:
        np.add.at(normals, idx, raw)

    def unit(n):
        return n / np.maximum(np.linalg.norm(n, axis=1)[:, None], 1e-10)

    normals = unit(normals)
    for _ in range(10):
        normals = unit(P @ normals * 0.62 + normals * 0.38)
    globe = np.stack([(x - 31.55) * np.sign(Y[:, 0]), np.full_like(x, 12.0), z - 156.65], 1)
    normals[eye] = unit(globe[eye])
    normals[:, 1] *= -1
    balance = (
        np.maximum.reduce(
            [
                0.79 * bell(x - 34, 18) * bell(z - 139, 10),
                0.61 * bell(x - 30, 14) * bell(z - 106, 16),
                0.75 * bell(x - 49, 19) * bell(z - 184, 18),
                0.64 * bell(x - 14, 13) * bell(z - 128, 9),
            ]
        )
        * skin
        * front
    )
    balance += eye * 1.0
    np.savez(
        "tones.npz",
        normals=normals,
        balance=balance,
        tone=c,
        uv3=coords,
        part=np.stack([skin, eye, tooth], 1),
        browmask=front
        * skin
        * S((x - 11) / 8)
        * S((56 - x) / 14)
        * S((z - 156) / 10)
        * S((188 - z) / 6),
    )


if __name__ == "__main__":
    masks(np.load("target.npy"))

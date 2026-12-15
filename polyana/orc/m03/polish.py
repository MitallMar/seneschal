"""Smoothed signed distance projection with soft masks. No vertex replacement."""

import numpy as np
from geom import G, X, smoothstep
from scipy.ndimage import gaussian_filter, map_coordinates
from sculpt import bell

S = smoothstep


def project(Y):
    R = Y.copy()
    x, d, z = Y.T
    x = abs(x)
    for name in ["brow", "chin"]:
        a = np.load("grid_" + name + ".npz")
        if name == "brow":
            mask = S((z - 162) / 10) * S((210 - z) / 15) * S((62 - x) / 12) * S((d - 48) / 15)
            sigma = 4.8
        else:
            mask = S((z - 38) / 10) * S((77 - z) / 10) * S((39 - x) / 14) * S((d - 57) / 18)
            sigma = 5.1
        mask *= G == 0
        sel = mask > 0
        field = gaussian_filter(a["field"].astype(float), sigma, mode="nearest")
        grad = np.gradient(field)
        q = Y[sel] - a["origin"]

        def at(f):
            return map_coordinates(f, q.T, order=1, mode="nearest")

        normal = np.stack([at(g) for g in grad], 1)
        n = np.linalg.norm(normal, axis=1)
        delta = np.clip((0.26 - at(field)) / np.maximum(n, 0.45), -2.8, 2.8) * S((n - 0.33) / 0.44)
        R[sel] += (mask[sel] * delta)[:, None] * normal / np.maximum(n[:, None], 0.1)
        print(name, sel.sum(), np.percentile(np.linalg.norm((R - Y)[sel], axis=1), [50, 95, 100]))
    return R


def correct(Y):
    R = Y.copy()
    signed, d, z = Y.T
    x = abs(signed)
    s = np.sign(signed)
    u = abs(X[:, 0])
    v = X[:, 1]
    h = X[:, 2]
    near = S((d - 24) / 31)
    # almond shape with subtle outward tilt and more lid cover
    R[:, 2] += (
        near * bell(z - 156, 10) * bell(x - 32, 26) * (-0.233 * (z - 156) + 0.06 * (x - 32) - 0.85)
    )
    R[:, 1] += near * (
        2.4 * bell(x - 21, 11) * bell(z - 147, 14) + 2.4 * bell(x - 37, 13) * bell(z - 145, 8)
    )
    R[:, 1] += near * 2.7 * bell(x - 41, 15) * bell(z - 180, 13)
    R[:, 1] -= near * 2.1 * bell(x - 9, 11) * bell(z - 165, 8)
    # round the planes of the nose
    R[:, 0] += s * near * 1.6 * bell(x - 7, 5) * bell(z - 122, 8)
    R[:, 1] += near * (
        3.25 * bell(x - 13, 6) * bell(z - 126, 7) - 1.0 * bell(x, 9) * bell(z - 119, 7)
    )
    R[:, 1] += near * 1.1 * bell(x - 9, 8) * bell(z - 135, 11)
    R[:, 2] -= near * 1.5 * bell(x - 13, 8) * bell(z - 127, 6)
    R[:, 2] += near * 1.9 * bell(x, 10) * bell(z - 117, 6)
    # improve lower face silhouette and lip contact
    skin = G == 0
    R[:, 1] += (
        near
        * skin
        * (3.9 * bell(x - 26, 9) * bell(z - 86, 9) + 2.1 * bell(x - 28, 8) * bell(z - 103, 10))
    )
    R[:, 1] += near * (
        1.9 * bell(x - 50, 10) * bell(z - 102, 14) + 1.4 * bell(x - 30, 18) * bell(z - 76, 10)
    )
    R[:, 2] += near * (
        1.25 * bell(x, 5) * bell(z - 89, 6) + 2.4 * bell(x - 6, 9) * bell(z - 45, 13)
    )
    R[:, 2] += near * skin * bell(x - 24, 8) * bell(z - 85, 5) * 1.5
    R[:, 1] -= near * 2.1 * bell(x - 8, 20) * bell(z - 96, 14)
    R[:, 1] -= near * 1.1 * bell(x, 14) * bell(z - 64, 9)
    R[:, 0] += s * bell(x - 44, 10) * bell(z - 90, 25) * near * 1.65
    # Tuck tooth roots behind lips, slenderize tip
    tooth = (G == 1) | (G == 5)
    R[:, 1] -= tooth * (1.5 * S((h - 108) / 18) + 6.5 * bell(h - 111, 9))
    R[:, 0] -= tooth * (x - 24.8) * 0.16 * S((h - 110) / 15) * s
    R[:, 0] += tooth * s * 0.8 * S((h - 129) / 14)
    from protect import form, guard

    R = form(R)
    # Keep the tiny returning nasal fold affine, shared by all interpolated frames.
    for side in (-1, 1):
        a = np.array([19.75 * side, 91.5, 181])
        dist = np.linalg.norm(X - a, axis=1)
        nn = dist < 6
        w = S((13.0 - dist) / 6.0)
        fit = np.linalg.lstsq(np.c_[X[nn] - a, np.ones(nn.sum())], R[nn], rcond=None)[0]
        goal = (X - a) @ (0.7 * fit[:3] + 0.3 * np.diag([0.65, 0.58, 0.67])) + fit[3]
        R += w[:, None] * (goal - R)
    return guard(R)


if __name__ == "__main__":
    Y = np.load("coarse.npy")
    np.save("no_sdf.npy", correct(Y))
    np.save("target.npy", correct(project(Y)))

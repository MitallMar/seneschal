"""Second pass. Continuous corrections, local graph fairing and individual tooth tips."""

import numpy as np
from geom import G, P, X, smoothstep
from scipy.spatial import cKDTree

S = smoothstep


def bell(a, w):
    return np.exp(-((a / w) ** 2))


def refine(V):
    R = V.copy()
    sx, d, z = V.T
    x = abs(sx)
    s = np.sign(sx)
    u = abs(X[:, 0])
    v = X[:, 1]
    h = X[:, 2]
    # lift pinched inner eye, relax brow, open lid
    near = S((d - 20) / 35)
    eyes = near * bell(z - 156, 12) * bell(x - 32, 21)
    R[:, 2] += (
        eyes * ((32 - x) * 0.131 + 0.045 * (z - 156))
        + near * bell(z - 162, 13) * bell(x - 14, 15) * 2.1
    )
    R[:, 1] -= (
        near
        * (6.4 * bell(x - 23, 19) * bell(z - 166, 9) + 2.4 * bell(x - 42, 14) * bell(z - 166, 9))
        * S((d - 60) / 17)
    )
    R[:, 1] += 2.9 * near * bell(z - 202, 23) * bell(x, 60)
    R[:, 1] += 2.2 * eyes
    R[:, 0] += s * 1.35 * bell(x - 44, 10) * near * bell(z - 156, 13)
    # relaxed nose and transition to the cheek
    R[:, 0] -= s * near * 2.9 * bell(x - 20, 11) * bell(z - 121, 12)
    R[:, 1] += near * (
        1.9 * bell(x - 11, 6) * bell(z - 122, 6) - 1.8 * bell(x - 19, 9) * bell(z - 122, 6)
    )
    R[:, 2] -= near * 2.3 * bell(x - 15, 8) * bell(z - 123, 8)
    R[:, 2] += near * 1.25 * bell(x, 9) * bell(z - 122, 9)
    # soften side of mouth, chin dimple, chin width. Gradual taper at neck.
    a = bell(z - 62, 32)
    R[:, 0] -= s * (
        4.4 * bell(x - 37, 20) * a * S((d + 15) / 54)
        + 3.6 * bell(x - 54, 12) * bell(z - 82, 29) * S((d + 26) / 42)
    )
    R[:, 0] -= s * 4.8 * bell(z - 36, 53) * S((x - 20) / 29) * (1 - S((d - 5) / 40))
    R[:, 2] += S((x - 3) / 26) * near * 6 * bell(z - 45, 17)
    R[:, 2] += S((x - 20) / 32) * near * 3.1 * bell(z - 62, 20)
    R[:, 1] -= near * (
        4.9 * bell(x - 23, 13) * bell(z - 59, 17)
        + 3.9 * bell(x - 33, 6) * bell(z - 98, 13)
        + 1.4 * bell(x - 33, 6) * bell(z - 109, 15)
    )
    R[:, 1] += near * (
        2.5 * bell(x, 11) * bell(z - 63, 12) + 2.4 * bell(x - 40, 12) * bell(z - 114, 20)
    )
    R[:, 1] -= near * 2.1 * bell(x, 12) * bell(z - 73, 5)
    R[:, 1] -= near * 2 * bell(x, 33) * bell(z - 85, 7)
    # place commissures higher, bring top lip forward and into clearer view
    R[:, 2] += near * (
        3.25 * bell(x - 30, 10) * bell(z - 87, 11)
        - 2.8 * bell(x - 10, 7) * bell(z - 92, 9)
        - 1.35 * bell(x, 8) * bell(z - 91, 6)
    )
    R[:, 1] += near * (
        2.6 * bell(x - 13, 8) * bell(z - 97, 4) - 2.4 * bell(x - 9, 11) * bell(z - 105, 5)
    )
    R[:, 0] -= s * 1.8 * near * bell(x - 33, 8) * bell(z - 87, 11)
    # near tips, move both canines back towards the center of the face
    teeth = (G == 1) | (G == 5)
    root = teeth * S((h - 101) / 18)
    tusk = np.column_stack(
        (
            (25.8 + 0.51 * (u - 50)) * s,
            87.6 + 0.53 * (v - 101) + 0.015 * (h - 122),
            87.2 + 0.445 * (h - 115),
        )
    )
    R += root[:, None] * (tusk - R)
    # Additional surface diffusion with a wide falloff around salient detail
    active = (G == 0) * S((z - 34) / 12)
    intensity = np.maximum.reduce(
        [
            S((x - 25) / 12) * bell(z - 89, 26) * S((d - 36) / 34),
            bell(z - 182, 15) * near,
            bell(z - 55, 13) * near,
            bell(z - 133, 10) * bell(x - 43, 16) * near,
            bell(z - 167, 5) * near,
            S((z - 191) / 35) * 0.6,
            bell(z - 70, 25) * S((x - 36) / 12) * S((d + 25) / 25),
        ]
    )
    w = (active * intensity)[:, None] * [0.26, 0.39, 0.27]
    for j in range(23):
        R += w * (P @ R - R)
    # Final adjustments to profile, chin arc and outer corner
    R[:, 1] -= near * (3.25 * bell(x, 15) * bell(z - 60, 10) + 1.4 * bell(x, 9) * bell(z - 126, 12))
    R[:, 1] += near * (
        2.1 * bell(x - 12, 7) * bell(z - 86, 5) + 1.5 * bell(x - 13, 7) * bell(z - 97, 5)
    )
    R[:, 0] -= (
        near
        * s
        * (1.65 * bell(x - 24, 10) * bell(z - 57, 16) + 1.2 * bell(x - 18, 8) * bell(z - 123, 9))
    )
    R[:, 2] += near * (
        1.4 * bell(x - 9, 6) * bell(z - 91, 7) - 1.9 * bell(x, 15) * bell(z - 46, 11)
    )
    R[:, 2] += 2.8 * S((x - 30) / 22) * bell(z - 71, 15) * near
    R[:, 0] -= s * 2.7 * bell(x - 51, 13) * bell(z - 43, 33)
    R[:, 0] += s * 1.7 * bell(x - 53, 13) * bell(z - 124, 15) * near
    # Close near-coincident seam edges locally without welding
    pairs = cKDTree(X).query_pairs(0.32, output_type="ndarray")
    pairs = pairs[(G[pairs] == 0).all(1) & (X[pairs[:, 0], 2] > 207)]
    for i, j in pairs:
        R[[i, j]] = (R[i] + R[j]) * 0.5 + 0.15 * (X[[i, j]] - X[[j, i]])
    return R

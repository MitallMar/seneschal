"""Anatomical registration from S. Paired controls measured on F6 and adjusted for B."""

import numpy as np
from scipy.interpolate import RBFInterpolator
from scipy.spatial import cKDTree
from geom import X, G, P, smoothstep as step
from fit import landmarks, relax
from protect import guard
from sculpt import bell

M = np.load("donor.npz")
V = np.load("S.npy")
# Reuse Smart 1 source controls. Preserve the orc ear design, neck and occipital
# guides of the B sketch. Replace facial goals using measured F6 axes and B.
# Source -> approx front/profile landmark in donor mm -> artistic offset in study mm.
measured = [
    ((42, 73.4, 201.6), (39.5, 100, 254), (0, 0, 0)),
    ((25, 70, 197), (21, 97, 251), (0, 0, -0.8)),
    ((56, 65, 200), (55, 88, 254), (1, 0, 2)),
    ((40, 75, 204), (39, 101, 260), (0, 0, 1.3)),
    ((40, 74, 196), (39, 100, 248), (0, 0, -0.4)),
    ((0, 105, 200), (0, 110, 254), (0, 3, 0)),
    ((0, 105, 213), (0, 113, 271), (0, 4, 0)),
    ((14, 106, 212), (14, 112, 271), (-1, 4, 0)),
    ((33, 104, 216), (35, 109, 278), (0, 4, 0)),
    ((52, 95, 216), (54, 101, 279), (0, 4, 1)),
    ((0, 114.3, 153), (0, 126.3, 197), (0, 1, 1)),
    ((0, 128, 169), (0, 143, 214), (0, 1.5, 1.7)),
    ((31, 105, 169), (24, 114, 208), (1, 3, 0)),
    ((24, 106, 158), (19, 119, 201), (1, 2, 0)),
    ((0, 120, 119), (0, 124.5, 176), (0, 4, -3.6)),
    ((0, 125, 130), (0, 130.7, 185), (0, 3, -4.5)),
    ((0, 129, 110), (0, 127.6, 170), (0, 4, -4.4)),
    ((59, 95, 113), (32, 106, 174), (2, 5, -4)),
    ((0, 124, 72), (0, 122, 143), (0, 3, -4.2)),
    ((0, 101, 42), (0, 106, 125), (0, 1, -6)),
    ((68, 76, 173), (66, 86, 223), (1, 1, 3)),
    ((85, 56, 180), (80, 65, 226), (2, 2, 3)),
    ((55, 78, 174), (54, 94, 222), (1, 1, 4)),
    ((95, 14, 114), (74, 29, 170), (1, -1, 0)),
]
a = M["anna"]
goals = {
    src: np.array([x + 5, d, z]) @ a[:3, :3].T + a[:3, 3] + offset
    for src, (x, d, z), offset in measured
}
# Additional soft guides in the same frame. Keep the brow above the eyelids,
# emphasize cheek planes, full lips and the rounded transition to the chin.
guides = [
    (0, 40, 290, 0, 36, 246),
    (0, 74, 265, 0, 70, 223),
    (0, 91, 240, 0, 81, 197),
    (0, 100, 226, 0, 84, 181),
    (35, 85, 242, 30, 78, 198),
    (54, 74, 240, 46, 69, 196),
    (0, -14, 300, 0, -12, 255),
    (41, -15, 290, 34, -13, 247),
    (40, 90, 207, 32, 74, 165),
    (26, 88, 204, 19, 75, 162),
    (54, 81, 208, 45, 68, 167),
    (30, 75, 203, 21, 69, 159),
    (32, 76, 194, 23, 70, 149),
    (48, 73, 203.5, 39.5, 67, 162),
    (55, 73, 206, 45, 64, 164),
    (62, 62, 200, 51, 56, 157),
    (16, 87, 198, 12, 72, 153),
    (40, 77, 184, 32, 69, 141),
    (53, 74, 185, 43, 65, 141),
    (63, 70, 187, 51, 60, 144),
    (0, 114, 192, 0, 86, 148),
    (0, 124, 180, 0, 96, 135),
    (0, 122, 157, 0, 99, 115),
    (15, 112, 185, 9, 86, 141),
    (14, 103, 193, 9, 81, 147),
    (13, 123, 170, 9, 100, 124),
    (26, 113, 171, 17, 93, 121),
    (12, 113, 163, 8, 94, 117),
    (21, 101, 165, 14, 86, 117),
    (9, 115, 151, 6, 91, 110),
    (25, 99, 181, 20, 76, 136),
    (34, 95, 172, 26, 76, 128),
    (44, 81, 173, 36, 70, 133),
    (80, 68, 175, 63, 53, 134),
    (84, 50, 146, 61, 44, 111),
    (70, 68, 145, 51, 56, 108),
    (60, 85, 145, 42, 66, 108),
    (51, 102, 145, 34, 72, 106),
    (42, 104, 145, 28, 77, 106),
    (35, 110, 145, 23, 80, 106),
    (0, 116, 145, 0, 91, 105),
    (12, 126, 133, 7, 97, 99),
    (20, 119, 119, 11, 92, 90),
    (22, 128, 113, 12.5, 94, 84),
    (29, 115, 137, 16, 90, 101),
    (35, 116, 124, 19.5, 89, 92),
    (37, 122, 111, 20.7, 89, 84),
    (40, 106, 133, 22.4, 84, 96),
    (50, 101, 145, 27, 82, 102),
    (47, 109, 120, 25.3, 85, 89),
    (52, 113, 110, 28, 85, 84),
    (62, 93, 119, 32, 78, 92),
    (63, 94, 105, 33, 78, 83),
    (0, 124, 104, 0, 91, 78),
    (0, 122, 95, 0, 86, 73),
    (51, 109, 128, 28, 82, 98),
    (60, 84, 135, 38, 70, 101),
    (70, 80, 120, 43, 65, 91),
    (87, 58, 120, 55, 47, 94),
    (93, 21, 98, 59, 15, 81),
    (84, 58, 93, 52, 47, 78),
    (70, 88, 95, 42, 64, 76),
    (53, 107, 94, 31, 76, 73),
    (36, 117, 95, 21, 81, 72),
    (20, 124, 94, 11, 85, 72),
    (91, 37, 85, 54, 27, 74),
    (81, 56, 75, 49, 44, 69),
    (68, 85, 71, 38, 64, 65),
    (55, 97, 60, 31, 69, 59),
    (38, 115, 51, 20, 78, 53),
    (20, 125, 55, 11, 86, 53),
    (0, 122, 55, 0, 88, 53),
    (14, 129, 70, 8, 90, 62),
    (28, 127, 73, 17, 86, 62),
    (40, 119, 73, 24, 80, 62),
    (50, 107, 75, 30, 74, 63),
    (23, 106, 42, 13, 76, 48),
    (50, 76, 56, 26, 54, 53),
]
goals.update({tuple(row[:3]): row[3:] for row in guides})
assert goals.keys() <= {tuple(row[:3]) for row in landmarks}
pairs = []
for row in landmarks:
    p = np.array(row[:3])
    q = np.array(goals.get(tuple(p), row[3:]))
    for side in [1, -1] if p[0] else [1]:
        pairs.append((p * [side, 1, 1], q * [side, 1, 1]))
start, goal = np.array(pairs).transpose(1, 0, 2)
start = start @ M["smart"][:3, :3].T + M["smart"][:3, 3]
Y = V.copy()
for t in np.arange(8) / 8:
    f = RBFInterpolator(
        start + t * (goal - start), goal - start, kernel="thin_plate_spline", smoothing=13
    )
    Y += f(Y) / 8
Y = relax(Y)
x, d, z = Y.T.copy()
s = np.sign(x)
x = abs(x)
front = step((d - 22) / 32)
skin = G == 0
h = X[:, 2]
# Round the brow ridge and soften radiating furrows without erasing rims.
w = skin * np.maximum.reduce(
    [
        front * bell(z - 180, 13),
        front * bell(z - 57, 16),
        front * bell(z - 132, 11) * step((x - 19) / 16),
        front * bell(z - 96, 30) * step((x - 24) / 11),
        step((z - 194) / 31) * 0.6,
        step((x - 39) / 17) * step((d + 26) / 35) * bell(z - 72, 27),
    ]
)
for _ in range(24):
    Y += w[:, None] * [0.24, 0.39, 0.27] * (P @ Y - Y)
Y[:, 0] -= s * (
    4 * bell(z - 38, 46) * step((x - 20) / 29) * (1 - step((d - 4) / 40))
    + 2 * bell(x - 34, 18) * bell(z - 64, 28) * front
)
Y[:, 2] += front * step((x - 3) / 26) * 6 * bell(z - 46, 17)
Y[:, 1] += front * (
    1.9 * bell(x - 34, 16) * bell(z - 139, 9) + 2 * bell(x - 24, 12) * bell(z - 93, 9)
)
Y[:, 2] += front * (
    1.8 * bell(x - 27, 9) * bell(z - 87, 8) - 0.9 * bell(x - 10, 7) * bell(z - 91, 7)
)
# Correlate shell motion with lid guides, tusks with the lower lip.
teeth = (G == 1) | (G == 5)
tusk = np.column_stack(
    (
        (24.2 + 0.49 * (abs(X[:, 0]) - 50) + 1.55 * step((h - 128) / 16)) * s,
        87 + 0.53 * (X[:, 1] - 101) + 0.032 * (h - 122) - 5.8 * bell(h - 110, 9),
        87.5 + 0.47 * (h - 115),
    )
)
Y += (teeth * step((h - 98) / 18))[:, None] * (tusk - Y)
# Short second pass after the first neutral render: support the alae,
# relax canthal slant, fill the cheek and compress the open mouth corners.
x, d, z = Y.T.copy()
s = np.sign(x)
x = abs(x)
front = step((d - 34) / 23)
eye = front * bell(x - 32, 21) * bell(z - 156, 12)
Y[:, 2] += eye * (-0.19 * (x - 32) - 0.216 * (z - 156) - 0.45)
Y[:, 1] += front * (
    3.3 * bell(x - 44, 19) * bell(z - 134, 13)
    + 2.6 * bell(x - 29, 16) * bell(z - 143, 9)
    + 2.5 * bell(x - 29, 14) * bell(z - 110, 16)
    + 2.3 * bell(x, 10) * bell(z - 155, 10)
)
Y[:, 0] += s * front * 1.6 * bell(x - 54, 18) * bell(z - 136, 14)
Y[:, 1] += front * (
    3 * bell(x - 10, 23) * bell(z - 62, 11)
    + 2.4 * bell(x - 8, 16) * bell(z - 96, 5)
    - 1.35 * bell(x - 7, 18) * bell(z - 84, 7)
    - 1.3 * bell(x, 10) * bell(z - 105, 5)
)
Y[:, 0] += s * 1.65 * bell(x - 18, 11) * bell(z - 64, 11) * front
Y[:, 2] += front * (
    1.5 * bell(x - 7, 9) * bell(z - 50, 10) - 1.4 * bell(x - 12, 9) * bell(z - 90, 7)
)
# Nose: transfer part of the projection of the lateral bulb to the central tip.
Y[:, 2] += front * (2.1 * bell(x, 8) * bell(z - 120, 7) - 3.5 * bell(x - 16, 9) * bell(z - 126, 9))
Y[:, 0] -= (
    s
    * front
    * (1.7 * bell(x - 19, 9) * bell(z - 125, 12) + 1.4 * bell(x - 10, 6) * bell(z - 136, 12))
)
Y[:, 1] += front * (
    3.6 * bell(x - 22, 13) * bell(z - 125, 12)
    - 2.4 * bell(x - 14, 6) * bell(z - 128, 10)
    - 1.7 * bell(x - 5, 10) * bell(z - 131, 12)
)
w = (
    front
    * skin
    * np.maximum.reduce(
        [
            0.48 * bell(x - 17, 9) * bell(z - 129, 8),
            0.53 * bell(x - 31, 9) * bell(z - 105, 15),
            0.29 * bell(x - 30, 18) * bell(z - 166, 7),
            0.26 * bell(x - 45, 13) * bell(z - 142, 8),
        ]
    )
)
for _ in range(22):
    Y += w[:, None] * (P @ Y - Y)
corner = skin * front * bell(x - 26, 9) * bell(z - 88, 9)
Y[:, 2] += corner * (1.3 - 0.48 * (z - 88))
Y[:, 1] += (
    skin
    * front
    * (4.4 * bell(x - 26, 9) * bell(z - 88, 9) + 2 * bell(x - 29, 9) * bell(z - 99, 11))
)
Y[:, 1] += teeth * (1.2 * step((h - 108) / 18) - 1.2 * bell(h - 111, 9))
Y[:, 0] += teeth * s * (0.9 * bell(h - 116, 9) - 0.65 * bell(h - 139, 7))
# Local affine preservation of the returning fold and the short temple edges.
for side in (-1, 1):
    p = np.array([19.75 * side, 91.5, 181])
    r = np.linalg.norm(X - p, axis=1)
    nn = r < 6
    m = np.linalg.lstsq(np.c_[X[nn] - p, np.ones(nn.sum())], Y[nn], rcond=None)[0]
    target = (X - p) @ (0.7 * m[:3] + 0.3 * np.diag([0.65, 0.58, 0.67])) + m[3]
    Y += step((13 - r) / 6)[:, None] * (target - Y)
for i, j in cKDTree(X).query_pairs(0.32, output_type="ndarray"):
    if G[i] == G[j] == 0 and X[i, 2] > 207:
        Y[[i, j]] = Y[[i, j]].mean(0) + 0.16 * (X[[i, j]] - X[[i, j]].mean(0))
# Narrow two pre-existing open seams without welding any vertices.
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
    Y[ids] = Y[ids].mean(0) + 0.16 * (X[ids] - X[ids].mean(0))
np.save("L.npy", guard(Y))

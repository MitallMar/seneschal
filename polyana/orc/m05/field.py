"""M05. Entirely procedural, in mm: X lateral, D anterior, Z superior.
Manually read B at 1160 x 580, x0=296, profile origin=839, ~2.26 px/mm.
"""

import numpy as np
from scipy.interpolate import PchipInterpolator, RBFInterpolator
from scipy.ndimage import map_coordinates, spline_filter, gaussian_filter
from skimage.measure import marching_cubes
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
import sys, time


def step(v):
    u = np.clip(v, 0, 1)
    return u * u * (3 - 2 * u)


def bell(x, w):
    return np.exp(-np.square(x / w))


def join(a, b, k):
    return np.minimum(a, b) - 0.25 / k * np.maximum(k - abs(a - b), 0) ** 2


def both(a, b, k):
    return -join(-a, -b, k)


def ell(x, y, z, c, r, tilt=0):
    a = x - c[0]
    b = y - c[1]
    h = z - c[2]
    return (np.sqrt((a / r[0]) ** 2 + ((b + tilt * h) / r[1]) ** 2 + (h / r[2]) ** 2) - 1) * min(r)


def stations(table):
    t = np.array(table).T
    fn = PchipInterpolator(t[0], t[1:], axis=1)

    def sample(z):
        return fn(np.clip(z, t[0, 0], t[0, -1])).astype("f")

    return sample


# z, half width, depth of widest point, facial plane, occiput, exponent
skull = stations(
    [
        (44, 0.5, 77, 78, 76, 2),
        (46, 12, 74, 87, 63, 2),
        (50, 22, 65, 92.6, 42, 2.1),
        (55, 30, 54, 95, 26, 2.18),
        (62, 39, 41, 95.3, 14, 2.24),
        (72, 50, 27, 93, -1, 2.25),
        (82, 57, 20, 94, -13, 2.28),
        (94, 60, 11, 96, -23, 2.32),
        (108, 61.5, 6, 97, -35, 2.33),
        (120, 63, 2, 94, -58, 2.35),
        (135, 67, 0, 90, -75, 2.27),
        (142, 67.5, -1, 88, -80, 2.23),
        (155, 68.3, -3, 84, -89, 2.22),
        (171, 70, -5, 90, -96, 2.25),
        (185, 70.8, -6, 90, -95, 2.22),
        (199, 69, -7, 86, -91, 2.17),
        (213, 65, -8, 80, -83, 2.12),
        (225, 56, -8, 69, -72, 2.08),
        (236, 44, -7, 53, -59, 2.04),
        (245, 28, -6, 31, -40, 2),
        (249, 16, -5, 15, -26, 2),
        (251, 1, -5, -4, -6, 2),
    ]
)


def section(x, z):
    w, c, f, b, p = skull(z)
    return c + (f - c) * np.maximum(0, 1 - (np.minimum(x / w, 1)) ** p) ** (1 / p)


# Signed samples through the frontal surface. Hand-placed depths, including
# anatomical estimates where a profile does not constrain a lateral point.
levels = [
    # z  d(x=0, 9, 17, 25, 33, 41, 49, 56, 61)
    (54, 94, 92, 86),
    (63, 95, 94, 89, 80),
    (72, 92.6, 92, 87, 80, 70, 56),
    (81, 94, 93, 90, 84, 76, 64, 51),
    (89, 96, 95, 92, 87, 78, 66, 54, 38),
    (99, 97.3, 96, 93, 87, 79, 67, 54, 38),
    (109, 98.5, 96, 92, 87, 79, 68, 55, 40),
    (118, 97, 94, 89, 85, 79, 70, 57, 44),
    (127, 94, 91, 86, 83, 79, 73, 63, 51, 39),
    (136, 91, 88, 84, 81.5, 80, 76, 68, 56, 44),
    (144, 88, 84, 80, 77, 76, 73.5, 66, 54, 42),
    (150, 85, 80, 74, 71, 71, 69, 64.8, 53, 40),
    (156, 85, 79, 72, 68, 67, 65.8, 62.2, 51, 41),
    (162, 87, 82, 75, 72, 71, 69, 64.7, 54, 42),
    (168, 90, 88, 84, 81, 78, 74, 68, 58, 47),
    (174, 91, 90, 88, 86, 83, 78, 70, 60, 49),
    (181, 91, 90, 88, 86, 84, 79, 71, 61, 51),
    (192, 88, 87, 86, 83, 79, 73, 65, 56, 46),
    (208, 83, 82, 80, 76, 71, 64, 55, 44, 33),
    (219, 75, 74, 71, 66, 60, 51, 40),
]


def controls():
    pts = []
    for z, *depths in levels:
        for x, d in zip([0, 9, 17, 25, 33, 41, 49, 56, 61], depths):
            for side in [1, -1] if x else [1]:
                for offset in [-3, 0, 3]:
                    pts.append([side * x, d + offset, z, offset])
    return np.array(pts, float)


def fit():
    p = controls()
    q = p[:, :3].copy()
    # Interpolate a residual. D - front + residual = prescribed signed value.
    target = p[:, 3] - q[:, 1] + section(abs(q[:, 0]), q[:, 2])
    r = RBFInterpolator(q, target, kernel="thin_plate_spline", smoothing=1.6)
    grid = np.mgrid[0:76:3, 0:121:3, 36:235:3]
    table = r(grid.reshape(3, -1).T).reshape(grid.shape[1:]).astype("f")
    filt = spline_filter(table)

    def residual(x, d, z):
        return map_coordinates(
            filt,
            np.broadcast_arrays(x / 3, d / 3, (z - 36) / 3),
            order=3,
            prefilter=False,
            mode="nearest",
            output=np.float32,
        )

    error = residual(abs(q[:, 0]), q[:, 1], q[:, 2]) - target
    inside = p[:, 3] != 0
    print(
        "control signs",
        sum(np.sign(p[inside, 3] + error[inside]) == np.sign(p[inside, 3])),
        sum(inside),
        "RMS at zero",
        np.mean(error[~inside] ** 2) ** 0.5,
        flush=True,
    )
    return residual


def mouth(x):
    return 89.7 + 00.52 * bell(x - 7, 5.4) - 0.68 * bell(x - 22, 5) + 0.78 * bell(x - 27, 3)


def slit(x):
    t = (x - 32.0) / 15
    a = np.clip(1 - t * t, 0, 1)
    line = 155.52 + 0.103 * (x - 32)
    return line, 5.24 * a**0.88, 4.02 * a**0.91


def detail(x, z):
    # Sculpt soft planes and the vermilion border on the frontal surface.
    line, upper, lower = slit(x)
    h = z - line
    q = step((21 - abs(x - 32)) / 8)
    ridge = 174 + 0.25 * (x - 30) - 0.009 * (x - 36) ** 2
    face = 1.36 * bell(z - ridge, 6.8) * bell(x - 30, 24)
    face -= 1.05 * bell(z - 164, 4.8) * bell(x - 27, 16)
    face += 1.02 * bell(z - 138 + 0.34 * (45 - x), 10) * bell(x - 48, 14)
    face -= 1.0 * bell(z - 113 - 0.27 * (x - 46), 14) * bell(x - 46, 13)
    face += 0.7 * bell(z - 60, 8) * bell(x - 8, 9) - 0.65 * bell(z - 59, 7) * bell(x, 2.1)
    # Curved eyelids wrap an ellipsoidal eyeball.
    globe = np.sqrt(np.maximum(0.235, 1 - ((x - 32.3) / 17.9) ** 2 - ((z - 156) / 14.6) ** 2))
    orbit = 57.8 + 15.2 * globe
    eye = orbit + 2.08 + 1.1 * bell(h - upper - 1.6, 1.8) + 0.18 * bell(h + lower + 1.9, 2.65)
    w = (
        step((19.5 - abs(x - 32)) / 7)
        * step((12 - abs(h)) / 6)
        * step((1.37 - ((x - 32.3) / 17.9) ** 2 - ((z - 156) / 14.6) ** 2) / 0.71)
    )
    face += w * (eye - section(x, z))
    face -= q * (1.1 * bell(h - upper - 4.05, 1.3) + 0.18 * bell(h + lower + 4.2, 1.9))
    face -= 1.05 * bell(x - 49, 6) * bell(h + 0.16 * (x - 47), 1.55)
    # Upper and lower lip volumes, philtrum, chin and nasolabial plane.
    h = z - mouth(x)
    a = step((26 - x) / 13) ** 0.68
    peak = 7.7 + 1.94 * bell(x - 6.4, 4.8) - 0.016 * np.maximum(x - 7, 0) ** 2
    face += a * (
        5.88 * bell(h - 3.8, 6.05) * step((peak + 2 - h) / 4.3)
        + 6.85 * bell(h + 5.25, 6.4) * step((h + 14 - 0.016 * x * x) / 5.6)
        - 5.1 * bell(h, 0.66)
    )
    face -= 1.8 * bell(x - 25.3, 3.55) * bell(h, 2.2)
    face += bell(z - 104, 5.7) * (0.86 * bell(x - 4.1, 2.35) - 0.76 * bell(x, 2.3))
    face -= 1.14 * bell(z - 75.5, 3.9) * bell(x, 13)
    face -= 0.85 * bell(x - (19 + 0.4 * (113 - z)), 2.8) * bell(z - 108, 9)
    return face, w


def cranium(x, d, z, res):
    w, c, f, b, p = skull(z)
    # Signed cross-section proxy with stable gradient near the side silhouette.
    dx = np.minimum(x / w, 2)
    radius = np.where(d >= c, f - c, c - b)
    radial = ((dx**p + (abs(d - c) / radius) ** p) ** (1 / p) - 1) * np.minimum(w, radius)
    side = step((0.98 - dx) / 0.22) * step((d - c) / 23) * step((z - 48) / 9) * step((230 - z) / 16)
    base = section(x, z)
    bump, ew = detail(x, z)
    surface = d - base - bump
    if res is not None:
        i = np.where((d.ravel() > 8) & (d.ravel() < 118))[0]
        if len(i) and x.min() < 73:
            crop = np.s_[:, i[0] : i[-1] + 1, :]
            surface[crop] += res(x, d[crop], z) * (1 - ew)
    value = radial + (surface - radial) * side
    return np.maximum(value, np.maximum(44 - z, z - 251))


def features(v, x, d, z):
    # Rounded bridge, cartilage, tip, alae and columella.
    nose = ell(x, d, z, (0, 89.1, 139), (9.6, 8.1, 25), 0.59)
    nose = join(nose, ell(x, d, z, (0, 98, 126), (10.7, 8.25, 14.4), 0.36), 5.6)
    nose = join(nose, ell(x, d, z, (0, 101.92, 121.68), (11.8, 9.5, 10.2), 0.019), 4.6)
    nose = join(nose, ell(x, d, z, (0, 101.2, 115.05), (5.35, 5.7, 6)), 3.6)
    nose = join(nose, ell(x, d, z, (12.85, 96.8, 118.85), (7.15, 9.6, 7.6), 0.09), 3.7)
    v = join(v, nose, 4.4 + 5.1 * step((z - 122) / 13))
    # Slanted nostril tunnels open down and forward.
    h = z - 114.24 - 0.01 * (x - 11)
    cavity = (
        np.sqrt(
            ((x - 11.35) / 4.55) ** 2
            + ((d - 100.8 + 0.87 * h) / 5.55) ** 2
            + ((h - 0.7) / 3.45) ** 2
        )
        - 1
    ) * 3.6
    v = both(v, -cavity, 1.35)
    line, up, lo = slit(x)
    ap = np.maximum.reduce(
        np.broadcast_arrays(z - line - up, line - z - lo, (abs(x - 32) - 15) * 0.64)
    )
    v = join(v, ell(x, d, z, (32.3, 57.8, 156), (18.9, 16.2, 15.2)), 3.45)
    opening = np.maximum(ap, 55 - d)
    v = both(v, -opening, 1.32)
    return v


def neck(x, d, z):
    k = step((54 - z) / 58)
    w = 51 + 7 * k + 3 * step((z - 68) / 55)
    cy = -16 - 0.13 * (65 - z)
    # Paired sternocleidomastoid ridges.
    cord = 2.7 * bell(x - (24 + 0.31 * z), 7) * step((d + 12) / 35)
    v = (np.sqrt((x / w) ** 2 + ((d - cy) / (48 + 6 * k + cord)) ** 2) - 1) * 49
    return both(both(v, z - 138, 9), -z, 3.4)


ear = stations(
    [  # z, center, half width, thickness along normal
        (104, 1, 1, 1),
        (107, 2, 8, 6),
        (112, 3, 13, 8),
        (120, 5, 16, 8.5),
        (131, 8, 20, 8.3),
        (142, 12, 24, 8),
        (152, 17, 24, 7.6),
        (159, 23, 21, 6.4),
        (166, 38, 12, 4.9),
        (172, 50, 4, 3.7),
        (174, 52, 1, 1),
    ]
)


def pinna(x, d, z):
    u = 0.56 * (x - 68) - 0.8285 * (d + 8)
    n = 0.8285 * (x - 68) + 0.56 * (d + 8)
    a, r, t = ear(z)
    n = n - 1.6 * bell(z - 126, 13) + 0.07 * (u - 6)
    q = (u - a) / r
    v = ((abs(q) ** 2.4 + abs(n / t) ** 2.4) ** (1 / 2.4) - 1) * np.minimum(r, t)
    v = np.maximum(v, np.maximum(z - 174, 104 - z))
    # Helix, concha and antihelix follow local axes on the tilted blade.
    m = step((z - 111) / 12) * step((172 - z) / 15)
    lip = np.minimum((a + r - u) * 0.87, (u - a + r) * 0.74)
    v += step((n + 4) / 9) * m * (4.8 * step((lip - 3) / 6) - 1.4 * bell(lip - 4, 2.4))
    concha = ell(u, n, z, (4, 6, 130), (10, 9, 12.7), 0.12)
    v = both(v, -concha, 2)
    v = join(v, ell(u, n, z, (-4, 7, 128), (4.5, 4, 7.5)), 2)
    v = join(v, ell(u, n, z, (14, 2.5, 139), (7.7, 3.05, 3.6), 0.21), 2.3)
    # Curved rim and the fork in the antihelix.
    ridge = 22 + 0.24 * (z - 132) - 0.011 * (z - 137) ** 2
    v = join(v, ell(u - ridge, n, z, (0, 4.2, 138), (4.1, 4.05, 16.3), -0.04), 2.6)
    v = join(v, ell(u - 0.56 * (z - 145), n, z, (20, 2.4, 149), (3.15, 3.1, 9.3), 0.12), 2.2)
    v = join(v, ell(u, n, z, (0.15, 5.5, 115), (6.1, 4, 8.3)), 2.9)
    # Turn the helix into the root near the temple.
    root = ell(u, n, z - 0.45 * u, (5, 4.9, 151), (11.8, 4, 3.9), 0.1)
    v = join(v, root, 3.35)
    v = join(v, ell(u, n, z, (11, 4.25, 121.5), (6, 3.8, 4.3)), 2.5)
    return v


def surface(h, name):
    start = time.time()
    res = fit() if name != "plain" else None
    X = np.arange(0, 104, h, dtype="f")[:, None, None]
    D = np.arange(-110, 119, h, dtype="f")[None, :, None]
    Z = np.arange(-4, 257, h, dtype="f")[None, None, :]
    field = np.empty((X.size, D.size, Z.size), "f")
    for i in range(0, len(X), 6):
        x = X[i : i + 6]
        v = cranium(x, D, Z, res)
        v = join(v, neck(x, D, Z), 16)
        # Diffuse changes in loft curvature, retaining lips and eyelids.
        weight = 1 - step((D - 51) / 21) * step((58 - x) / 12) * step((Z - 66) / 15) * step(
            (194 - Z) / 16
        )
        smooth = gaussian_filter(v, (0, 2.4 / h, 4.65 / h))
        v += weight * (smooth - v)
        crown = ell(x, D, Z, (0, -6, 169), (72.3, 96, 82.5))
        v += step((Z - 193) / 43) * (crown - v)
        v = np.maximum(v, -Z)
        if x.max() > 45:
            j = np.s_[
                :,
                : np.searchsorted(D.ravel(), 34),
                np.searchsorted(Z.ravel(), 91) : np.searchsorted(Z.ravel(), 188),
            ]
            v[j] = join(v[j], pinna(x, D[:, j[1], :], Z[:, :, j[2]]), 6)
        if x.min() < 60:
            j = np.s_[
                :,
                np.searchsorted(D.ravel(), 35) :,
                np.searchsorted(Z.ravel(), 93) : np.searchsorted(Z.ravel(), 186),
            ]
            v[j] = features(v[j], x, D[:, j[1], :], Z[:, :, j[2]])
        field[i : i + 6] = v
    print("sample", field.shape, round(time.time() - start, 1), flush=True)
    # Low-pass only the broad cheek, neck transition and temporal planes.
    stride = max(1, int(1.7 / h))
    filt = gaussian_filter(field[::stride, ::stride, ::stride], 4.6 / (stride * h))
    for k in range(0, len(X), 7):
        x = X[k : k + 7]
        ix = np.arange(k, k + len(x))[:, None, None]
        a = step((x - 26) / 18) * step((D - 12) / 32) * step((Z - 42) / 24) * step((203 - Z) / 20)
        a *= 1 - 0.88 * bell(Z - 156, 13) * step((56 - x) / 11)
        a = np.maximum(
            a,
            0.86
            * step((x - 12) / 14)
            * bell(Z - 76, 15)
            * step((D - 24) / 19)
            * step((91 - Z) / 10),
        )
        if a.max() > 0:
            coords = np.broadcast_arrays(
                ix / stride,
                np.arange(D.size)[None, :, None] / stride,
                np.arange(Z.size)[None, None, :] / stride,
            )
            val = map_coordinates(filt, coords, order=3, prefilter=False, mode="nearest")
            field[k : k + 7] += 0.69 * a * (val - field[k : k + 7])
    field = gaussian_filter(field, 0.46 / h)
    V, F, _, _ = marching_cubes(field, 0, allow_degenerate=False, gradient_direction="ascent")
    V *= h
    V += [0, -110, -4]
    keep = V[:, 0] > 0.0001
    idx = np.arange(len(V))
    idx[keep] = np.arange(keep.sum()) + len(V)
    V = np.concatenate([V, V[keep] * [-1, 1, 1]]).astype("f")
    F = np.concatenate([F, idx[F[:, ::-1]]]).astype("i")
    A = coo_matrix(
        (np.ones(F.size, "f"), (F.ravel(), np.roll(F, 1, 1).ravel())), shape=(len(V),) * 2
    ).tocsr()
    count, g = connected_components(A, directed=False)
    print("parts", count, sorted(np.bincount(g), reverse=True)[:12])
    deg = np.maximum(A.sum(axis=1).A, 1)
    for k in [0.52, 0.5, -0.4, 0.51, -0.47]:
        V += k * ((A @ V) / deg - V)
    if count > 1:
        keep = g == np.bincount(g).argmax()
        F = (np.cumsum(keep) - 1)[F[keep[F[:, 0]]]]
        V = V[keep]
    # Convert to Blender forward -Y and verify outward winding.
    V[:, 1] *= -1

    def vol(t):
        a, b, c = V[t].transpose(1, 0, 2)
        return (a * np.cross(b - a, c - a)).sum() / 6

    if vol(F) < 0:
        F = F[:, ::-1]
    print("mesh", len(V), len(F), V.min(0), V.max(0), round(time.time() - start, 1))
    np.savez(name + ".npz", v=V, f=F.astype("i"))


if __name__ == "__main__":
    surface(float(sys.argv[1]), sys.argv[2])

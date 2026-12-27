"""Pass armour. Short articulated cuirass and open sallet."""

from math import pi

import numpy as np
from base import CFG, T, norm, ramp, side, unit
from cut import X, Y, Z, around
from tailor import arm_dims, loops, uvgrid


def breast(c, m):
    h = m.h
    r = m.bulk
    # Each course is rigid. Overlap the next plate like a shingle.
    # Split the belly along the spine pivot instead of smearing the crest across bones.
    for i, (lo, hi, width, owner) in enumerate(
        (
            (0.603, 0.649, 1.42, "Spine"),
            (0.63, 0.691, 1.46, "Spine"),
            (0.672, 0.733, 1.41, "Ribs"),
            (0.707, 0.822, 1.33, "Chest"),
        )
    ):
        c.start("E39", owner)

        def panel(u, v, depth=0):
            radial = np.abs(u)
            cut = ramp(radial, 0.72, 1.0)
            if i == 3:
                top = hi - 0.036 * (1 - ramp(radial, 0, 0.64)) - 0.057 * cut
                bottom = lo - 0.024 * (1 - radial) + 0.002 * cut
                cap = width - 0.30 * v**1.7 * radial
                ridge = 18 * r * ramp(radial, 0.4, 0)
                relief = 7 * np.sin(pi * v)
            else:
                top = hi - 0.008 * (1 - radial)
                bottom = lo - 0.009 * (1 - radial) + 0.008 * cut
                cap = width - 0.05 * v
                ridge = (7 + i * 2) * r * ramp(radial, 0.4, 0)
                relief = 0
            z = (bottom * (1 - v) + v * top) * h
            a = u * cap
            # Keep the frontal ridge straight in the chest plate's local side view.
            p = m.torso(a, z, 38 + ridge + relief + depth + (0.5 - v) * 17)
            if i == 3:
                centerY = m.front(0.742 * h) - 38 - 18 * r + (0.5 - v) * (-20)
                p[..., 1] += ramp(radial, 0.35, 0) * (centerY - depth - p[..., 1])
            return p

        u = np.linspace(-1, 1, c.n(33, 17))
        v = np.linspace(0, 1, c.n(12 if i == 3 else 5, 6 if i == 3 else 3))[:, None]
        p = panel(u, v)
        c.band(
            "Plate" + str(i),
            "Steel" if i in (0, 2, 3) else "Blue",
            p,
            CFG["steel_mm"],
            uv=uvgrid(u * 1.6, v * (hi - lo) * h / 180),
            shade=0.75 + 0.24 * ramp(v, 1, 0.48) + 0.09 * (1 - np.abs(u)),
        )
        c.tube("Rolled edge", "Bright", panel(u, 0.0, 1), 4.6)
        c.tube("Border", "Bronze", panel(u, 0.066 if i == 3 else 0.15, 2), 2.6)
        if i == 3:
            c.tube("Throat rim", "Gold", panel(u, 1, 1), 4)
            c.tube("Inlay", "Midnight", panel(u, 0.93, 2), 2.9)
            # Polished facets either side of the crest.
            for s in (-1, 1):
                t = np.linspace(0, 1, c.n(16, 7))
                c.tube("Armhole", "Bright", panel(s, t, 1), 4)
                c.tube("Sunray", "Blue", panel(s * (0.19 + 0.57 * t), 0.28 + 0.5 * t, 2), 4)
                if not c.low:
                    for offs in (0.04, 0.13):
                        c.tube(
                            "Etching",
                            "Bronze",
                            panel(s * (0.19 + 0.57 * t), 0.28 + 0.5 * t - offs, 2.4),
                            1.6,
                            6,
                        )
            # Two actual riveted feet beneath the ornament.
            seat = panel(0, 0.52, 3.8)
            c.stud("Badge seat", "Umber", seat + Y * 7, -Y, 41, 11, 16)
            c.insignia("Pass badge", T(seat - Y * 3), 1.18)
        for s in (-1, 1):
            for level in (0.22, 0.72) if not c.low else (0.3,):
                a = s * 0.86
                c.stud("Fastener", "Gold", panel(a, level, 1), around(a * width), 6)
            # Horizontal hinges and their attachment points.
            a = np.linspace(1.15, 2.44, c.n(16, 7)) * s
            z = (lo + 0.027) * h
            band = m.torso(a[None, :], z + np.array([-13, 13])[:, None], 28)
            c.band("Lacing", "Umber", band, 4, flip=s < 0)
            q = m.torso(s * 1.5, z, 34)
            c.stud("Side pin", "Bronze", q, around(s * 1.5), 6)
        a = np.linspace(2.22, 2 * pi - 2.22, c.n(24, 12))
        z = h * (lo + (hi - lo) * v)
        c.band("Backplate", "Blue", m.torso(a, z, 25 - v * 6), 4, shade=0.78 + 0.18 * (1 - v))
    c.start("E39", "Chest")
    for s in (-1, 1):
        a = np.linspace(-1, 1, c.n(32, 16))
        w = 34
        x = m.sh[0] * 0.63

        def arch(k):
            return np.stack(
                (
                    s * (x + w * k + 15 * np.cos(a * 2)),
                    35 + np.sin(a * 1.45) * (m.cut(0.765 * h)[1] + 10),
                    h * (0.75 + 0.107 * np.cos(a * 1.45)),
                ),
                axis=-1,
            )

        p = np.stack([arch(-1), arch(1)], axis=1)
        c.band("Shoulder yoke", "Umber", p, 6, flip=s < 0)
        c.tube("Yoke trim", "Bronze", arch(-0.86), 3.2)


def pauldrons(c, m):
    for s in (-1, 1):
        shoulder, e, w, x, y, z = arm_dims(m, s)
        a = m.upper
        arm = norm(shoulder - e)
        for j in range(3):
            c.start("E39" + side(s), "UpperArm" + side(s))
            # The shoulder cap overlaps the outer sleeve. Its underarm stays open.
            angle = np.linspace(-1, 1, c.n(21, 11))
            t = np.linspace(0, 1, c.n(7, 4))[:, None]

            def flap(u, v, d=0):
                u, v = np.broadcast_arrays(u, v)
                theta = u * (1.36 - 0.04 * j)
                b = 0.48 + 0.168 * j
                height = (b + v * 0.248 + 0.055 * np.abs(u)) * arm
                radius = a + 40.0 + 13 * j - 17 * v + d
                if j == 2:
                    height += (0.255 * v - 0.10 * u * u) * arm
                    radius -= ramp(v, 0.53, 1) * (a * 0.96 + 27)
                direction = x * (s * np.cos(theta))[..., None] - y * np.sin(theta)[..., None]
                return (
                    e
                    + z * height[..., None]
                    + s * x * 10
                    + radius[..., None] * direction
                    + y * (4 + 5 * j) * (-np.sin(theta))[..., None]
                )

            p = flap(angle, t)
            # Cross product of angular and axial derivatives points toward -X at u=0.
            c.band(
                "Shoulder scale" + str(j),
                "Blue" if j < 2 else "Steel",
                p,
                5,
                flip=s > 0,
                uv=uvgrid(angle, t * 0.6),
                shade=0.77 + 0.23 * ramp(t, 1, 0.45),
            )
            c.tube("Lower lip", "Bright", flap(angle, 0, 1), 4.2)
            if j == 2:
                c.tube("Boss trim", "Bronze", flap(angle, 0.14, 2), 2.4)
                c.tube("Return", "Blue", flap(angle, 1, 0), 5)
            for k in (-1, 1):
                q = np.array([k * 0.84])
                center = flap(q, 0.3, 1)[0]
                c.stud("Shoulder rivet", "Gold", center, x * s * 0.5 - y * k * 0.86, 5)
                if not c.low:
                    c.tube("Return edge", "Blue", flap(q, t[:, 0], 0), 3.8)


def helm(c, m):
    c.start("E16", "Head")
    h = m.h
    x, y, cy = m.head
    x += CFG["helmet_ease_mm"] + 6
    y += CFG["helmet_ease_mm"] + 8
    crown = h + 29
    brow = h * 0.956
    arc = m.d.get("ear_arc", 109) * pi / 180
    tip = m.d.get("ear_top", h * 0.944)
    angles = loops(c.n(64, 32))

    def base(a):
        distance = np.abs(np.abs(a) - arc)
        notch = ramp(distance, 0.73, 0.26)
        bottom = brow + 10 * np.cos(a) - 23 * ramp(np.abs(a), 2.12, 2.98)
        return bottom + np.maximum(0, tip + 10 - bottom) * notch

    def shell(a, v, d=0):
        phi = v * pi * 0.5
        width = 0.025 + 0.975 * np.cos(phi)
        z = base(a) + (crown - base(a)) * np.sin(phi)
        return np.stack(
            [np.sin(a) * (x * width + d), cy - np.cos(a) * (y * width + d) + 12 * v, z], axis=-1
        )

    v = np.linspace(0, 1, c.n(17, 10))[:, None]
    p = shell(angles, v)
    c.band("Cap", "Steel", p, 5, uv=uvgrid(angles * 0.68, v * 0.85), shade=0.78 + 0.24 * v)
    # Downturned reinforced brow, cut out separately for each pair of ears.
    a = angles
    h0 = shell(a, 0)
    br = np.stack([h0 + around(a) * w + Z * dz for w, dz in ((3, 0), (6, 3), (5, 21), (1, 25))])
    c.band("Brow", "Blue", br, 5)
    c.tube("Band rim", "Bronze", br[1], 3)
    c.tube("Band line", "Bright", br[-1], 2.1)
    c.tube("Band underside", "Umber", br[0] - Z * 3, 4)
    for a in np.linspace(-pi, pi, c.n(19, 11))[:-1]:
        c.stud("Brow rivets", "Gold", shell(a, 0, 5) + Z * 12, around(a), 3.8)
    # Curved comb bridges both poles, tapers at the nape.
    t = np.linspace(-1, 1, c.n(41, 23))
    a = np.where(t <= 0, 0.0, pi)
    pts = shell(a, 1 - abs(t))
    pts[:, 1] += np.sign(t) * 2 * np.cos(t * 1.57) ** 2
    normal = unit(np.stack([np.zeros_like(t), np.sin(t * pi * 0.5), np.cos(t * pi * 0.5)], axis=-1))
    top = pts + normal * (12 + 13 * np.exp(-(((t - 0.05) / 0.55) ** 2)))[:, None]
    w = 10 + 7 * t**2
    grid = np.stack(
        [
            pts - X * w[:, None] - normal * 2,
            pts - X * w[:, None] + normal * 6,
            top - X * 3,
            top + X * 3,
            pts + X * w[:, None] + normal * 6,
            pts + X * w[:, None] - normal * 2,
        ],
        axis=1,
    )
    c.band("Crown rib", "Blue", grid, 3)
    c.tube("Crown highlight", "Gold", top, 3.9)
    for s in (-1, 1):
        c.tube("Comb seam", "Bronze", pts + normal * 5 + X * (s * w[:, None]), 2.4)
    # Beaked visor above the eyes. No geometry below the central eye line.
    a = np.linspace(-1.16, 1.16, c.n(25, 13))
    ridge = (1 - (a / 1.16) ** 2) ** 1.5
    inner = shell(a, 0, 6) + Z * 5
    outer = inner + around(a) * (6 + 10 * ridge)[:, None] - Z * (2 + 4 * ridge[:, None])
    c.band("Peak", "Steel", np.stack([outer, inner]), 4)
    c.tube("Peak welt", "Bright", outer, 2.7)
    c.insignia("Brow mark", T(shell(0.0, 0.0, 12) + Z * 24), 0.51)
    for s in (-1, 1):
        # Split cheek leathers sit forward of the projecting ears.
        t = np.linspace(0.0, 1.0, c.n(13, 7))[:, None]
        u = np.linspace(-1, 1, c.n(9, 5))
        theta = (1.03 + 0.09 * t + 0.22 * u * (0.76 + 0.24 * t)) * s
        p = shell(theta, 0.0, 1 + 5 * (1 - t))
        p[..., 2] -= (1 - t) * (m.h * 0.056 - 16 * np.abs(u))
        p[..., 1] -= 11 * (1 - t)
        c.band("Cheek", "Umber", p, 5, flip=s < 0)
        c.tube("Cheek rim", "Bronze", np.vstack([p[::-1, 0], p[0, 1:], p[1:, -1]]), 2.8)
        for f in (2, -3):
            q = p[f, len(u) // 2]
            c.stud("Cheek pin", "Gold", q, around(s * 1.09), 5.4)
    a = np.linspace(2.38, 2 * pi - 2.38, c.n(22, 12))
    h0 = shell(a, 0)
    nape = np.stack([h0 + around(a) * u * 27 - Z * (u * 31) for u in (1, 0.81, 0.45, 0)])
    c.band("Nape", "Blue", nape, 5)
    c.tube("Nape trim", "Bronze", nape[0], 3.7)

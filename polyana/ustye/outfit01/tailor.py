"""Gambeson E37, cloth trousers EQ16 and belt EQ17. Cloth is built outside-in."""

import numpy as np
from base import CFG, T, norm, ramp, side, trunk, unit
from cut import X, Y, Z, around

PI = np.pi


def uvgrid(a, b):
    return np.stack(np.broadcast_arrays(a, b), axis=-1)


def loops(n=48):
    return np.linspace(-PI, PI, n + 1)


def trunk_weights(m):
    return lambda v: trunk(v, m.h)


def arm_dims(m, s):
    a, e, w = (p * [s, 1, 1] for p in (m.sh, m.e, m.w))
    z = unit(a - e)
    x = unit(np.cross(Y, z))
    y = np.cross(z, x)
    return a, e, w, x, y, z


def sleeve_owner(m, s):
    a, e, w, x, y, z = arm_dims(m, s)
    tag = side(s)
    arm = norm(a - e)

    def weights(v):
        t = (v - e) @ z / arm
        cap = ramp(t, 1.13, 1.40)
        lower = ramp(t, 0.27, -0.23)
        ease = 0.66 * (1 - np.abs(lower * 2 - 1))
        return {
            "Clavicle" + tag: cap,
            "UpperArm" + tag: (1 - lower) * (1 - cap) * (1 - ease),
            "Elbow" + tag: ease,
            "Forearm" + tag: lower * (1 - ease),
        }

    return weights


def jacket(c, m):
    h = m.h

    def hem_skin(v):
        w = trunk(v, h)
        fall = ramp(v[:, 2], m.waist - 25, h * 0.466) * 0.96
        l = ramp(v[:, 0], -h * 0.022, h * 0.022)
        w["Pelvis"] -= fall
        w["Thigh.L"] = l * fall
        w["Thigh.R"] = (1 - l) * fall
        return w

    c.start("E37", hem_skin)
    a = loops(c.n(72, 36))[None, :]
    u = np.linspace(0, 1, c.n(36, 20))[:, None]

    # Side vents and a dipped back. Keep the four bars of the original E37.
    def hem(a):
        return h * (0.462 + 0.029 * np.exp(-(((np.abs(a) - 1.5) / 0.27) ** 2)) + 0.016 * np.cos(a))

    z0 = hem(a)
    z = z0 + (0.847 * h - z0) * u
    d = (
        m.pad
        + 16 * ramp(u, 0.28, 0)
        + 4 * np.sin(a * 7 + u * 3) * ramp(u, 0.32, 0)
        + 3 * np.sin(u * 19 + 0.7 * np.sin(a * 5))
    )

    def skirt(a, z, d):
        p = m.torso(a, z, d)
        fl = ramp(z, 0.556 * h, 0.477 * h)
        p[..., 1] -= np.cos(a) * np.sin(2 * a) ** 2 * (h * 0.018) * fl
        return p

    p = skirt(a, z, d)
    cloth = uvgrid(a * 1.35 * m.bulk, (z - 0.46 * h) / 166)
    shade = (
        0.93 - 0.16 * np.cos(a * 11 + u * 6) ** 4 * ramp(u, 0.42, 0.02) - 0.15 * ramp(u, 0.88, 1)
    )
    c.band("Madder", "Quilt", p, c.n(5, 0), uv=cloth, shade=shade)
    shoulder_edge = p[-1].copy()
    for k, off in enumerate((0, 16)):
        fraction = off / (z[1] - z[0])
        base = np.clip(fraction.astype(int), 0, p.shape[0] - 2)
        b = np.arange(len(base))
        hemline = p[base, b] + (fraction - base)[:, None] * (p[base + 1, b] - p[base, b])
        c.tube(
            "Hem" + str(k),
            "Buff" if k else "Umber",
            hemline + around(a[0]) * 2,
            c.n(5, 4) if not k else 2.4,
        )
    if not c.low:
        for i in range(-4, 5):
            if not i:
                continue
            aa = i * 0.65
            zz = np.linspace(hem(aa), m.waist, 14)
            c.tube(
                "Pleat",
                "Cordovan",
                skirt(aa, zz, m.pad + 2 + 13 * ramp(zz / m.h, 0.575, 0.47)),
                2.3,
                6,
            )

    def seam(z, w):
        return m.torso(w / (m.wa + 12), z, m.pad + 9 + 13 * ramp(z / m.h, 0.575, 0.47))

    levels = np.linspace(hem(0), 0.818 * h, 32)
    c.grid("Placket", "Umber", np.stack([seam(levels, k) for k in (-19, 19)], axis=1))
    for k in (-1, 1):
        c.tube("Seam", "Buff", seam(levels, k * 18), 2.5)
    for i, lev in enumerate([0.512, 0.614, 0.697, 0.772]):
        pt = seam(lev * h, 0)
        c.bar("Tab", "Russet", pt - Y * 2, np.eye(3), [86, 6, 22])
        c.bar("Toggle", "Gold", pt - Y * 9, np.eye(3), [38, 10, 9])
    # Small standing collar. No raised rim across the chin.
    c.start("E37", "Chest")
    a = loops(c.n(56, 24))[None, :]
    u = np.linspace(0, 1, c.n(6, 3))[:, None]
    z = (0.815 + 0.041 * u - 0.008 * np.cos(a)) * h
    radius = m.sh[0] * 0.47 + 12 + (0.13 * m.sh[0]) * (1 - u)
    p = np.stack(
        [radius * np.sin(a), m.d["torso"][-2][-1] - (radius * 1.04) * np.cos(a), z], axis=-1
    )
    c.band("Standing collar", "Quilt", p, 6)
    c.tube("Collar top", "Buff", p[-1], 5)
    # A continuous shoulder seam closes the gap to the standing collar on the isolated coat.
    ring = np.linspace(-PI, PI, len(shoulder_edge))
    inner = np.stack([np.interp(ring, a[0], p[-2, :, k]) for k in range(3)], axis=1)
    top = (shoulder_edge + inner) * 0.5 + Z * 8
    c.band(
        "Collar facing",
        "Quilt",
        np.stack([shoulder_edge, top, inner]),
        3,
        uv=uvgrid(ring * 1.35, np.array([0, 0.24, 0.45])[:, None]),
    )
    for s in (-1, 1):
        c.start("E37" + side(s), sleeve_owner(m, s))
        a0, e, w, x, y, v = arm_dims(m, s)
        a = loops(c.n(36, 18))[None, :]
        # Elbow to shoulder. Follow the lower arm for the last section inside the bracer.
        t = np.linspace(-0.31, 1.34, c.n(28, 15))[:, None]
        length = norm(a0 - e)
        r = m.upper
        center = e + np.maximum(0, t)[..., None] * (a0 - e) + np.maximum(-t, 0)[..., None] * (w - e)
        size = np.interp(
            t,
            [-0.31, -0.23, -0.12, 0.03, 0.19, 0.52, 0.79, 1, 1.19, 1.31, 1.34],
            [
                m.arm * 0.81,
                m.arm * 0.95,
                m.arm + 6,
                m.arm + 17,
                m.arm + 23,
                r + 11,
                r + 17,
                r + 15,
                r + 5,
                r * 0.46,
                9,
            ],
        )
        size = size + (3 * np.cos(t * 38 + 3 * np.cos(a)) + 1.5 * np.sin(t * 46 + a)) * ramp(
            t, 1.16, 0.5
        )
        shoulder = 6 * m.bulk * ramp(t, 0.22, 0.85)
        p = (
            center
            + x * (size * np.sin(a) + s * shoulder)[..., None]
            - y * (size * 1.02 * np.cos(a))[..., None]
        )
        c.band(
            "Sleeve",
            "Quilt",
            p,
            c.n(4, 0),
            uv=uvgrid(a * r / 154, t * length / 154),
            shade=0.93 + 0.065 * np.sin(t * 29 + 2 * np.sin(a)),
        )
        # The bracer takes the place of the old hard seam across the elbow fold.
        for dist in [0.28, 0.315] if not c.low else [0.29]:
            ring = np.array(
                [np.interp(dist, t[:, 0], p[:, k, i]) for k in range(p.shape[1]) for i in range(3)]
            ).reshape(-1, 3)
            c.tube("Sleeve braid", "Buff" if dist == 0.315 else "Umber", ring, 3.8)


def pant_owner(m, s):
    tag = side(s)

    def weights(v):
        t = (v[:, 2] - m.knee[2]) / m.h
        knee = ramp(t, 0.045, -0.045)
        hip = ramp(v[:, 2], m.hip[2] - 0.044 * m.h, m.hip[2] + 0.025 * m.h)
        return {"Thigh" + tag: (1 - knee) * (1 - hip), "Shin" + tag: knee, "Pelvis": hip}

    return weights


def fitted_trousers(c, m, b):
    # Copy the actual surface below the knee. The boot and greave have already been cut on it.
    # Preserve the measured bend weights. At the thigh, bell the upper cloth with easing and tucks.
    j = b.g.j["meshes"][0]["primitives"][0]["attributes"]
    v = b.v
    f = b.f
    xyz = v[f].mean(1)
    owners = [
        i
        for name, i in b.g.names.items()
        if name.split(".")[0] in ("Thigh", "Shin", "Pelvis", "Spine")
    ]
    trunk = (np.isin(b.ids, owners) * b.weights).sum(1)
    mask = (xyz[:, 2] > 0.121 * m.h) & (xyz[:, 2] < 0.548 * m.h) & (trunk[f].mean(1) > 0.55)
    ids, faces = np.unique(f[mask].ravel(), return_inverse=True)
    js = b.g.arr(j["JOINTS_0"])[ids]
    p = v[ids].copy()
    from trim import trim

    p, faces, js, ws = trim(
        p, faces.reshape(-1, 3), js, b.weights[ids], Z, 0.142 * m.h, 0.529 * m.h
    )
    x, y, z = p.T / m.h
    side_sign = np.sign(x)
    radial = unit(np.column_stack([x - 0.067 * side_sign, y - 0.011, np.zeros(len(z))]))
    k = ramp(z, 0.273, 0.324) * ramp(z, 0.459, 0.386)
    folds = np.sin(210 * z + np.sin(29 * x) + y * 16) + 0.62 * np.cos(322 * z - 12 * x)
    allowance = (7 + 2.9 * folds) * k - 10 * ramp(z, 0.42, 0.49)
    p += allowance[:, None] * radial
    uv = np.column_stack([(x + y * 0.52) * 10, (z + x * 0.28) * 10])
    c.start("EQ16", (js, ws))
    c.add("Knitted breeches", "Wool", p, faces, uv, 0.9 + 0.08 * folds * k)
    # The upper facing is tucked behind the doublet and the waist strap.
    c.start("EQ16", "Pelvis")
    angles = loops(c.n(56, 24))
    lip = np.array([m.torso(angles, m.h * z, 6) for z in (0.514, 0.529, 0.535)])
    c.band("Waist facing", "Slate", lip, 3)
    c.tube("Top cord", "Umber", lip[-1], 3)
    for s in (-1, 1):
        c.start("EQ16" + side(s), pant_owner(m, s))
        # Bind cloth above the pole of the knee, clear of the upper rim.
        a = loops(c.n(44, 20))
        for z0 in (0.307, 0.326):
            from equipment.guides import section

            q = section(p[faces.reshape(-1, 3)], m.h * z0)
            q = q[q[:, 0] * s > 0]
            center = (q.max(0) + q.min(0)) / 2
            direction = np.stack([np.sin(a), -np.cos(a)], axis=-1)
            radii = ((q - center) @ direction.T).max(0)
            band = np.column_stack(
                [center + (radii[:, None] + 1) * direction, m.h * z0 + 2 * np.sin(a * 3)]
            )
            c.tube("Knee binding", "Umber", band, 4.2)
            if not c.low:
                c.tube("Binding welt", "Russet", band + Z * 3, 2.0)
            k = np.argmax(band[:, 0] * s)
            c.stud("Leg button", "Bronze", band[k], s * X, 6.0)


def trousers(c, m):
    for s in (-1, 1):
        c.start("EQ16" + side(s), pant_owner(m, s))
        a = loops(c.n(40, 20))[None, :]
        t = np.linspace(0.13, 0.552, c.n(43, 25))[:, None]
        h = m.h

        # The ankle disappears inside the test boot. Add folding room around the knee.
        def leg(t, a):
            z = t * h
            x0 = (
                np.interp(
                    z,
                    [m.ankle[2], m.knee[2], m.hip[2], 0.56 * h],
                    [m.ankle[0], m.knee[0], m.hip[0] * 0.76, m.hip[0] * 0.72],
                )
                * s
            )
            y0 = np.interp(
                z, [m.ankle[2], m.knee[2], m.hip[2]], [m.ankle[1], m.knee[1] + 13, m.hip[1]]
            )
            size = m.leg_radius(z) + 7
            size *= 0.86 + 0.14 * ramp(t, 0.16, 0.29)
            fold = (4 + 2 * np.cos(5 * a + 8 * t)) * np.sin(
                208 * t + 2 * np.cos(a) + s
            ) + 3 * np.sin(104 * t + a)
            r = size + fold * ramp(t, 0.16, 0.265) * ramp(t, 0.46, 0.31)
            return np.stack(
                [
                    x0 + r * np.sin(a),
                    y0 - (1.14 * r + 4) * np.cos(a),
                    z + 7 * np.cos(2 * a + t * 7),
                ],
                axis=-1,
            )

        p = leg(t, a)
        c.grid(
            "Leg",
            "Wool",
            p,
            uvgrid(a * 1.05, t * h / 210),
            shade=0.94 + 0.09 * np.sin(208 * t + 2 * np.cos(a) + s),
        )
        if not c.low:
            c.tube("Leg seam", "Slate", leg(t[:, 0], s * 1.77), 2.8)
        for k in (0, 1):
            t0 = 0.283 + k * 0.014 + 0.006 * np.sin(a[0] + s)
            band = leg(t0, a[0])
            c.tube("Knee binding", "Umber", band, 4.1)
    c.start("EQ16", "Pelvis")
    a = loops(c.n(48, 24))[None, :]
    u = np.linspace(0, 1, c.n(12, 6))[:, None]
    z = (0.442 + 0.11 * u + 0.025 * np.cos(a) ** 6 * (1 - u)) * m.h
    c.grid("Yoke", "Wool", m.torso(a, z, 6), uvgrid(a * 1.2, z / 200))


def belt(c, m):
    c.start("EQ17", "Pelvis")
    a = loops(c.n(80, 40))
    z = m.waist

    def surface(a, r, offset):
        rx, ry, cy = m.cut(z)
        return np.stack(
            np.broadcast_arrays(
                (rx + 28 + r) * np.sin(a),
                cy - (ry + 28 + r) * np.cos(a),
                z + offset - 12 * np.cos(a + 0.15),
            ),
            axis=-1,
        )

    width = CFG["belt_width_mm"]
    p = np.stack(
        [
            surface(a, r, h)
            for h, r in ((-width * 0.5, 0), (-width * 0.4, 3), (width * 0.4, 3), (width * 0.5, 0))
        ]
    )
    c.band("Girth", "Umber", p, 6, uv=uvgrid(a[None, :] * 1.6, np.linspace(0, 0.37, 4)[:, None]))
    for off in (-1, 1):
        c.tube("Belt welt", "Russet", surface(a, 3, off * width * 0.43), 3.7)
    at = surface(0.0, 7, 0)
    c.insignia("Buckle", T(at), 1.42, True)
    c.bar("Leather tip", "Russet", surface(-0.18, 7, 0), np.eye(3), [64, 7, 34])
    for i in range(12):
        if i == 0:
            continue
        angle = 2 * PI * i / 12
        pt = surface(angle, 6, 0)
        normal = around(angle)
        if i in (1, 3, 5, 7, 9, 11):
            frame = np.array([[np.cos(angle), np.sin(angle), 0], -normal, Z])
            c.bar("Keeper", "Russet", pt, frame, [25, 11, 78])
            pt = pt + normal * 6
        c.stud("Girth rivet", "Bronze", pt, normal, 5.5)
    return surface

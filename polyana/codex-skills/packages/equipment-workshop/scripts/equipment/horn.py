"""Paint with verified source pixels from the trophy. Fit02 uses its own chart roles."""

import numpy as np

from .texture import noise, smooth


def chart_role(tag, kind):
    tag = tag.split(".")[0]
    if tag in ("Hide_body", "Hide_body_lod"):
        return 9
    for prefix, value in [
        ("Wrap_belt", 10),
        ("Bronze_ring", 11),
        ("Wrap_facing", 12),
        ("Iron_hole", 13),
    ]:
        if tag.startswith(prefix):
            return value
    return kind


def pilot(attrs, r, low, *, horn):
    base = np.ones((2, *attrs.shape[:2], 4), np.float32)
    rm = np.ones_like(base)
    height = np.zeros(attrs.shape[:2], np.float32)
    for k in range(8):
        mask = attrs[:, :, 3] == k
        if not mask.any():
            continue
        x, y, z, _, _axis, edge, bevel, _, _ = attrs[mask].T
        a = np.degrees(np.arctan2(x, -y))
        arc = np.radians(a) * np.hypot(x, y)
        n = noise
        fleck = n(arc * 0.86, z * 0.95)
        patina = n(x * 0.047 + y * 0.023, z * 0.037) * 8 + n(arc * 0.24, z * 0.132) * 5 + fleck * 6
        if k < 3:
            guide = np.array(r["shells"]["leaf" + str(k)])
            mid, b, v = [np.interp(z, guide[:, 0], guide[:, j]) for j in (1, 2, 3)]
            u = np.interp(
                (a - mid) / b,
                [-1, -0.9, -0.3, 0.05, 0.11, 0.17, 0.26, 0.4, 0.7, 1],
                [0, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1],
            )
            pic = horn["leaf" + str(k)]
            rgb = pic[
                (v * (pic.shape[0] - 1)).astype(int), (u * (pic.shape[1] - 1)).astype(int)
            ].astype(float)
            crest = np.exp(-(((u - 0.5) / 0.089) ** 2))
            rgb = (
                rgb * np.array([1.07, 1.08, 1.1])
                + (crest * 30 + edge * 30 + patina * 0.46)[:, None]
            )
            rough = 0.45 - 0.085 * crest
            metal = 0.045
        else:
            c, rough, metal = [
                ([206, 154, 80], 0.35, 0.67),
                ([58, 54, 49], 0.42, 0.54),
                ([153, 91, 47], 0.63, 0.02),
                ([84, 43, 29], 0.58, 0.01),
                ([228, 185, 119], 0.58, 0.02),
            ][k - 3]
            rgb = np.array(c) + (patina + edge * 31 + bevel * 7)[:, None] * [1, 0.9, 0.72]
        for j in [0, 1]:
            tone = rgb if not j else rgb * ([0.79, 0.92, 1.19] if k < 3 else [0.68, 0.76, 0.82])
            base[j, mask, :3] = np.clip(tone / 255, 0.015, 0.99)
            rm[j, mask, 1] = np.clip(rough + fleck * 0.04 - edge * 0.08, 0.22, 0.82)
            rm[j, mask, 2] = metal
        height[mask] = fleck * 0.05 + patina * 0.005 + edge * 0.21
    y, x = np.gradient(height)
    normal = np.ones_like(base[0])
    v = np.stack([-x, -y, np.ones_like(x)], axis=2)
    normal[:, :, :3] = 0.5 + 0.5 * v / np.linalg.norm(v, axis=2, keepdims=True)
    return [[base[k], rm[k], normal.copy()] for k in (0, 1)]


def old_colours(attrs, r, low, horn):
    mapping = np.array([0, 1, 2, 3, 4, 5, 6, 7, 7, 5, 6, 3, 6, 4, -1])
    saved = attrs[:, :, 3].copy()
    attrs[:, :, 3] = mapping[saved.astype(int)]
    base = pilot(attrs, r, low, horn=horn)[0]
    attrs[:, :, 3] = saved
    return base


def fitted(attrs, r, low, *, horn):
    ref = old_colours(attrs, r, low, horn)
    base, rm, nor = [q.copy() for q in ref]
    ease = smooth
    relief = np.zeros(attrs.shape[:2], np.float32)
    station = r["profile"]
    for k in range(14):
        mask = attrs[:, :, 3] == k
        if not mask.any():
            continue
        pos = attrs[mask]
        x, y, z, _, _axis, edge, bev, _, _ = pos.T
        a = np.degrees(np.arctan2(x, -y))
        rad = np.hypot(x, y)
        u = np.radians(a) * rad
        v = z
        mid = noise(x * 0.068 - y * 0.038 + 0.006 * z, z * 0.058 + 0.019 * x)
        large = noise(0.024 * x - 0.029 * y, 0.018 * z + 0.012 * y)
        grain = noise(u * 0.96 + 0.14 * v, 1.3 * v)
        pits = ease(grain + 0.25 * mid, 0.89, 1.37)
        fine = noise(x * 1.72 - 0.65 * y, 0.77 * x + 1.65 * z)
        weather = noise(0.14 * u + 0.03 * v, 0.23 * v)
        hi = np.maximum(0, edge)
        dark = np.minimum(0, edge)
        shade = 8 * mid + 6 * large + 3 * weather + 4 * fine + 4 * grain + 32 * hi + 22 * dark
        R = 0.06 - 0.055 * hi + 0.03 * grain
        h = grain * 0.037 + fine * 0.019 + 0.105 * hi + 0.075 * dark
        if k < 3:
            # L09. Inherit the actual longitudinal bands, not an arbitrary tint.
            profile = np.array(r["shells"]["leaf" + str(k)])
            center, b, along = [np.interp(z, profile[:, 0], profile[:, j]) for j in (1, 2, 3)]
            distance = np.abs((a - center) / b)
            rim = ease(distance, 0.84, 1.0)
            shaft = (a - center) / b
            filament = noise(shaft * 41 + mid * 0.4, along * 8)
            ridge = np.exp(-(((shaft - 0.1) * 11) ** 2))
            cell = base[mask, :3] * 255.0
            tone = cell * (0.98 + (0.04 * mid)[:, None]) + (
                (18 * hi + 11 * ridge + 18 * rim - 11 * large + 5 * filament - 5 * pits)[:, None]
            ) * [1.0, 0.92, 0.8]
            rough = 0.42 - 0.08 * ridge + 0.06 * large + 0.033 * filament + 0.08 * rim
            metal = 0.055
            h += 0.097 * filament + 0.086 * mid + 0.06 * rim
        elif k in (3, 4, 11, 13):
            co = {3: [211, 151, 73], 11: [203, 147, 72], 4: [53, 46, 43], 13: [28, 18, 14]}[k]
            tone = np.array(co) + (shade + 34 * hi + 12 * bev - 32 * pits + 9 * large)[:, None] * [
                1.0,
                0.89,
                0.59,
            ]
            rough = 0.292 + R + 0.11 * pits
            metal = 0.71 if k in (3, 11) else 0.49
            h += -0.13 * pits
        elif k in (7, 8):
            co = [221, 182, 117] if k == 7 else [239, 213, 162]
            tone = np.array(co) + (shade + 5 * grain)[:, None] * [1.0, 0.91, 0.73]
            rough = 0.52 + R
            metal = 0.012
            h += 0.07 * grain
        else:
            c = {
                5: [126, 66, 34],
                6: [63, 30, 20],
                9: [146, 78, 39],
                10: [88, 40, 23],
                12: [67, 32, 19],
            }[k]
            # Pebbled waxed hide with burnished edges and recessed tooling.
            crease = noise(0.52 * u + mid, 0.26 * v + 0.9 * mid)
            bright = shade + 4 * crease + 6 * large - 11 * pits
            rough = 0.528 + R + 0.034 * crease - 0.026 * mid
            h += 0.092 * crease - 0.062 * pits
            if k == 9:
                # The dark seam below each plate follows the true transferred outline.
                radials = np.asarray(station["radii"])
                j = ((a % 360) * radials.shape[1] / 360).astype(int) % radials.shape[1]
                row = np.interp(z, station["stations"], np.arange(len(radials)))
                raw = radials[np.rint(row).astype(int), j]
                outside = ease(rad - raw, 1.1, 3.8)
                for guide in r["shells"].values():
                    knots = np.array(guide)
                    c0, r0 = [np.interp(z, knots[:, 0], knots[:, n]) for n in (1, 2)]
                    du = (np.abs(a - c0) - r0) * np.pi / 180 * rad
                    dz = np.maximum(knots[0, 0] - z, z - knots[-1, 0])
                    width = np.maximum(du, dz)
                    bright -= outside * (
                        42 * (1 - ease(width, -2, 4.7)) + 11 * (1 - ease(width, 1, 8.0))
                    )
                dz = np.minimum(
                    z - np.interp(a, station["angles"], station["wrist"]),
                    np.interp(
                        a,
                        station["angles"],
                        station["recess"] if r["design"]["recess"] else station["elbow"],
                    )
                    - z,
                )
                bright -= 19 * (1 - ease(dz, 6.0, 15.0))
                bright -= 9 * (1 - ease(65.0 - abs(a), 1.0, 8.0))
                bright -= 11 * (1 - outside)
                line = 1.0 - ease(abs(dz - 11.1), 0.3, 1.2)
                bright -= 22.0 * line * outside
                h -= 0.19 * line * outside
            if k in (5, 10):
                # Raised lips along the two main strap edges.
                off = 37 * r["design"]["recess"] * ease(a % 360, 201.0, 266.0)
                iz = np.minimum(np.abs(z - 73), np.abs(z - 159 + off))
                groove = 1 - ease(np.abs(iz - 6.2), 0.2, 0.95)
                bright += 17 * ease(iz, 6.6, 8.4) - 17 * groove
                h -= 0.21 * groove
            tone = np.array(c) + bright[:, None] * [1.0, 0.81, 0.56]
            metal = 0.018
        base[mask, :3] = np.clip(tone / 255.0, 0.018, 0.993)
        rm[mask, 1] = np.clip(rough, 0.21, 0.9)
        rm[mask, 2] = metal
        relief[mask] = h
    gy, gx = np.gradient(relief)
    v = np.stack([-gx, -gy, np.ones_like(gx)], axis=2)
    nor[:, :, :3] = 0.5 + 0.5 * v / np.maximum(np.linalg.norm(v, axis=2, keepdims=True), 0.001)
    return [[base, rm, nor], ref]

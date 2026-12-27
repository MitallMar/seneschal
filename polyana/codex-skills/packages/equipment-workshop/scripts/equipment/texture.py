"""Deterministic texture fields in object space."""

import numpy as np

from .patina import PALETTES, grain


def smooth(x, l, h):
    t = np.clip((x - l) / (h - l), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


LUT = np.random.default_rng(311228).uniform(-1.6, 1.6, (512, 512)).astype(np.float32)


def noise(x, y):
    i, j = np.floor(x).astype(np.int32), np.floor(y).astype(np.int32)
    u, v = x - i.astype(np.float32), y - j.astype(np.float32)
    u = u * u * (3.0 - 2.0 * u)
    v = v * v * (3.0 - 2.0 * v)
    a, b, c, d = i & 511, j & 511, (i + 1) & 511, (j + 1) & 511
    return ((1.0 - u) * LUT[b, a] + u * LUT[b, c]) * (1.0 - v) + (
        (1.0 - u) * LUT[d, a] + u * LUT[d, c]
    ) * v


# Colour in sRGB, roughness, metallic. Die faces share the bright Edge swatch.
ORDINARY = (
    (142, 147, 150, 0.375, 0.68),
    (218, 219, 211, 0.31, 0.76),
    (62, 65, 69, 0.47, 0.56),
    (191, 125, 55, 0.355, 0.73),
    (165, 94, 43, 0.62, 0.0),
    (101, 44, 31, 0.59, 0.0),
    (157, 80, 43, 0.51, 0.04),
    (32, 30, 30, 0.68, 0.22),
)
FANCY = (
    (
        (45, 60, 80, 0.366, 0.64),
        (226, 225, 209, 0.297, 0.76),
        (34, 46, 61, 0.38, 0.55),
        (220, 156, 72, 0.316, 0.72),
        (219, 176, 112, 0.54, 0.0),
        (76, 37, 29, 0.57, 0.0),
        (145, 74, 40, 0.49, 0.02),
        (19, 23, 27, 0.56, 0.14),
    ),
    (
        (75, 115, 148, 0.393, 0.59),
        (211, 227, 233, 0.30, 0.71),
        (38, 54, 76, 0.43, 0.52),
        (212, 145, 67, 0.337, 0.735),
        (140, 71, 38, 0.51, 0.0),
        (87, 42, 37, 0.58, 0.0),
        (146, 76, 51, 0.5, 0.04),
        (26, 27, 34, 0.6, 0.18),
    ),
    (
        (27, 57, 51, 0.40, 0.43),
        (212, 218, 191, 0.31, 0.68),
        (34, 51, 48, 0.475, 0.47),
        (202, 139, 70, 0.36, 0.698),
        (177, 115, 56, 0.56, 0.0),
        (66, 41, 31, 0.58, 0.0),
        (117, 79, 49, 0.55, 0.03),
        (19, 29, 25, 0.62, 0.10),
    ),
)


def metal(attrs, recipe, low):
    """Paint the two finishes in object coordinates, independent of atlas layout."""
    tier, turns = recipe["tier"], recipe.get("turns", 7)
    reach = recipe.get("reach", 410.0)
    axe = recipe["shape"] in PALETTES
    palettes = PALETTES[recipe["shape"]] if axe else (ORDINARY, FANCY[tier - 1])
    full = attrs.shape[:2]
    base = np.zeros((2, *full, 4), np.float32)
    orm = np.ones_like(base)
    relief = np.zeros((2, *full), np.float32)
    base[:, :, :, 3] = 1
    for m in range(8):
        mask = attrs[:, :, 3] == m
        if not mask.any():
            continue
        x, y, z, _, axis, edge, bevel, coverage, decal = attrs[mask].T
        u = np.where(axis == 0, y, x)
        v = np.where(axis == 2, y, z)
        rand = noise(0.91 * u + 0.185 * v, 1.25 * v + 0.03 * u)
        micro = noise(1.46 * u + 0.13 * v, 1.47 * v - 0.253 * u)
        medium = noise(0.055 * x + 0.037 * y + 0.007 * z, 0.067 * z - 0.026 * y)
        scale = noise(0.017 * x + 0.022 * y - 0.012 * z, 0.022 * z + 0.009 * x)
        matte = noise(0.325 * u + 0.069 * v, 0.212 * v + 0.086 * u)
        bright = np.maximum(edge, 0.0)
        dark = np.minimum(edge, 0.0)
        if m in (0, 1, 2, 3, 7):
            # Forge scale, brushed surfaces, chipped high edges and hairline scores.
            tool = noise(0.095 * u, 0.97 * v + 0.18 * u)
            scratch = np.maximum(
                0.0, 1.0 - np.abs(noise(0.034 * u, 1.11 * v - 0.36 * u)) / 0.112
            ) * smooth(matte, -0.7, 0.1)
            pits = smooth(-rand, 0.79, 1.43) * smooth(matte, -0.8, 1.0)
            hot = bright * (1.0 - 0.49 * smooth(medium + 0.46 * micro, -0.6, 1.1))
            forged = (
                8 * scale
                + 5 * medium
                + 4 * matte
                + 5 * tool
                + 4 * rand
                + 3 * micro
                - 32 * pits
                + 28 * scratch
            )
            tone = forged + 56 * hot + 39 * dark + 21 * bevel
            if m == 1:
                tone = forged * 0.85 + 19 * hot + 28 * dark + 9 * bevel - 11 * scratch
            elif m == 7:
                tone = tone * 0.43
            r = (
                0.026 * medium
                + 0.031 * matte
                + 0.041 * rand
                + 0.14 * pits
                - 0.115 * hot
                - 0.065 * bevel
            )
            h = (
                0.051 * matte
                + 0.034 * tool
                + 0.021 * micro
                + 0.24 * hot
                + 0.23 * dark
                - 0.31 * pits
                - 0.13 * scratch
            )
            tint = np.float32((1.0, 0.945, 0.862))
            if m == 3:
                tint = np.float32((1.0, 0.88, 0.5))
        elif m == 4:
            # Sawn ash. The bands travel up the handle; concentric growth rings
            # occur only on the end grain. Extra grime gathers beneath the cheeks.
            rr = np.hypot(x + 12.0, y - 6.0)
            curl = 0.78 * noise(0.089 * x + 0.065 * y, 0.013 * z) + 0.7 * np.sin(
                z * 0.019 + rr * 0.274
            )
            front = x + 0.295 * y + curl
            vein = np.where(axis == 2, rr, front)
            height = np.where(axis == 2, 0.15 * x, z)
            fibre = noise(1.01 * vein, 0.037 * height)
            line = np.sin(3.84 * vein + 1.6 * noise(0.175 * vein, 0.018 * height))
            pits = smooth(-fibre, 0.68, 1.32)
            shadow = 1 - smooth(z, 91, 113) + smooth(z, reach - 87, reach - 50)
            tone = (
                15 * medium
                + 14 * scale
                + 13 * fibre
                + 8 * line
                + 6 * matte
                + 5 * micro
                - 17 * pits
                - 35 * shadow
                + 24 * bright
                + 19 * dark
            )
            r = 0.055 * medium + 0.042 * matte + 0.036 * fibre - 0.044 * bright
            h = 0.19 * fibre + 0.096 * line + 0.071 * matte + 0.059 * micro - 0.18 * pits
            tint = np.float32((1.0, 0.82, 0.58))
        else:
            # Continue the seam in the low mesh's colour, height and roughness.
            seam = np.arctan2(y / 14.7, x / 18.0) / (2 * np.pi)
            spiral = (turns * (z + 63.0) / 126.0 - seam + 0.5) % 1.0 - 0.5
            width = abs(spiral)
            joint = (1.0 - smooth(width, 0.018, 0.155)) if m == 5 else 0
            lip = (1.0 - smooth(abs(spiral - 0.103), 0.006, 0.074)) if m == 5 else 0
            scar = smooth(-medium + 0.4 * micro, 0.85, 1.5)
            touched = 1.0 - smooth(abs(z), 0.0, 66.0)
            tone = (
                11 * medium
                + 9 * scale
                + 7 * matte
                + 6 * rand
                + 7 * micro
                + 13 * scar
                + 11 * touched
            )
            tone += -36 * joint + 28 * lip + 26 * bright + 12 * dark
            r = 0.052 * medium + 0.031 * micro - 0.092 * touched + 0.052 * joint
            h = 0.095 * matte + 0.061 * rand + 0.045 * micro - 0.36 * joint + 0.10 * lip
            tint = np.float32((1.0, 0.82, 0.57))
        for special, palette in enumerate(palettes):
            red, green, blue, rough, metal = palette[m]
            rgb = np.float32((red, green, blue)) + tone[:, None] * tint
            finish = r + rough
            depth = h
            if axe:
                rgb, depth, finish = grain(
                    np,
                    smooth,
                    noise,
                    recipe,
                    special,
                    m,
                    x,
                    y,
                    z,
                    scale,
                    medium,
                    matte,
                    rand,
                    rgb,
                    depth,
                    finish,
                )
            elif special and m == 0:
                # The mineral features cross the facets in 3D without changing
                # glTF vertices, painted in axes shared by high and low meshes.
                t = z - reach + 0.145 * x + 0.07 * y + 4.4 * scale + 1.85 * medium + 0.29 * matte
                if tier == 1:
                    temper = 0.5 + 0.5 * np.sin(t * 0.125 + 0.16 * scale)
                    rgb += temper[:, None] * np.float32((-5.0, 3.0, 15.0))
                elif tier == 2:
                    layer = 0.5 + 0.5 * np.sin(0.39 * t + 0.18 * medium)
                    line = 1.0 - smooth(abs(np.sin(0.208 * t + 0.15)), 0.035, 0.33)
                    thin = 1.0 - smooth(abs(np.sin(0.54 * t + 1.2)), 0.005, 0.148)
                    rgb += (layer[:, None] - 0.42) * np.float32((28.0, 39.0, 42.0))
                    rgb += line[:, None] * np.float32((41.0, 47.0, 49.0))
                    rgb += thin[:, None] * np.float32((17.0, 18.0, 22.0))
                    depth = h + 0.089 * line + 0.058 * thin
                    finish = finish - 0.051 * line + 0.035 * layer
                else:
                    mass = 0.5 + 0.5 * np.sin(0.132 * t + 0.9 * medium)
                    offset = t + 0.26 * x + 3.0 * np.sin(x / 19 + y * 0.044)
                    thick = 1.0 - smooth(abs(np.sin(0.083 * offset - 0.5)), 0.084, 0.228)
                    vein = 1.0 - smooth(
                        abs(np.sin(0.16 * offset - 0.57 + 0.18 * medium)), 0.017, 0.088
                    )
                    paste = np.clip(thick + 0.56 * vein, 0.0, 1.0)
                    rgb += mass[:, None] * np.float32((7.0, 34.0, 21.0))
                    milk = np.float32((218.0, 221.0, 188.0)) + 0.55 * tone[:, None]
                    rgb += paste[:, None] * (milk - rgb)
                    depth = h + 0.064 * paste - 0.052 * mass
                    finish = finish - 0.058 * paste
            if low and coverage.any():
                swatch = np.float32(palette)[decal.astype(int)]
                rgb += coverage[:, None] * (swatch[:, :3] - rgb)
                finish += coverage * (swatch[:, 3] - finish)
                metal += coverage * (swatch[:, 4] - metal)
                depth = depth + 0.19 * coverage
            base[special, mask, :3] = np.clip(rgb / 255.0, 0.012, 0.992)
            orm[special, mask, 1] = np.clip(finish, 0.216, 0.86)
            orm[special, mask, 2] = metal
            relief[special, mask] = depth
    normal = np.ones_like(base)
    for k in range(2):
        gy, gx = np.gradient(relief[k])
        amp = 0.62 if low else 0.89
        normal[k, :, :, :3] = np.stack((-amp * gx, -amp * gy, np.ones_like(gx)), axis=2)
        n = normal[k, :, :, :3]
        n[:] = 0.5 + 0.5 * n / np.maximum(np.linalg.norm(n, axis=2, keepdims=True), 0.0001)
    return [[base[k], orm[k], normal[k]] for k in range(2)]

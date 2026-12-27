"""E05 sRGB, roughness and metallic. Same coordinates on both meshes."""

# Socket and slabs, honed edge, oxide, fastenings, wood, hide, binding, joint.
PALETTES = {
    "river": (
        (
            (125, 130, 130, 0.45, 0.65),
            (215, 220, 218, 0.31, 0.76),
            (77, 73, 67, 0.53, 0.57),
            (161, 113, 63, 0.41, 0.62),
            (189, 139, 82, 0.61, 0),
            (107, 57, 38, 0.59, 0),
            (152, 93, 51, 0.55, 0),
            (42, 39, 35, 0.64, 0.26),
        ),
        (
            (73, 88, 102, 0.4, 0.65),
            (206, 215, 221, 0.31, 0.72),
            (45, 50, 59, 0.49, 0.5),
            (162, 114, 64, 0.41, 0.6),
            (148, 86, 48, 0.61, 0),
            (61, 48, 41, 0.59, 0),
            (105, 77, 51, 0.53, 0),
            (42, 39, 35, 0.64, 0.26),
        ),
    ),
    "grove": (
        (
            (51, 91, 67, 0.46, 0.38),
            (218, 220, 182, 0.34, 0.68),
            (48, 57, 44, 0.51, 0.49),
            (186, 137, 64, 0.39, 0.61),
            (181, 138, 69, 0.65, 0),
            (69, 49, 32, 0.59, 0),
            (134, 103, 63, 0.57, 0),
            (25, 32, 28, 0.64, 0.16),
        ),
        (
            (108, 61, 44, 0.46, 0.39),
            (233, 198, 147, 0.34, 0.69),
            (59, 42, 37, 0.48, 0.54),
            (187, 117, 57, 0.39, 0.62),
            (131, 65, 41, 0.61, 0),
            (76, 39, 30, 0.59, 0),
            (159, 96, 60, 0.55, 0),
            (35, 21, 19, 0.64, 0.13),
        ),
    ),
    "rift": (
        (
            (57, 78, 112, 0.36, 0.61),
            (198, 220, 234, 0.27, 0.76),
            (38, 45, 57, 0.48, 0.52),
            (210, 139, 66, 0.35, 0.72),
            (85, 49, 37, 0.55, 0),
            (62, 38, 34, 0.57, 0),
            (151, 77, 43, 0.5, 0),
            (18, 25, 32, 0.67, 0.23),
        ),
        (
            (100, 99, 106, 0.39, 0.54),
            (229, 226, 216, 0.3, 0.76),
            (44, 40, 44, 0.47, 0.52),
            (169, 81, 39, 0.4, 0.67),
            (125, 71, 40, 0.61, 0),
            (90, 49, 39, 0.58, 0),
            (186, 140, 84, 0.53, 0),
            (28, 22, 30, 0.6, 0.23),
        ),
    ),
}


def grain(
    np, smooth, noise, recipe, special, m, x, y, z, scale, medium, matte, rand, rgb, depth, finish
):
    shape = recipe["shape"]
    h = z - recipe["reach"]
    if m == 0 and shape == "grove":
        # Fibres turn with the hooked blade, becoming almost horizontal at the root.
        X = x * 167 / recipe["blade"]
        Z = h * 164 / recipe["drop"]
        curve = X - 0.00345 * Z**2 + 0.13 * Z + 1.6 * medium + 2.7 * scale
        bundle = np.sin(curve * 0.305 + np.sin(0.08 * Z) + 2 * scale)
        hair = noise(0.71 * curve, 0.032 * Z)
        stripe = smooth(bundle + 0.15 * matte, 0.73, 1.18) * smooth(-scale, -1.0, 0.72)
        v = np.float32((64.0, 53.0, 19.0) if special else (62.0, 61.0, 29.0))
        rgb += stripe[:, None] * v + (hair * 10 + bundle * 7)[:, None]
        depth += hair * 0.08 + stripe * 0.16
        finish -= stripe * 0.068
    elif m == 0 and shape == "rift":
        # Fold lines in individual split plates, cut by pale mineral seams.
        slab = x * 178 / recipe["blade"]
        slope = np.where(h > 24.0, -0.36, 0.19)
        joint = -96 + slope * (h - 24)
        shift = np.where(slab < joint, 0.0, np.where(slab < -55, 28.0, 7.0))
        f = h + 0.43 * slab + 0.19 * y + 2.9 * scale + 1.6 * medium + 0.29 * matte + shift
        layer = np.sin(0.17 * f + 0.62 * scale)
        line = 1.0 - smooth(abs(np.sin(0.115 * f)), 0.022, 0.19)
        thin = 1.0 - smooth(abs(np.sin(0.42 * f + 0.65)), 0.008, 0.111)
        rgb += (layer * 13 + line * 46 + thin * 24 + shift * 0.78)[:, None] * np.float32(
            (0.8, 0.96, 1.0)
        )
        depth += 0.102 * line + 0.06 * thin
        finish += 0.025 * layer - 0.055 * line
    elif m == 0 and shape == "river":
        # Patches of forging scale beneath the brighter cutting bevel.
        stain = smooth(scale - 0.38 * matte + 0.23 * rand, 0.22, 1.4)
        rgb -= stain[:, None] * np.float32((21.0, 28.0, 33.0))
        finish += stain * 0.065
    elif m == 1:
        grind = noise(0.038 * x + 0.02 * h, 1.16 * h - 0.18 * x)
        rgb += 8 * grind[:, None]
        depth += 0.045 * grind
    elif m == 3:
        oxide = smooth(scale + 0.46 * matte - 0.71 * medium, 0.61, 1.36)
        rgb -= oxide[:, None] * np.float32((46.0, 12.0, -8.0))
    return rgb, depth, finish

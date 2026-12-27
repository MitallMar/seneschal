"""Inspection finishes for free assemblies. Material swatches, no specific trophy map."""

import numpy as np

from .texture import noise

SWATCHES = {
    "Hide": (153, 91, 47, 0.63, 0.02),
    "Wrap": (84, 43, 29, 0.58, 0.01),
    "Edge": (228, 185, 119, 0.58, 0.02),
    "Bronze": (206, 154, 80, 0.35, 0.67),
    "Iron": (58, 54, 49, 0.42, 0.54),
    "Horn0": (192, 135, 78, 0.45, 0.045),
    "Horn1": (188, 148, 100, 0.45, 0.045),
    "Horn2": (147, 96, 66, 0.45, 0.045),
}


def paint(field, recipe, low):
    color = np.ones((*field.shape[:2], 4), np.float32)
    rm = np.ones_like(color)
    height = np.zeros(field.shape[:2], np.float32)
    for k, (red, green, blue, rough, metal) in enumerate(SWATCHES.values()):
        mask = field[:, :, 3] == k
        if not mask.any():
            continue
        x, y, z, _, _axis, edge, bevel, _, _ = field[mask].T
        grain = noise(x * 0.81 + y * 0.1, z * 0.73 + y * 0.15)
        tone = noise(x * 0.056 - y * 0.03, z * 0.08) * 10 + grain * 6 + 28 * edge + 8 * bevel
        color[mask, :3] = np.clip((np.array([red, green, blue]) + tone[:, None]) / 255.0, 0, 1)
        rm[mask, 1] = np.clip(rough + 0.035 * grain - 0.08 * edge, 0.2, 0.9)
        rm[mask, 2] = metal
        height[mask] = grain * 0.045 + 0.15 * edge
    y, x = np.gradient(height)
    normal = np.ones_like(color)
    v = np.stack([-x, -y, np.ones_like(x)], axis=2)
    normal[:, :, :3] = 0.5 + 0.5 * v / np.linalg.norm(v, axis=2, keepdims=True)
    alt = color.copy()
    alt[:, :, :3] *= np.array([0.72, 0.80, 0.91])
    return [(color, rm, normal), (alt, rm, normal)]

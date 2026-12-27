"""Tileable woven linen, raised quilting, bridle leather and hammered metal. Seeded PBR tiles."""

from functools import lru_cache

import cv2
import numpy as np
from base import unit
from scipy.ndimage import gaussian_filter

# sRGB base, roughness, metallic, substance.
PIGMENTS = {
    "Quilt": ((156, 48, 37), 0.81, 0, "quilt"),
    "Cordovan": ((92, 28, 21), 0.66, 0, "hide"),
    "Wool": ((66, 65, 66), 0.83, 0, "twill"),
    "Slate": ((99, 94, 83), 0.73, 0, "twill"),
    "Pine": ((26, 77, 78), 0.78, 0, "twill"),
    "Sea": ((54, 109, 107), 0.78, 0, "twill"),
    "Ochre": ((211, 161, 87), 0.63, 0.02, "twill"),
    "Buff": ((221, 188, 140), 0.66, 0, "hide"),
    "Umber": ((71, 38, 27), 0.71, 0, "hide"),
    "Russet": ((123, 62, 34), 0.6, 0, "hide"),
    "Steel": ((109, 136, 155), 0.4, 0.61, "forge"),
    "Blue": ((61, 83, 100), 0.45, 0.52, "forge"),
    "Midnight": ((35, 43, 51), 0.52, 0.48, "forge"),
    "Bright": ((184, 194, 196), 0.34, 0.69, "forge"),
    "Bronze": ((186, 116, 43), 0.42, 0.61, "gold"),
    "Gold": ((239, 174, 75), 0.36, 0.63, "gold"),
}


def png(a):
    ok, buffer = cv2.imencode(
        ".png", np.uint8(np.clip(np.round(a), 0, 255))[..., ::-1], [cv2.IMWRITE_PNG_COMPRESSION, 5]
    )
    if not ok:
        raise ValueError("tile encoder failed")
    return buffer.tobytes()


@lru_cache(None)
def tile(kind, low):
    n = (256 if kind == "quilt" else 128) if low else (768 if kind == "quilt" else 384)
    rng = np.random.default_rng(54027)
    y, x = (np.indices((n, n), dtype=np.float32) + 0.5) / n

    def noise(sigma):
        v = gaussian_filter(
            rng.standard_normal(x.shape).astype(np.float32), sigma * n / 512, mode="wrap"
        )
        return (v - v.mean()) / v.std()

    macro = noise(25)
    medium = noise(5)
    grain = noise(0.72)
    fine = noise(0.2)
    discolor = macro * 0.044 + medium * 0.027 + grain * 0.022
    rough = macro * 0.037 + grain * 0.047
    phase = 2 * np.pi
    if kind in ("twill", "quilt"):
        weave = np.cos(phase * (96 * x + 24 * y)) * 0.65 + np.cos(phase * (96 * y - 24 * x)) * 0.35
        relief = 0.17 * grain + 0.2 * weave + 0.18 * medium
        shade = 0.94 + discolor + 0.061 * weave
        if kind == "quilt":
            xx = x + 0.0047 * macro
            yy = y + 0.0038 * medium
            # Interlocking stitched diamonds with a thread caught in each depression.
            j = np.abs(np.sin(np.pi * 2 * (xx + yy)))
            k = np.abs(np.sin(np.pi * 2 * (xx - yy)))
            seam = np.minimum(j, k)
            well = np.exp(-((seam / 0.135) ** 2))
            stitch = np.exp(-((seam / 0.049) ** 2)) * (
                np.cos(phase * 28 * (xx + yy)) * (j > k) + np.cos(phase * 28 * (xx - yy)) * (k >= j)
                > 0.04
            )
            puff = (j * k) ** 0.65
            shade *= 0.84 + 0.18 * puff - 0.4 * well + 0.37 * stitch
            relief += 10 * puff - 1.6 * well + 1.6 * stitch
    elif kind == "hide":
        shade = 0.90 + discolor * 1.35 + 0.03 * fine
        relief = 0.6 * grain + 0.35 * medium
        rough += 0.032 * medium
    else:
        pits = fine < -2.55
        brush = np.sin(phase * 136 * y + 0.45 * medium)
        shade = 0.925 + discolor * 0.83 - 0.22 * pits + 0.013 * brush
        relief = 0.12 * grain + 0.19 * medium - 0.45 * pits + 0.04 * brush
        for _ in range(10 if kind == "forge" else 5):
            i, j = rng.uniform(0.1, 0.9, 2)
            v = rng.uniform(-0.72, 0.72)
            scratch = np.exp(-((((y - j) - (x - i) * v) * n * 0.98) ** 2)) * np.exp(
                -(((x - i) / rng.uniform(0.02, 0.07)) ** 2)
            )
            relief -= 0.7 * scratch
            shade += 0.12 * scratch
        rough += 0.043 * medium + 0.018 * brush
    slopes = np.gradient(relief)
    normal = unit(np.stack([-slopes[1], slopes[0], np.ones_like(x) * 2.6], axis=-1))
    occlusion = np.minimum(shade * 1.11, 1)
    orm = np.stack([occlusion, 0.79 + rough, np.ones_like(x)], axis=-1)
    rgb = shade[..., None] * np.ones(3)
    return png(rgb * 255), png(orm * 255), png((normal + 1) * 127.5)


def material(doc, key, low, texture):
    color, r, m, kind = PIGMENTS[key]

    def tx(channel):
        return {"index": texture(kind + "_" + str(channel), tile(kind, low)[channel])}

    return {
        "name": "Pass " + key,
        "doubleSided": True,
        "pbrMetallicRoughness": {
            "baseColorFactor": [*[(x / 255) ** 2.2 for x in color], 1.0],
            "baseColorTexture": tx(0),
            "roughnessFactor": min(1, r / 0.79),
            "metallicFactor": m,
            "metallicRoughnessTexture": tx(1),
        },
        "occlusionTexture": dict(tx(1), strength=0.47),
        "normalTexture": dict(tx(2), scale=0.81 if kind == "quilt" else 0.45),
    }

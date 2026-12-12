"""Generate iris albedo in UV space and a native detail-band test for the skin."""

import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

root = Path(sys.argv[1])
out = root / "cache/eyes"
rng = np.random.default_rng(1285)


def ramp(x, a, b):
    v = np.clip((x - a) / (b - a), 0, 1)
    return v * v * (3 - 2 * v)


def iris(refine=False, palette="study"):
    # Coordinates in iris radii. Polar noise wraps at the horizontal seam.
    t = (np.arange(2048, dtype="f") - 1023.5) / 1024
    x, y = np.meshgrid(t, t)
    r = np.hypot(x, y)
    a = np.arctan2(y, x) / (2 * np.pi)

    def noise(n, m, angle=a):
        grid = rng.standard_normal((m, n), dtype="f")
        return cv.remap(
            grid, angle * n, r * (m - 2), cv.INTER_CUBIC, borderMode=cv.BORDER_WRAP
        )

    bend = a + 0.0027 * noise(35, 6) + 0.0007 * noise(130, 12)
    strand = noise(350, 12, bend)
    fiber = noise(920, 22, bend)
    silk = noise(1730, 50, bend)
    tuft = noise(106, 6, bend)
    cloud = noise(45, 5, bend)
    rim = r + 0.034 * tuft + 0.028 * cloud + 0.012 * strand
    lacy = np.exp(-(((rim - 0.51) / 0.029) ** 2))
    v = (
        1
        + 0.14 * tuft
        + 0.16 * strand
        + 0.115 * fiber
        + 0.055 * silk
        + 0.095 * cloud
        + 0.34 * lacy
    )
    v *= 0.78 + 0.28 * ramp(r, 0.19, 0.41) - 0.44 * ramp(r, 0.76, 1.02)
    if palette == "advance":
        return
    # Copper near the pupil, mauve crypts in the outer stroma.
    mauve = ramp(rim, 0.40, 0.83) * 0.83 + 0.18 * ramp(cloud, 0.1, 1.6)
    copper = np.array([120, 69, 28], dtype="f")
    tint = np.array([92, 63, 82], dtype="f")
    field = copper + (tint - copper) * mauve[:, :, None]
    field *= v.clip(0.41, 2.4)[:, :, None]
    field += np.maximum(0, (strand + 0.6 * fiber - 1.0))[:, :, None] * np.array(
        [15, 17, 19], dtype="f"
    )
    shapes = [
        (0.356, 0.126, 0.048),
        (0.314, 0.126, 0.048),
        (0.398, 0.126, 0.048),
        (0.356, 0.126, 0.066),
        (0.356, 0.126, 0.038),
    ]
    if refine:
        shapes = {
            "study": [(0.295, 0.096, 0.031)] * 3,
            "amber": [(0.323, 0.124, 0.053)] * 3,
            "honey": [(0.316, 0.116, 0.046)],
        }[palette]
        # Irregular branching and dark crypts break up long radial striations.
        a2 = bend + 0.0055 * noise(81, 11)
        lines = noise(410, 21, a2)
        crypt = noise(114, 12, a2) + 0.32 * lines + 0.21 * strand
        v *= (
            1
            + 0.105 * lines
            - 0.34 * ramp(crypt, 0.76, 1.56)
            + 0.24 * np.exp(-(((crypt - 0.68) / 0.165) ** 2))
        )
    for i, (w, h, bridge) in enumerate(shapes):
        if refine:
            tint = np.array([103, 73, 78], dtype="f")
            col = np.array([133, 79, 43], dtype="f")
            strength = 0.44 if palette == "honey" else [0.79, 0.44, 1.12][i]
            field = (col + (tint - col) * (strength * mauve[:, :, None])) * v.clip(
                0.4, 2.4
            )[:, :, None]
            field += np.maximum(0, (lines + 0.4 * fiber - 0.74))[:, :, None] * np.array(
                [17, 19, 24], dtype="f"
            )
            if palette == "honey":
                # Previous honey (study 6), a small lift and a warmer lower half.
                field *= 1.045 + 0.055 * ramp(y, 0.04, 0.65)[:, :, None] * np.array(
                    [1.0, 0.68, 0.12], dtype="f"
                )
                i = 11
            elif palette == "amber":
                top = np.array([86, 44, 31], dtype="f")
                sun = np.array([190, 135, 44], dtype="f")
                amber = np.array([158, 76, 23], dtype="f")
                color = (
                    top
                    + (amber - top) * ramp(y, -0.68, 0.04)[:, :, None]
                    + (sun - amber) * ramp(y, 0, 0.62)[:, :, None]
                )
                color *= 1 - 0.29 * ramp(r, 0.75, 1.02)[:, :, None]
                field = color * (1 + (v - 1) * 0.72).clip(0.52, 1.7)[:, :, None]
                field *= [1.0, 0.84, 1.17][i]
                field += np.maximum(0, (lines + 0.4 * fiber - 0.74))[
                    :, :, None
                ] * np.array([13, 15, 12], dtype="f")
                i += 8
            else:
                i += 5
        # Smooth union of elliptical terminals and a tapered central bridge.
        xx = np.abs(x)
        radius = {"study": 0.079 if refine else 0.103, "amber": 0.106, "honey": 0.102}[
            palette
        ]
        cap = np.hypot((xx - w + radius) * h / radius, y) - h
        band = np.maximum(
            xx - w + radius,
            abs(y) - bridge - (0.012 if refine else 0.016) * (xx / 0.23) ** 2,
        )
        sdf = np.minimum(cap, band) - np.maximum(0.060 - abs(cap - band), 0) ** 2 / 0.24
        edge = sdf
        mask = ramp(edge, -0.009, 0.02) * (0.72 + 0.28 * ramp(edge, 0, 0.076))
        rgb = field * mask[:, :, None] + np.array([9, 6, 6], dtype="f") * (
            1 - mask[:, :, None]
        )
        assert cv.connectedComponents((mask < 0.5).astype("uint8"))[0] == 2
        Image.fromarray(rgb.clip(0, 255).astype("uint8")).save(
            out / f"T_AnnaIris_{i}.png", compress_level=1
        )
    print("Iris UV complete")


def skin():
    # Preserve the assembled low frequencies. Add only the detail lost at 2K.
    src = np.asarray(
        Image.open(root / "results/D_anchor.png").convert("RGB"), dtype="f"
    )
    small = cv.resize(src, (2048, 2048), interpolation=cv.INTER_AREA)
    detail = src - cv.resize(small, (4096, 4096), interpolation=cv.INTER_CUBIC)
    base = np.asarray(
        Image.open(root / "cache/lids/T_Lids_1.png").convert("RGB"), dtype="f"
    )
    # Suppress detail at changed texels and around corrected eyelashes.
    weight = 1 - ramp(np.max(abs(base - small), axis=2), 10, 30)
    for x in (645, 1148):
        weight[673:795, x - 4 : x + 259] = 0
    weight = cv.GaussianBlur(weight, (13, 13), 2)
    trial = (
        cv.resize(base, (4096, 4096), interpolation=cv.INTER_CUBIC)
        + detail * cv.resize(weight, (4096, 4096))[:, :, None]
    )
    Image.fromarray(trial.round().clip(0, 255).astype("uint8")).save(
        out / "T_AnnaStudy4.png", compress_level=1
    )


palette = sys.argv[2] if len(sys.argv) > 2 else "study"
if palette == "study":
    iris()
    iris(True)
    skin()
elif palette == "amber":
    out = root / "cache/amber"
    iris(True, "amber")
elif palette == "honey":
    out = root / "cache/honey"
    # Advance the procedural seed exactly as for the original honey.
    iris(False, "advance")
    iris(True, "honey")
else:
    raise ValueError(palette)

"""Синтез плавной шестисекундной мимики в пространстве кривых RigLogic."""

import json
import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d

folder = Path(sys.argv[-1]) / "cache/smooth"
idle, happy, blink = [
    json.loads((folder / (n + ".json")).read_text()) for n in ("idle", "happy", "blink")
]
t = np.arange(361) / 60
prefix = "ctrl_expressions_"


def ease(a, b):
    v = np.clip((t - a) / (b - a), 0.0, 1.0)
    return v**3 * (10 + v * (-15 + 6 * v))


def pulse(a, b, c, d):
    return ease(a, b) - ease(c, d)


def sample(src, key, time):
    if key not in src["curves"]:
        return np.zeros_like(time)
    return np.interp(src["start"] + time, *src["curves"][key])


def make(sigma):
    d = {}
    for key in sorted(idle["curves"].keys() | happy["curves"].keys()):
        k = key[len(prefix) :]
        rest = sample(idle, key, np.linspace(0, 2, 121))
        neutral = np.median(rest)
        # Keep low-amplitude expression changes, decouple rest from noisy mouth keys.
        ref = sample(happy, key, np.clip(t - 2, 0, 2))
        ref = gaussian_filter1d(ref, sigma, mode="nearest")
        phase = (
            -0.09
            if k.startswith(("eye", "brow"))
            else 0.05
            if k.startswith("jaw")
            else 0
        )
        amount = pulse(1.48 + phase, 2.85 + phase, 3.8 + phase, 5.55 + phase)
        y = neutral + (ref - neutral) * amount
        if k.startswith("mouthlipssticky") and np.min(ref) < -1:
            y = np.minimum(0, y)
        if k.startswith("eyelook"):
            direction = k[7:-1]
            y = {
                "left": 0.11 * pulse(0.05, 0.46, 0.88, 1.35),
                "right": 0.075 * pulse(2.42, 2.87, 3.75, 4.35),
                "down": 0.038 * pulse(0.4, 0.8, 1.16, 1.7)
                + 0.035 * pulse(4.05, 4.45, 4.94, 5.35),
            }.get(direction, np.zeros_like(t))
        if k.startswith("brow"):
            y += 0.13 * neutral * np.sin(2 * np.pi * t / 3)
        if k.startswith("neckthroat"):
            y = neutral * np.cos(2 * np.pi * t / 6)
        if k.startswith(("eyeblink", "eyewiden", "eyelidpress")):
            target = sample(blink, key, 1.0)
            if k.startswith("eyeblink"):
                target = 1.0
            if k.startswith("eyewiden"):
                target = 0.0
            offset = 0.009 if k.endswith("r") else 0.0
            w = 0.95 * pulse(
                0.722 + offset, 0.855 + offset, 0.883 + offset, 1.108 + offset
            ) + pulse(4.69 + offset, 4.83 + offset, 4.89 + offset, 5.14 + offset)
            y += (target - y) * w
        if np.max(abs(y)) > 1.0e-5:
            d[key] = y
    return d


# Выбираем минимальное сглаживание, дающее минимум 80% снижения
# RMS вторых разностей против исходного участка улыбки без утраты пика >5%.
def rms(a):
    return float(np.sqrt(np.mean(np.diff(a, n=2, axis=-1) ** 2)))


stats = []
for width in (1.5, 3.0, 5.0):
    d = make(width)
    names = [k for k in d if k.startswith((prefix + "mouth", prefix + "jaw"))]
    raw = np.array([sample(happy, k, t[174:228] - 2) for k in names])
    smooth = np.array([d[k][174:228] for k in names])
    peak = float(max(d[prefix + "mouthcornerpulll"]))
    ratio = rms(smooth) / rms(raw)
    stats.append([width, ratio, peak])
    print("sigma, ratio, peak", stats[-1])
passed = [s[0] for s in stats if s[1] < 0.2 and s[2] > 0.95 * 0.79758]
assert passed
d = make(min(passed))
assert all(abs(y[0] - y[-1]) < 1e-6 for y in d.values())
(folder / "keys.json").write_text(
    json.dumps({k: [round(float(i), 6) for i in v] for k, v in d.items()})
)
(folder / "series.json").write_text(json.dumps(stats))

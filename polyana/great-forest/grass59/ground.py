"""Восстановить приближённую поверхность по основаниям травы, единицы см."""

from prepare import work
import numpy as np
from scipy.interpolate import LinearNDInterpolator, NearestNDInterpolator
from scipy.ndimage import gaussian_filter
import json

d = np.array(
    [
        r[:3]
        for g in json.loads((work / "forest.json").read_text())["groups"]
        for r in g["rows"]
    ]
)
y, x = np.mgrid[-4200:4201:35, -4200:4201:35]
z = LinearNDInterpolator(d[:, :2], d[:, 2])(x, y)
bad = np.isnan(z)
z[bad] = NearestNDInterpolator(d[:, :2], d[:, 2])(x[bad], y[bad])
z = gaussian_filter(z, 0.65) + 1.5
(work / "z.json").write_text(json.dumps(z.round(2).tolist()))

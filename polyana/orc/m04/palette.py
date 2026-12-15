"""Lightweight procedural colour preview. Four packed source maps stay intact."""

import numpy as np
from geom import G, smoothstep
from tones import masks
from sculpt import bell

v = np.load("G.npy")
masks(v)
data = dict(np.load("tones.npz"))
skin = G == 0
x, d, z = v.T
x = abs(x)
tone = data["tone"]
tone[skin] *= [0.89, 1.04, 0.98]
lip = smoothstep((26 - x) / 7) * bell(z - 89, 12) * skin * smoothstep((d - 71) / 15)
tone += lip[:, None] * [0.023, -0.010, 0.000]
data["uv3"][:, 0] *= 0.958
data["uv3"][:, 1] *= 0.958
np.savez("tones.npz", **data)

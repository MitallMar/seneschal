"""E18 fit02. Preserve scute aspect on a curved support."""

import math
from math import cos, radians, sin

import numpy as np

from .leather import Hide
from .mount import LEAVES, steps
from .primitives import loft

DEFAULT = {"edge": "shaped", "recess": 1.0, "extension": 0.0, "scale": 1.0, "ease": 0.0}


class Hound(Hide):
    def shell(self, k, z0, z1, axis, ratio, crest, swing):
        """Specify the visible aspect; each station solves for angular extent on the arm."""
        raw = LEAVES["profiles"][k][1:-1]
        widest = max(q[1] for q in raw)
        crown = max(q[2] for q in raw)
        key = "leaf" + str(k)
        width = (z1 - z0) / ratio * self.style["scale"]
        d = 4.05
        steps_u = [-1, -0.90, -0.3, 0.05, 0.11, 0.17, 0.26, 0.4, 0.70, 1]
        sections = []
        marks = []
        guide = []
        for j, q in enumerate(raw):
            t = (raw[0][0] - q[0]) / (raw[0][0] - raw[-1][0])
            z = z0 + t * (z1 - z0)
            center = axis + swing * (t - 0.5) + 1.4 * math.sin(5.2 * t + 0.45 * k)
            # Fixed chord in the plate's transverse plane. A constant angle
            # would double its width as the target becomes more muscular.
            chord = width * q[1] / widest
            b0 = 0.02
            b1 = 40.0
            tangent = np.array([cos(radians(axis)), sin(radians(axis))])
            for _ in range(18):
                b = (b0 + b1) * 0.5
                actual = (
                    np.array(self.xy(z, center + b, d + 2.6)) - self.xy(z, center - b, d + 2.6)
                ) @ tangent
                if actual < chord:
                    b0 = b
                else:
                    b1 = b
            guide.append([z, center, b, (j + 1) / (len(raw) + 1)])
            if self.low and j not in sorted(
                {
                    0,
                    2,
                    int(0.27 * len(raw)),
                    len(raw) // 2,
                    int(0.66 * len(raw)),
                    len(raw) - 3,
                    len(raw) - 1,
                }
            ):
                continue
            u = [0, 2, 4, 7, 9] if self.low else list(range(10))
            top = [
                self.xy(z, center + b * steps_u[i], d + 2.6 + crest * q[i + 3] / crown) for i in u
            ]
            bottom = [self.xy(z, center + b * x, d) for x in steps(1, -1, 4 if self.low else 9)]
            sections.append((z, top + bottom))
        self.shells[key] = guide
        for n, j in enumerate([int(0.27 * len(raw)), int(0.66 * len(raw))]):
            z, mid, b, _ = guide[j]
            a = mid - 0.30 * b
            thick = d + 2.6 + crest * raw[j][5] / crown
            self.pin(key + "n" + str(n), z, a, thick - 0.2, 2.50, "Bronze")
            marks.append((z, a, thick))
        self.slot(
            "scute",
            "Horn" + str(k),
            key,
            loft(sections),
            marks,
            source=k,
            crown=crest,
            axis=axis,
            requested_ratio=ratio,
            span_mm=width,
            range_z=[z0, z1],
        )

    def make(self):
        self.leather()
        self.belt(0, 73.0, 17.0)
        self.belt(1, 159.0, 17.0)
        ext = self.style["extension"]
        self.shell(0, 66.0, 242.0 + ext, 1.0, 3.55, 11.8, 4.0)
        self.shell(1, 58.0, 207.0 + ext * 0.28, 38.9, 3.04, 9.9, -4.0)
        self.shell(
            2,
            62.0,
            198.0 + ext * 0.28 - 27.0 * self.scoop,
            -39.0 + 2.0 * self.scoop,
            3.28,
            10.0,
            6.0 + 2.0 * self.scoop,
        )
        return self.program()

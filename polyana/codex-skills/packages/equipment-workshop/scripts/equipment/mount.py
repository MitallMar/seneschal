"""Surface-mounted gear parts. Local +Z along the support, outside -Y at zero degrees."""

import itertools
import json
import math
from math import cos, degrees, radians, sin
from pathlib import Path

from .primitives import box, circle, coords, loft, rect, shift, spin

LEAVES = json.loads(Path(__file__).with_name("leaves.json").read_text("utf8"))


def mix(a, b, u):
    return a + (b - a) * u


def lerp(points, t):
    for (a, x), (b, y) in itertools.pairwise(points):
        if t <= b:
            return mix(x, y, max(0, (t - a) / (b - a)))
    return points[-1][1]


def steps(a, b, n):
    return [mix(a, b, i / n) for i in range(n + 1)]


class Mount:
    def __init__(self, profile, low):
        self.p = profile
        self.low = low
        self.parts = {}
        self.book = {}
        self.shells = {}

    def r(self, z, a):
        p = self.p
        n = len(p["radii"][0])
        t = a * n / 360
        i = math.floor(t)
        v = lerp(
            [
                (k, mix(row[i % n], row[(i + 1) % n], t - i))
                for k, row in zip(p["stations"], p["radii"])
            ],
            z,
        )
        for az, loc, height, sw, sz in p["protrusions"]:
            v += height * math.exp(
                -((((a - az + 180) % 360 - 180) / sw) ** 2) - ((z - loc) / sz) ** 2
            )
        return v + p["layer"] + p["ease"] + (0.95 if self.low else 0)

    def xy(self, z, a, d):
        r = self.r(z, a) + d
        return r * sin(radians(a)), -r * cos(radians(a))

    def put(self, code, material, name, expr, points, **settings):
        label = material + "_" + name
        if label in self.parts:
            raise ValueError(label)
        self.parts[label] = expr + " | flat()"
        self.book[label] = {
            "part": code,
            "material": material,
            "anchors": [[*self.xy(z, a, d), z] for z, a, d in points],
            "params": settings,
        }

    def band(self, code, mat, name, lo, hi, a, b, d, th, cut=0, steps_z=3):
        if not (0 < b - a < 285 and hi - lo > 2 * cut and 0 < th < 10):
            raise ValueError(name)
        rows = []
        for z in sorted(set(steps(lo, hi, steps_z) + ([lo + cut, hi - cut] if cut else []))):
            trim = degrees(max(0, cut - min(z - lo, hi - z)) / self.r(z, (a + b) * 0.5))
            ts = steps(a + trim, b - trim, math.ceil((b - a) / (14 if self.low else 7)))
            pts = [self.xy(z, t, d + th) for t in ts] + [self.xy(z, t, d) for t in reversed(ts)]
            rows.append((z, pts))
        self.put(
            code,
            mat,
            name,
            loft(rows),
            [(lo, a, d), (hi, b, d)],
            arc=[a, b],
            length=hi - lo,
            depth=th,
            cut=cut,
        )

    def stud(self, name, z, a, d, r=3.4, mat="Bronze", h=2.2):
        sections = [(-1.6, r), (0.58 * h, r), (h, 0.69 * r)]
        u = loft([(q, circle(rad, rad, 6 if self.low else 10)) for q, rad in sections])
        self.put(
            "pin",
            mat,
            name,
            u + spin(x=90) + spin(z=a) + shift(*self.xy(z, a, d), z),
            [(z, a, d)],
            radius=r,
            depth=h,
        )

    def clasp(self, name, z, a, d, width):
        h = width + 7
        w = 24
        pose = spin(z=a) + shift(*self.xy(z, a, d), z)

        def poly(q):
            return "[" + ",".join(coords(*v) for v in q) + "]"

        ex = (
            "extrude2d("
            + poly(rect(w, h, 4))
            + ",-0.002,0.002,holes=["
            + poly(rect(w - 6, h - 6, 2))
            + '],plane="xz")'
        )
        self.put("buckle", "Bronze", "ring" + name, ex + pose, [(z, a, d)], width=w, height=h)
        self.put(
            "tongue",
            "Iron",
            "bar" + name,
            box((23, 3.8, 2.7), (0, -1.7, 0), 0 if self.low else 0.58) + pose,
            [(z, a, d)],
            length=23,
        )

    def leaf(self, name, k, lo, hi, angle, spread, d, h):
        if not 22 < spread < 71 or not 4 <= h <= 16:
            raise ValueError("horn")
        src = LEAVES["profiles"][k]
        src = src[1:-1]
        widest = max(q[1] for q in src)
        crown = max(q[2] for q in src)
        rows = []
        guide = []
        for j, q in enumerate(src):
            t = (src[0][0] - q[0]) / (src[0][0] - src[-1][0])
            z = mix(lo, hi, t)
            b = spread * q[1] / widest * 0.5
            mid = angle + 4 * sin(4 * t + 0.45 * k) - 2
            guide.append([z, mid, b, (j + 1) / (len(src) + 1)])
            if self.low and j not in (0, 2, len(src) // 2, len(src) - 3, len(src) - 1):
                continue
            u = [-1, -0.90, -0.3, 0.05, 0.11, 0.17, 0.26, 0.4, 0.70, 1]
            top = [
                self.xy(z, mid + b * u[i], d + 2.6 + h * q[i + 3] / crown)
                for i in ([0, 2, 4, 7, 9] if self.low else range(10))
            ]
            bottom = [self.xy(z, mid + b * x, d) for x in steps(1, -1, 4 if self.low else 8)]
            rows.append((z, top + bottom))
        self.shells[name] = guide
        self.put(
            "scute",
            "Horn" + str(k),
            name,
            loft(rows),
            [(lo, angle, d), (hi, angle, d)],
            source=k,
            arc=spread,
            crown=h,
        )
        for j in [int(0.27 * len(src)), int(0.66 * len(src))]:
            z, mid, b, _ = guide[j]
            self.stud(
                name + str(j), z, mid - 0.30 * b, d + 2.6 + h * src[j][5] / crown, 2.55, "Iron", 1.8
            )

    def program(self):
        return 'units("m")\n' + "".join(k + " = " + v + "\n" for k, v in self.parts.items())

"""Smooth support, edging, stitches, tangent-plane hardware and E18 leather cut."""

import itertools
import math
from math import degrees, pi

import numpy as np
from scipy.interpolate import CubicSpline, RectBivariateSpline

from .mount import Mount, steps
from .primitives import box, circle, coords, loft, mm, rect, shift, spin


def rows(points):
    return "[" + ",".join(coords(*v) for v in points) + "]"


def sheet(grid, t):
    return "sheet([" + ",".join(rows(row) for row in grid) + "],t=" + mm(t) + ")"


def sweep(line, r, n=6):
    return "sweep(" + rows(circle(r, r, n)) + "," + rows(line) + ")"


def smooth(v):
    return max(0.0, min(1.0, v)) ** 2 * (3.0 - 2.0 * max(0.0, min(1.0, v)))


class Hide(Mount):
    def __init__(self, profile, low, design):
        super().__init__(profile, low)
        self.style = design
        self.goals = {}
        # Periodic angular padding. The field stores the inside surface, not the centreline.
        data = np.asarray(profile["radii"])
        n = data.shape[1]
        pad = 6
        self.surface = RectBivariateSpline(
            np.array(profile["stations"]),
            np.arange(-pad, n + pad) * 360 / n,
            np.pad(data, ((0, 0), (pad, pad)), mode="wrap"),
        )
        self.lip = CubicSpline(profile["angles"], profile["wrist"])
        self.scoop = self.style.get("recess", 0.0)
        hi = np.asarray(profile["elbow"])
        self.cap = CubicSpline(
            profile["angles"], hi + self.scoop * (np.asarray(profile.get("recess", hi)) - hi)
        )
        self.backing = 4.8

    def r(self, z, a):
        return (
            float(self.surface.ev(z, a % 360))
            + self.p["ease"]
            + (0.92 if self.low else 0)
            + self.style.get("ease", 0.0)
        )

    def point(self, z, a, d):
        return (*self.xy(z, a, d), z)

    def slot(self, code, mat, name, expr, points, **settings):
        self.put(code, mat, name, expr, points, **settings)
        return mat + "_" + name

    def cut(self, a, end):
        if end:
            return float(self.cap(a)) + self.style.get("extension", 0.0) * math.exp(
                -((a / 37) ** 2)
            )
        return {"shaped": float(self.lip(a)), "square": 33.0, "short": 59.56}[self.style["edge"]]

    def pattern(self, t, u):
        # t=0 wrist, t=1 elbow. Narrow the waist, keep two belt tabs.
        taper = 1.6 * math.cos(3 * pi * t)
        corner = 5 * (1 - smooth(t / 0.065)) + 5 * (1 - smooth((1 - t) / 0.067))
        wing = 7.1 * math.exp(-(((t - 0.252) / 0.145) ** 2)) + 6.7 * math.exp(
            -(((t - 0.784) / 0.131) ** 2)
        )
        a = u * (66.0 + wing + taper - corner)
        lo = self.cut(a, False)
        hi = self.cut(a, True)
        return lo + (hi - lo) * t, a

    def leather(self):
        nr, na = (11, 18) if self.low else (24, 38)
        T = steps(0, 1, nr)
        U = steps(-1, 1, na)

        def panel(key, mat, grid, d, th):
            centers = [[self.point(*p, d) for p in row] for row in grid]
            self.slot(
                "cuff" if key == "body" else "rim",
                mat,
                key,
                sheet(centers, th),
                [(*grid[j][k], d) for j, k in [(0, 0), (0, -1), (-1, 0), (-1, -1)]],
                depth=th,
            )

        grid = [[self.pattern(t, u) for u in U] for t in T]
        panel("body", "Hide", grid, 2.4, 4.8)
        # Finish both cut edges with a burnished dark binding and a folded linen lip.
        for j in [0, 1]:
            sign = 1 if j == 0 else -1

            def offset(u, d, j=j, sign=sign):
                _z, a = self.pattern(j, u)
                lo = self.cut(a, False)
                hi = self.cut(a, True)
                return self.pattern(j + sign * d / (hi - lo), u)

            if not self.low:
                panel(
                    "facing" + str(j),
                    "Wrap",
                    [[offset(u, s) for u in U] for s in (0, 4.5, 8.5)],
                    4.85,
                    1.30,
                )
            panel(
                "fold" + str(j),
                "Edge",
                [[offset(u, s) for u in U] for s in (-0.88, 4.15)],
                2.73,
                6.90,
            )
            if not self.low:
                for h, interval in enumerate(itertools.pairwise(U)):
                    a, b = interval
                    u0 = a + 0.14 * (b - a)
                    u1 = b - 0.14 * (b - a)
                    p0 = offset(u0, 6.52)
                    p1 = offset(u1, 6.50)
                    line = [self.point(*p0, 5.13), self.point(*p1, 5.13)]
                    self.slot(
                        "stitch",
                        "Thread",
                        f"seam{j}_{h:02d}",
                        sweep(line, 0.64, 5),
                        [(*p0, 5.13), (*p1, 5.13)],
                        radius=0.64,
                    )
        for j, s in enumerate([-1.0, 1.0]):
            sub = [[self.pattern(t, s * u) for u in (1.0, 0.925)] for t in T]
            panel("side" + str(j), "Wrap", sub, 4.45, 2.26)
            if not self.low:
                path = [self.point(*self.pattern(t, s * 0.96), 5.44) for t in T]
                self.slot(
                    "piping",
                    "Edge",
                    "piping" + str(j),
                    sweep(path, 0.87, 6),
                    [(*self.pattern(t, s * 0.96), 5.44) for t in [0, 1]],
                    radius=0.87,
                )

    def pin(self, key, z, a, d, r, mat="Bronze", dark=True):
        if dark and not self.low:
            self.stud(key + "foot", z, a, d - 0.44, r * 1.35, "Iron", 0.96)
        self.stud(key, z, a, d, r, mat, 1.8 if r < 3 else 2.5)

    def clasp(self, name, z, a, d, width):
        # A buckle has a rigid frame. Use a tangent plane measured over its span,
        # not the normal of a cylinder; the two arms have eccentric sections.
        from scipy.spatial.transform import Rotation

        p = np.array(self.point(z, a, d))
        step = degrees(10.0 / (self.r(z, a) + d))
        tangent = np.subtract(self.point(z, a + step, d), self.point(z, a - step, d))
        tangent /= np.linalg.norm(tangent)
        vertical = np.subtract(self.point(z + 10, a, d), self.point(z - 10, a, d))
        n = np.cross(tangent, vertical)
        n /= np.linalg.norm(n)
        up = np.cross(n, tangent)
        axes = np.column_stack([tangent, -n, up])
        x, y, yaw = Rotation.from_matrix(axes).as_euler("xyz", degrees=True)
        tf = spin(x=x) + spin(y=y) + spin(z=yaw) + shift(*p)
        h = width + 7.0
        w = 24.0
        outer = rows(rect(w, h, 3.8))
        inner = rows(rect(w - 5.8, h - 5.8, 2.1))
        ring = "extrude2d(" + outer + ",-0.002,0.002,holes=[" + inner + '],plane="xz")'
        if not self.low:
            ring += " | bevel(all,0.00042,1)"
        mat = "Bronze"
        self.slot(
            "buckle",
            mat,
            "ring" + name,
            ring + tf,
            [(z, a, d)],
            width=24.0,
            height=h,
            tangent=axes.round(6).tolist(),
        )
        # Cross pin and tongue. The pin sinks into the folded end of the belt.
        pin = loft([(j, circle(1.7, 1.7, 6 if self.low else 12)) for j in [-10.65, 10.65]])
        self.slot(
            "axle", "Iron", "axis" + name, pin + shift(-6.0, 1.62, 0) + tf, [(z, a, d)], length=21.3
        )
        tongue = box((19.0, 3.45, 3.15), (2.0, -1.08, 0), 0 if self.low else 0.52)
        self.slot("tongue", "Iron", "bar" + name, tongue + tf, [(z, a, d)], length=19.0)

    def belt(self, i, center, width):
        k = str(i)

        def belt_z(a):
            return center - (37.0 * self.scoop * smooth((a % 360 - 201.0) / 65.0) if i else 0.0)

        def base(a):
            # Rise at the leather tabs, fall across the open inner side.
            tangent = min(a, 360 - a)
            return 3.95 * (1 - smooth((tangent - 70.0) / 12.0))

        def strap(name, material, first, last, w, off, th, cut=0):
            n = max(3, math.ceil((last - first) / (11.0 if self.low else 5.5)))
            grid = []
            for a in steps(first, last, n):
                trim = (
                    cut * (1 - smooth(min((last - a) * self.r(center, a) * pi / 180 / cut, 1)))
                    if cut
                    else 0
                )
                h = belt_z(a)
                grid.append(
                    [
                        self.point(z, a, base(a) + off + th / 2)
                        for z in steps(h - w / 2 + trim, h + w / 2 - trim, 2 if not self.low else 1)
                    ]
                )
            self.slot(
                "strap" if name != "keeper" else "keeper",
                material,
                name + k,
                sheet(grid, th),
                [(belt_z(a), a, base(a) + off) for a in (first, last)],
                width=w,
                depth=th,
                arc=[first, last],
            )

        strap("belt", "Wrap", 58.8, 301.2, width, 0.0, 3.55)
        # Adjustment tail, a retaining loop and a separate frame with a pin.
        strap("tail", "Hide", 137, 202, width - 2.0, 2.85, 2.55, 4)
        strap("keeper", "Wrap", 149, 156, width + 4, 2.95, 4.55)
        self.clasp(k, center, 128, 5.25, width)
        for u, s in enumerate([1, -1]):
            self.pin(
                "lock" + k + str(u), belt_z(s * 64.0), s * (65.0 if i == 0 else 64.0), 7.22, 3.8
            )
        if not self.low:
            for j, a in enumerate((165, 177, 189)):
                self.stud("hole" + k + str(j), center, a, 5.17, 1.52, mat="Iron", h=0.48)

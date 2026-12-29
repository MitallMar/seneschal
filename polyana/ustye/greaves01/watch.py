"""One EQ14 cut. Both lateral axes point outwards. No actor-specific parameters."""

from math import cos, pi, radians, sin

import numpy as np
from base import RECIPE, directions, legs, require, save, sha
from equipment.common import FROZEN_SCULTA as SCULTA, SUFFIXES
from equipment.glb import Glb
from equipment.leather import Hide, sheet, steps
from equipment.mount import Mount
from equipment.parts import attach
from equipment.pipeline import sculta
from form import locked_line
from scipy.interpolate import CubicSpline, RectBivariateSpline
from sections import cut, radial, scan, smooth

A = RECIPE["armour"]


def profile(b, boots):
    pair = legs(b)
    z, c, hull = scan(pair)
    bare = radial(hull, c)
    used = hull.copy()
    if boots:
        v, f, *_ = Glb(boots).skin()
        normals = directions(np.arange(90) * 4)
        for leg, tris in zip(pair, np.array_split(f, 2)):
            q = leg.local(v)[tris]
            for i, h in enumerate(z):
                band = cut(q, h)
                if len(band):
                    used[i] = np.maximum(used[i], (band @ normals.T).max(0))
        # Bridge the boot roll without kinking the rigid steel. The measured
        # outer surface is absolute. No additional thickness for the lining.
    strap_radius = radial(used, c)
    if boots:
        # A horizontal strap has finite width. Sample both lips of a nearby
        # welt, even when the centreline itself clears it.
        reach = A["strap_width"] * 0.5 + 2.0
        strap_radius = np.array([strap_radius[abs(z - t) <= reach].max(0) for t in z])
    if boots:
        used = np.max(used[None, :, :] - 0.38 * np.abs(z[:, None, None] - z[None, :, None]), axis=1)
    # A cold-formed sheet spans the boot roll. A direct offset of the roll
    # gives an implausible transverse dent. Fit an outer arc to the support
    # lines on the front and sides. Leave the straps close to the calf.
    padded = smooth(used, 1.9, 1.7)
    lo, hi = np.searchsorted(z, [0.158 * pair[0].L, 0.91 * pair[0].L])
    major = padded.copy()
    for j in range(padded.shape[1]):
        samples = []
        for i in range(lo, hi + 1):
            while len(samples) > 1:
                a, bx = samples[-2:]
                if (padded[bx, j] - padded[a, j]) * (i - bx) > (padded[i, j] - padded[bx, j]) * (
                    bx - a
                ):
                    break
                samples.pop()
            samples.append(i)
        major[lo : hi + 1, j] = np.interp(z[lo : hi + 1], z[samples], padded[samples, j])
    t = np.abs((np.arange(90) * 4 + 180) % 360 - 180)
    blend = np.clip((125 - t) / 37, 0, 1)
    padded += blend * (major - padded)
    final = radial(smooth(padded, 3.8, 1.5), c)
    require(np.min(final - bare) > -0.01, "lost exterior")
    return {
        "unit": "mm",
        "length": pair[0].L,
        "centers": c.round(5).tolist(),
        "stations": z.tolist(),
        "radii": final.round(5).tolist(),
        "belt_radii": strap_radius.round(5).tolist(),
        "ease": A["ease"],
        "layer": 0,
        "protrusions": [],
        "boot": sha(boots) if boots else None,
        "max_lift_mm": round(float((final - bare).max()), 4),
    }


class Watch(Hide):
    def __init__(self, p, low):
        Mount.__init__(self, p, low)
        self.L = p["length"]
        self.center = CubicSpline(p["stations"], p["centers"])
        grid = np.asarray(p["radii"])
        n = grid.shape[1]
        self.field = RectBivariateSpline(
            p["stations"],
            np.arange(-6, n + 6) * 360 / n,
            np.pad(grid, ((0, 0), (6, 6)), mode="wrap"),
        )
        self.snug = RectBivariateSpline(
            p["stations"],
            np.arange(-6, n + 6) * 360 / n,
            np.pad(p["belt_radii"], ((0, 0), (6, 6)), mode="wrap"),
        )
        self.links = []
        z = np.linspace(A["front"][0] * self.L - 6, A["front"][1] * self.L + 2, 171)
        # Solve once per meridian. Keep the centreline straight in both
        # projections and fade the adjustment before the fastening tabs.
        center = self.center(z)
        self.midline = np.polyfit(z, center[:, 0], 1)
        self.fixed = {}
        self.form_z = z
        self.form_y = center[:, 1]

    def r(self, z, a):
        knee = 6.5 * max(0.0, min(1.0, (z / self.L - 0.755) / 0.15)) ** 1.6
        plate = float(self.field.ev(z, a % 360)) + knee + self.p["ease"]
        # Leather bends around the underlying surface after leaving the plate.
        blend = max(0.0, min(1.0, (abs((a + 180) % 360 - 180) - 81) / 24))
        snug = float(self.snug.ev(z, a % 360)) + A["strap_ease"]
        return (
            plate
            + (snug - plate) * blend * blend * (3 - 2 * blend)
            + (A["mesh_allowance"] if self.low else 0.0)
        )

    def xy(self, z, a, d):
        v = self.r(z, a) + d
        x, y = self.center(z)
        x += sin(radians(a)) * v
        y -= cos(radians(a)) * v
        angle = (a + 180) % 360 - 180
        rule = RECIPE["form"]
        if abs(angle) >= rule["fade_arc"]:
            return x, y
        if angle not in self.fixed:
            baseline = np.array([self.r(t, a) for t in self.form_z]) * cos(radians(a)) - self.form_y
            self.fixed[angle] = locked_line(self.form_z, baseline, rule["max_lean_deg"])
        q = np.clip(
            (rule["fade_arc"] - abs(angle)) / (rule["fade_arc"] - rule["full_arc"]), 0.0, 1.0
        )
        w = q * q * (3.0 - 2 * q)
        target = -np.polyval(self.fixed[angle], z) - cos(radians(a)) * d
        x += w * (np.polyval(self.midline, z) - self.center(z)[0])
        return x, y + w * (target - y)

    def ends(self, u):
        # Relief at the instep and behind the knee. Two clipped upper corners.
        v = abs(u)
        lo = self.L * (A["front"][0] + (A["side"][0] - A["front"][0]) * min(1, v / 0.72) ** 1.4)
        hi = self.L * (
            A["front"][1]
            + (A["side"][1] - A["front"][1]) * (0.36 * v + 0.64 * max(0, v - 0.66) / 0.34)
        )
        return lo + 10 * max(0, v - 0.85) / 0.15, hi

    def ridge(self, u):
        return A["rib"] * (0.36 * max(0, 1 - abs(u) / 0.51) + 0.64 * max(0, 1 - abs(u) / 0.205))

    def make(self):
        arc = A["arc"]
        us = [0, 0.034, 0.09, 0.156, 0.23, 0.32, 0.43, 0.54, 0.66, 0.76, 0.85, 0.925, 1]
        if self.low:
            us = [0, 0.034, 0.156, 0.32, 0.54, 0.66, 0.85, 1]
        us = [-u for u in us[1:][::-1]] + us
        depth = A["padding"] + A["shell"]

        def surface(k, m, name, domain, span, offset, th, n, crest=True):
            grid = []
            anchors = []
            for t in steps(0, 1, n):
                row = []
                for u in domain:
                    lo, hi = self.ends(u)
                    z = span(lo, hi, t, u)
                    d = offset + (self.ridge(u) if crest else 0.0)
                    row.append(self.point(z, u * arc, d))
                    if t in (0.0, 1.0) and u in (domain[0], domain[-1]):
                        anchors.append((z, u * arc, d))
                grid.append(row)
            self.slot(k, m, name, sheet(grid, th), anchors, depth=th)

        lerp = lambda a, b, t: a + t * (b - a)
        edge = lambda lo, hi, t, u: lerp(lo, hi, t)
        cut = lambda lo, hi, t, u: lerp(lo + 2, hi - 12, t)
        # One enclosed armour block. Padding and shell share the same fitted field.
        surface(
            "lining", "Hide", "backing", us, edge, 2.0, A["padding"] + 1.1, 14 if self.low else 29
        )
        surface(
            "plate",
            "Steel",
            "shield",
            us,
            cut,
            depth - A["shell"] * 0.5,
            A["shell"],
            15 if self.low else 30,
        )
        surface(
            "fold",
            "Cloth",
            "cuff",
            us,
            lambda l, h, t, u: h - A["top_roll"] * (1 - t),
            depth + 1.4,
            6.1,
            4,
        )
        surface("rim", "Iron", "crest", us, lambda l, h, t, u: h - 3.5 + 5 * t, depth + 1.7, 8.0, 1)
        surface("rim", "Edge", "base", us, lambda l, h, t, u: l + 7 * t, depth - 0.5, 5.0, 1)
        surface(
            "rim",
            "Bronze",
            "braid",
            us,
            lambda l, h, t, u: h - A["top_roll"] - 2 + t * 4,
            depth + 1.8,
            4.8,
            1,
        )
        # A long central arris terminating just short of the rolled edges.
        surface(
            "rib",
            "Edge",
            "keel",
            [-0.034, 0, 0.034],
            lambda l, h, t, u: lerp(l + 11, h - 40, t),
            depth + 0.25,
            2.4,
            11 if self.low else 22,
        )
        for s in (-1, 1):
            side = "in" if s < 0 else "out"
            surface(
                "rim",
                "Iron",
                side,
                [s * 0.943, s],
                lambda l, h, t, u: lerp(l + 4, h - 29, t),
                depth - 0.2,
                4.9,
                13 if self.low else 24,
            )
            # Faceted chevrons. The raised flutes and the central ridge catch different lights.
            if not self.low:
                domain = [s * u for u in (0.10, 0.19, 0.32, 0.43, 0.54, 0.66, 0.76, 0.84)]
                surface(
                    "inlay",
                    "Edge",
                    "brow" + side,
                    domain,
                    lambda l, h, t, u: h - 40 - 18 * max(0, 0.61 - abs(u)) / 0.61 + 4 * t,
                    depth,
                    2.4,
                    1,
                )
                surface(
                    "inlay",
                    "Bronze",
                    "slash" + side,
                    [s * u for u in (0.21, 0.28, 0.35, 0.42)],
                    lambda l, h, t, u: h - 70 + 20 * (abs(u) - 0.21) + 3.6 * t,
                    depth,
                    1.9,
                    1,
                )
            for i, t in enumerate([0.09, 0.9]):
                u = s * 0.86
                lo, hi = self.ends(u)
                z = lerp(lo, hi, t)
                if i:
                    z = min(z, hi - 46)
                attach(
                    self,
                    "pin@1",
                    side + str(i),
                    "Bronze",
                    {"z": z, "a": u * arc, "d": depth, "radius": 3.45, "height": 2.3},
                )
        # A continuous piece of leather crosses each opening. Seat the tabs on
        # the plate and drop the middle onto the exposed leg or boot.
        for i, k in enumerate(A["straps"]):
            z = k * self.L
            self.belt(i, z, A["strap_width"])
        return self.program()

    def belt(self, i, z, w):
        def height(a):
            f = max(0.0, min(1.0, (min(a, 360 - a) - A["arc"]) / 19))
            return 0.95 + 5.9 * (1 - f * f * (3 - 2 * f))

        key = str(i)
        grid = []
        for a in steps(65, 295, 26 if self.low else 52):
            grid.append(
                [self.point(t, a, height(a) + 2.05) for t in steps(z - w / 2, z + w / 2, 2)]
            )
        self.slot(
            "strap",
            "Wrap",
            "strap" + key,
            sheet(grid, 4.2),
            [(z, a, height(a)) for a in (65, 295)],
            width=w,
        )
        for j, a in enumerate((71, 289)):
            attach(
                self,
                "pin@1",
                "tab" + key + str(j),
                "Bronze",
                {"z": z, "a": a, "d": 10.4, "radius": 4.2, "height": 2.5},
            )
        angle = 127.0
        self.clasp(key, z, angle, 5.55, w)
        step = 15 * 180 / pi / self.r(z, angle)
        start = angle + step * 0.60
        attach(
            self,
            "strap@1",
            "tail" + key,
            "Hide",
            {
                "lo": z - w * 0.43,
                "hi": z + w * 0.43,
                "a": start,
                "b": start + step * 3.1,
                "d": 4.4,
                "th": 3.0,
                "cut": 3.0,
                "steps_z": 2,
            },
        )
        attach(
            self,
            "keeper@1",
            "loop" + key,
            "Iron",
            {
                "lo": z - w * 0.6,
                "hi": z + w * 0.6,
                "a": start + step * 0.73,
                "b": start + step * 1.14,
                "d": 6.8,
                "th": 3.2,
                "cut": 1.2,
                "steps_z": 2,
            },
        )
        if not self.low:
            for j in range(3):
                attach(
                    self,
                    "pin@1",
                    "eye" + key + str(j),
                    "Iron",
                    {
                        "z": z,
                        "a": start + step * (1.55 + 0.53 * j),
                        "d": 7.1,
                        "radius": 1.5,
                        "height": 0.55,
                    },
                )


def assemble(b, boot, out):
    out.mkdir(exist_ok=False, parents=True)
    p = profile(b, boot)
    recipe = {
        "slug": "watch",
        "name": RECIPE["name"],
        "profile": p,
        "design": RECIPE,
        "front_lines": {},
        "anchors_mm": {"ankle": [0, 0, 0], "knee": [0, 0, p["length"]]},
        "checks": {},
    }
    for suffix in SUFFIXES:
        m = Watch(p, bool(suffix))
        stats = sculta(m.make(), m.parts, out, "raw" + suffix, SCULTA)
        recipe["checks"]["raw" + suffix] = stats
        recipe["parts" + suffix] = m.book
        recipe["front_lines"]["raw" + suffix] = m.fixed[0.0].tolist()
    save(out / "recipe.json", recipe)
    return recipe

"""Convert a neutral last or a Rig01 scan to a reusable set of tailoring dimensions."""

from copy import deepcopy

import numpy as np
from base import CFG, DESIGN, norm, require, side, unit
from equipment.guides import section
from scipy.interpolate import PchipInterpolator


def slices(body, zs):
    tri = body.v[body.f]
    return [section(tri, z) for z in zs]


def cross(body, a, b, tag, owned):
    j = body.spec["joints"]
    start, end = (np.array(j[k + tag]) for k in (a, b))
    axis = unit(end - start)
    x = unit(np.cross(axis, [0.0, -1.0, 0.0]))
    local = (body.v - start) @ np.column_stack([x, np.cross(axis, x), axis])
    m = (np.isin(body.ids, [body.g.names[n + tag] for n in owned]) * body.weights).sum(1) > 0.25
    tri = local[body.f[m[body.f].all(1)]]
    return lambda t: section(tri, norm(end - start) * t)


def measure(body):
    j = body.spec["joints"]
    h = body.spec["height_mm"]
    d = {
        "height": h,
        "hips": j["hips"][2],
        "neck": j["neck"][2],
        "skull": j["skull"][2],
        "waist": 0.573 * h,
    }
    for key in ["hip", "knee", "heel", "shoulder", "elbow", "wrist"]:
        d[key] = np.mean([np.array(j[key + side(s)]) * [s, 1, 1] for s in (-1, 1)], 0).tolist()
    # Use the shared exterior of both sides. A width limit separates the arm from the ribs.
    base = DESIGN["base"]["torso"]
    z = np.array(base)[:, 0]
    q = slices(body, h * z)
    torso = []
    sh = d["shoulder"][0]
    for i, (z0, v) in enumerate(zip(z, q)):
        x = np.abs(v[:, 0])
        mask = x < sh * 1.14
        near = v[x < sh * 0.73]
        y0, y1 = near[:, 1].min(), near[:, 1].max()
        if z0 <= 0.67:
            sx = np.sort(x)
            gaps = np.where((np.diff(sx) > h * 0.016) & (sx[:-1] > sh * 0.50))[0]
            width = min(sh * 1.36, sx[gaps[0]] if len(gaps) else x[mask].max())
        elif z0 < 0.81:
            width = sh * np.interp(
                z0, [0.67, 0.72, 0.76, 0.79, 0.81], [0.96, 1.05, 1.09, 1.13, 1.09]
            )
        else:
            width = min(
                x.max(), sh * np.interp(z0, [0.81, 0.83, 0.85, 0.87], [1.14, 0.99, 0.80, 0.52])
            )
        torso.append([float(z0), float(width), float((y1 - y0) / 2), float((y1 + y0) / 2)])
    d["torso"] = torso
    # Above the brow and clear of projecting ears.
    q = slices(body, h * np.array([0.959, 0.967, 0.975]))
    v = np.concatenate(q)
    y0, y1 = np.min(v[:, 1]), np.max(v[:, 1])
    central = v[(v[:, 1] < j["skull"][1] + 7) & (v[:, 1] > j["skull"][1] - 36)]
    broad = float(np.quantile(abs(central[:, 0]), 0.99))
    d["head"] = [broad, float((y1 - y0) / 2), float((y1 + y0) / 2)]
    ears = body.v[(body.v[:, 2] > 0.90 * h) & (abs(body.v[:, 0]) > broad * 1.14)]
    d["ear_top"] = float(ears[:, 2].max()) if len(ears) else h * 0.945
    d["ear_arc"] = (
        float(np.degrees(np.median(np.arctan2(abs(ears[:, 0]), d["head"][2] - ears[:, 1]))))
        if len(ears)
        else 102.0
    )
    d["both"] = {}
    for tag in (".L", ".R"):
        scan = cross(body, "shoulder", "elbow", tag, ["UpperArm", "Elbow", "Forearm"])
        thigh = cross(body, "hip", "knee", tag, ["Thigh", "Shin"])
        for k, r in (
            ("bicep", scan(0.54)),
            ("arm", scan(1)),
            ("thigh", thigh(0.46)),
            ("knee_radius", thigh(0.94)),
        ):
            value = float(np.mean(np.ptp(r, axis=0)) / 2)
            d["both"].setdefault(tag, {})[k] = value
            d[k] = max(d.get(k, 0), value)
    return d


class Last:
    def __init__(self, body=None):
        d = deepcopy(DESIGN["base"]) if body is None else measure(body)
        self.d = d
        self.h = h = d["height"]
        self.sh, self.e, self.w = [np.array(d[k], float) for k in ("shoulder", "elbow", "wrist")]
        self.hip, self.knee, self.ankle = (
            np.array(d.get(k, f), float)
            for k, f in [("hip", [103, 10, 920]), ("knee", [120, 0, 490]), ("heel", [134, 27, 105])]
        )
        self.waist = d["waist"]
        self.neck = d["neck"]
        self.head = d["head"]
        self.skull = d["skull"]
        self.upper = d["bicep"]
        self.arm = d["arm"]
        self.wa = d["torso"][2][1]
        rows = np.array(d["torso"])
        self.curve = PchipInterpolator(rows[:, 0] * h, rows[:, 1:], axis=0)
        require(0.04 * h < self.wa < 0.18 * h and self.sh[0] > 0.065 * h, "invalid torso")
        self.pad = CFG["quilt_mm"]
        self.bulk = np.clip(self.sh[0] / 190, 0.77, 1.24)

    def cut(self, z):
        Z = np.clip(z, 0.47 * self.h, 0.87 * self.h)
        x, y, c = np.moveaxis(self.curve(Z), -1, 0)
        return x, y, c

    def torso(self, a, z, d=0):
        """Ellipse in the common section frame. Positive depth is outward."""
        a, z, d = np.broadcast_arrays(a, z, d)
        rx, ry, cy = self.cut(z)
        return np.stack([(rx + d) * np.sin(a), cy - (ry + d) * np.cos(a), z], axis=-1)

    def back(self, z):
        _, y, c = self.cut(z)
        return y + c

    def front(self, z):
        _, y, c = self.cut(z)
        return c - y

    def leg_radius(self, z):
        return np.interp(
            z / self.h,
            [0.12, 0.17, 0.215, 0.255, 0.29, 0.315, 0.35, 0.40, 0.44, 0.49, 0.53, 0.58],
            [
                self.d["knee_radius"] * 0.68,
                self.d["knee_radius"] * 0.87,
                self.d["knee_radius"] * 1.12,
                self.d["knee_radius"] * 0.95,
                self.d["knee_radius"],
                self.d["knee_radius"] * 1.02,
                self.d["thigh"] * 0.88,
                self.d["thigh"] * 0.99,
                self.d["thigh"] * 1.06,
                self.d["thigh"] * 1.025,
                self.d["thigh"] * 0.98,
                self.d["thigh"] * 0.8,
            ],
        )

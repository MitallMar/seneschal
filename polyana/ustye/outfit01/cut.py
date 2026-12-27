"""Local tailor's primitives. Z up, XY cross sections, millimetres. Independent of a body ID."""

from dataclasses import dataclass

import numpy as np
from base import norm, points, require, unit
from equipment.rig import parts

Z = np.array([0.0, 0.0, 1.0])
Y = np.array([0.0, 1.0, 0.0])
X = np.array([1.0, 0.0, 0.0])


@dataclass
class Panel:
    name: str
    mat: str
    v: np.ndarray
    f: np.ndarray
    uv: np.ndarray
    col: np.ndarray
    weights: object


def normals(v, f):
    """Average at a vertex. Encode a split explicitly for a hard design edge."""
    p = v[f]
    n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])
    result = np.zeros_like(v, dtype=float)
    for k in range(3):
        np.add.at(result, f[:, k], n)
    return unit(result)


def axes(z, x_hint=X):
    z = unit(np.array(z, dtype=float))
    x = unit(x_hint - z * (x_hint @ z))
    if norm(x) < 0.1:
        x = unit(Y - z * (Y @ z))
    return np.array([x, np.cross(z, x), z])


def around(a):
    return np.stack((np.sin(a), -np.cos(a), np.zeros_like(a)), axis=-1)


class Cut:
    def __init__(self, low, hardware):
        self.low = low
        self.book = {}
        self.hardware = list(parts(hardware))
        self.group = "unassigned"
        self.owner = "Chest"
        self.seq = 0

    def start(self, group, owner):
        self.group = group
        self.owner = owner
        self.book.setdefault(group, [])

    def n(self, detailed, far):
        return far if self.low else detailed

    def add(self, name, mat, v, f, uv=None, shade=1.0, owner=None, flip=False):
        self.seq += 1
        v = np.asarray(v, dtype=float).reshape(-1, 3)
        f = np.asarray(f, dtype=np.int32).reshape(-1, 3)
        if flip:
            f = f[:, ::-1]
        if uv is None:
            uv = (v[:, [0, 2]] + v[:, 1, None] * [0.58, 0.22]) / 200
        sh = np.asarray(shade, dtype=float)
        if sh.size == len(v):
            sh = sh.reshape(-1, 1)
        color = np.broadcast_to(sh, (len(v), 3)).copy()
        uv = np.asarray(uv, dtype=float).reshape(-1, 2)
        require(
            len(v) == len(uv)
            and len(f)
            and f.max() < len(v)
            and f.min() >= 0
            and np.isfinite(v).all(),
            name,
        )
        who = self.owner if owner is None else owner
        w = who(v) if callable(who) else who
        obj = Panel(name, mat, v, f, uv, color, w)
        self.book[self.group].append(obj)
        return obj

    def grid(self, name, mat, p, uv=None, shade=1.0, owner=None, flip=False):
        rows, cols, _ = p.shape
        if np.ndim(shade) == 2:
            shade = np.broadcast_to(shade, (rows, cols))
        ids = np.arange(rows * cols).reshape(rows, cols)[:-1, :-1].ravel()
        faces = np.array(
            [
                np.stack([ids, ids + 1, ids + cols + 1], axis=1),
                np.stack([ids + cols + 1, ids + cols, ids], axis=1),
            ]
        ).reshape(-1, 3)
        return self.add(name, mat, p, faces, uv, shade, owner, flip)

    def tube(self, name, mat, line, radius, count=None, owner=None, shade=1.0, cap=True):
        p = np.array(line, dtype=float)
        count = count or self.n(8, 5)
        closed = norm(p[0] - p[-1]) < 1e-5
        t = np.gradient(p, axis=0)
        if closed:
            t[0] = t[-1] = p[1] - p[-2]
        t = unit(t)
        hint = np.eye(3)[np.argmin(abs(t[0]))]
        x = []
        for axis in t:
            hint = unit(hint - axis * (axis @ hint))
            x.append(hint)
        x = np.array(x)
        if closed:
            twist = np.arctan2(np.cross(x[-1], x[0]) @ t[0], x[-1] @ x[0])
            d = np.linspace(0, twist, len(x))[:, None]
            x = np.cos(d) * x + np.sin(d) * np.cross(t, x)
        y = np.cross(t, x)
        angles = np.arange(count + 1) * (np.pi * 2 / count)
        r = np.broadcast_to(radius, (len(p),))
        v = (
            p[:, None, :]
            + (
                x[:, None, :] * np.cos(angles)[None, :, None]
                + y[:, None, :] * np.sin(angles)[None, :, None]
            )
            * r[:, None, None]
        )
        lengths = np.r_[0, np.cumsum(norm(np.diff(p, axis=0)))]
        uv = np.stack(np.meshgrid(angles * r.mean() / 160, lengths / 160), axis=-1)
        item = self.grid(name, mat, v, uv, shade, owner)
        if not closed and cap:
            tri = np.array([[0, i + 1, i] for i in range(1, count - 1)])
            item.f = np.concatenate([item.f, tri, tri[:, ::-1] + (len(p) - 1) * (count + 1)])
        return item

    def stud(self, name, mat, center, normal, r=6, depth=None, count=None, owner=None):
        """A low domed rivet with a slightly raised rim."""
        depth = r * 0.7 if depth is None else depth
        count = count or self.n(10, 6)
        profile = (
            [(-0.3, 1), (0.38, 1), (0.88, 0.68), (1, 0.28)]
            if not self.low
            else [(-0.4, 1), (0.91, 0.67)]
        )
        frame = axes(normal)
        a = np.arange(count) * 2 * np.pi / count
        v = np.vstack([(around(a) * r * b + Z * d * depth) @ frame + center for d, b in profile])
        f = []
        for j in range(len(profile) - 1):
            for i in range(count):
                x = j * count + i
                y = j * count + (i + 1) % count
                f.extend([(x, y, y + count), (y + count, x + count, x)])
        for k in range(1, count - 1):
            f.append((0, k + 1, k))
            i = len(v) - count
            f.append((i, i + k, i + k + 1))
        return self.add(name, mat, v, f, owner=owner)

    def bar(self, name, mat, center, frame, dims, owner=None, bevel=2):
        """Chamfered short block. Local axes are rows."""
        x, y, z = np.array(dims, dtype=float) / 2
        e = min(bevel, x * 0.4, y * 0.4, z * 0.4)
        angles = [[-1, -1], [1, -1], [1, 1], [-1, 1]]
        points = []
        for level, w in [(-z, e), (-z + e, 0), (z - e, 0), (z, e)]:
            for a, b in angles:
                points.append([a * (x - w), b * (y - w), level])
        f = []
        for j in range(3):
            for k in range(4):
                a = j * 4 + k
                b = j * 4 + (k + 1) % 4
                f.extend([(a, b, b + 4), (a, b + 4, a + 4)])
        f.extend([(0, 2, 1), (2, 0, 3), (12, 13, 14), (14, 15, 12)])
        return self.add(
            name,
            mat,
            np.array(points) @ frame + center,
            f,
            owner=owner,
            flip=np.linalg.det(frame) < 0,
        )

    def band(self, name, mat, outward, thickness=3, *, owner=None, uv=None, shade=1, flip=False):
        """Give a panel a return on all open sides, separated normals on each face."""
        s = self.grid(name, mat, outward, uv, shade, owner, flip)
        if thickness <= 0:
            return s
        n = normals(s.v, s.f).reshape(outward.shape)
        full = (
            norm(outward[0, 0] - outward[0, -1]) < 1e-4
            and norm(outward[-1, 0] - outward[-1, -1]) < 1e-4
        )
        if full:
            n[:, 0] = n[:, -1] = unit(n[:, 0] + n[:, -1])
        inside = outward - n * thickness
        self.grid(name + "_lining", mat, inside, uv, 0.48, owner, not flip)
        boundaries = [outward[0], outward[-1, ::-1]]
        borders = [inside[0], inside[-1, ::-1]]
        if not full:
            boundaries.extend([outward[::-1, 0], outward[:, -1]])
            borders.extend([inside[::-1, 0], inside[:, -1]])
        for i, (a, b) in enumerate(zip(boundaries, borders)):
            self.grid(
                name + "_edge" + str(i),
                mat,
                np.stack((a, b)),
                shade=0.82,
                owner=owner,
                flip=not flip,
            )
        return s

    def insignia(self, name, frame, scale=1, buckle=False, owner=None):
        for key, v, f in self.hardware:
            group, k = key.split("_", 1)
            if (k.startswith(("strut", "bar", "frame", "tongue"))) != buckle:
                continue
            self.add(
                name + "_" + k,
                group,
                points(frame, v * scale),
                f,
                owner=owner,
                flip=np.linalg.det(frame[:3, :3]) < 0,
            )

"""Offline cylindrical grasp in a calibrated palm frame, in millimetres and degrees.
Only a local piece of rope can be treated as a cylinder. No friction or load model.
"""

from dataclasses import dataclass

import numpy as np
from scipy.optimize import least_squares
from scipy.sparse import csr_matrix
from scipy.spatial import cKDTree
from scipy.spatial.transform import Rotation

from .common import require
from .glb import YUP

DIGITS = ("Thumb", "Index", "Middle", "Ring", "Pinky")
Z = np.array([0.0, 0.0, 1.0])


def unit(v):
    lengths = np.linalg.norm(v, axis=-1, keepdims=True)
    require(np.min(lengths) > 1e-8, "degenerate hand axis")
    return v / lengths


def frame(direction):
    """The long axis is Y. Keep the knuckle axis as the flexion hinge."""
    y = unit(direction)
    x = unit(np.cross(y, Z))
    return np.stack((x, y, np.cross(x, y)), axis=-1)


@dataclass
class Handle:
    stations: list
    aim: tuple = (0.0, -1.0, 0.0)
    offset: float = -0.125
    board: float | None = None

    def __post_init__(self):
        a = np.array(self.stations, dtype=float)
        require(
            a.ndim == 2
            and a.shape[1] == 3
            and len(a) >= 2
            and np.isfinite(a).all()
            and np.all(np.diff(a[:, 0]) > 0)
            and np.min(a[:, 1:]) > 0,
            "invalid axial sections",
        )
        require(
            len(self.aim) == 3
            and np.isfinite(self.aim).all()
            and np.linalg.norm(self.aim[:2]) > 0.01,
            "need a radial reference",
        )
        self.axis, self.rx, self.ry = a.T

    @classmethod
    def round(cls, diameter, length=400):
        r = diameter * 0.5
        return cls([[-length * 0.5, r, r], [length * 0.5, r, r]])

    def clearance(self, local):
        x, y, z = local.T
        a = np.interp(z, self.axis, self.rx)
        b = np.interp(z, self.axis, self.ry)
        # Conservative radial test in an elliptical section. Preserve the keep-out beyond the ends.
        return (np.hypot(x / a, y / b) - 1) * np.minimum(a, b)


class Palm:
    def __init__(self, body, side):
        require(side in (".R", ".L"), "invalid hand")
        self.side = side
        g = body.g
        self.g = g
        self.names = [d + str(i) + side for d in DIGITS for i in (1, 2, 3)]
        self.indices = np.array([g.names[k] for k in self.names])
        self.hand = g.names["Hand" + side]
        self.rest = r = g.pose()[0]
        self.zero = r[g.names["Middle1" + side], :3, 3]
        z = unit(r[g.names["Index1" + side], :3, 3] - r[g.names["Pinky1" + side], :3, 3])
        v = self.zero - r[self.hand, :3, 3]
        self.length = float(np.linalg.norm(v))
        y = unit(v - z * (z @ v))
        x = np.cross(z, y) * (-1 if side == ".L" else 1)
        self.axes = np.stack((x, y, z))
        self.sign = np.linalg.det(self.axes)
        self.origins = self.to_local(r[self.indices, :3, 3]).reshape(5, 3, 3)
        ends = self.to_local(np.array([body.spec["bones"][k]["tail"] for k in self.names])).reshape(
            5, 3, 3
        )
        dirs = ends - self.origins
        self.lengths = np.linalg.norm(dirs, axis=2)
        self.frames = frame(dirs)
        self._surface(body)

    def to_local(self, p):
        return (p - self.zero) @ self.axes.T

    def _surface(self, body):
        # Sparse linear operator from joint transforms to the actual skin. The cuff and forearm
        # are outside the cylindrical grip; a separate world-space test retains those surfaces.
        ids = body.ids
        w = body.weights
        local = self.to_local(body.v)
        owned = (np.isin(ids, [self.hand, *self.indices]) * w).sum(1)
        keep = (owned > 0.78) & (local[:, 1] > -self.length * 0.68)
        keep &= np.abs(local[:, 2]) < self.length * 1.1
        f = body.f[keep[body.f].all(1)]
        unique, faces = np.unique(f.ravel(), return_inverse=True)
        self.faces = faces.reshape(-1, 3)
        self.v = local[unique]
        self.bits = np.column_stack([self.v, np.ones(len(self.v))])
        self.groups = np.zeros(len(self.v), int)
        counts = np.zeros((len(self.v), 16))
        weights = w[unique]
        for j, k in enumerate(self.indices):
            counts[:, j] = ((ids[unique] == k) * weights).sum(1)
        counts[:, 15] = np.maximum(0.0, 1 - counts[:, :15].sum(1))
        self.segments = counts.argmax(1)
        self.groups = self.segments // 3
        self.tips = [np.flatnonzero(self.segments == i * 3 + 2) for i in range(5)]
        self.probes = [np.flatnonzero(self.groups == i) for i in range(6)]
        require(all(len(s) > 8 for s in self.probes), "insufficient digit samples")
        self.map = csr_matrix((counts[:, :, None] * self.bits[:, None, :]).reshape(len(self.v), 64))

    def pose(self, angles):
        # Angles are absolute phalanx headings in the palm plane. Constrain relative bends in solve().
        theta = np.radians(angles[:15]).reshape(5, 3)
        phi = np.radians(angles[15:]).reshape(5, 3)
        dirs = np.stack(
            [np.sin(theta) * np.cos(phi), np.cos(theta) * np.cos(phi), np.sin(phi)], axis=-1
        )
        R = frame(dirs) @ self.frames.swapaxes(-1, -2)
        v = self.lengths[..., None] * dirs
        centers = self.origins[:, :1] + np.concatenate(
            [np.zeros((5, 1, 3)), np.cumsum(v, axis=1)], 1
        )
        trans = centers[:, :3] - np.einsum("...ij,...j->...i", R, self.origins)
        skin = np.concatenate([R.swapaxes(-1, -2), trans[:, :, None, :]], axis=2).reshape(60, 3)
        verts = self.map @ np.vstack([skin, np.eye(4, 3)])
        return R, centers, verts

    def placement(self, pars, handle):
        x, y, u, v = pars[:4]
        z = unit(np.array([u / 100, v / 100, 1.0]))
        ex = unit(np.array(handle.aim) - z * (z @ handle.aim))
        ey = np.cross(z, ex) * self.sign
        return np.array([x, y, self.length * handle.offset]), np.array([ex, ey, z])

    def matrix(self, pars, handle):
        center, rot = self.placement(pars, handle)
        m = np.eye(4)
        m[:3, :3] = (rot @ self.axes).T
        m[:3, 3] = self.zero + center @ self.axes
        require(np.linalg.det(m[:3, :3]) > 0.999, "grip reflection")
        return m

    def engage(self, q, handle, t):
        """Close around the local axis. The first few mm correspond to seating the palm."""
        if handle.board is not None:
            # At a recessed handle the hand arrives edge-on, with the fingers already flexed.
            t = 0.69 + 0.31 * t
        pose = self.close(q, t)
        stop = 0.66 if np.array_equal(handle.rx, handle.ry) else 0.62
        k = np.clip((stop - t) / 0.255, 0, 1)
        pose[0] += self.length * 0.115 * k * k * (3 - 2 * k)
        return pose

    def local_rotations(self, pars):
        """Return bone-local glTF rotations. All measured segment lengths stay fixed."""
        R, _, _ = self.pose(pars[4:])
        transforms = self.axes.T @ R.reshape(-1, 3, 3) @ self.axes
        world = transforms @ self.rest[self.indices, :3, :3]
        parents = np.roll(world, 1, axis=0)
        parents[::3] = self.rest[self.hand, :3, :3]
        local = parents.swapaxes(1, 2) @ world
        q = Rotation.from_matrix(YUP.T @ local @ YUP).as_quat()
        return dict(zip(self.names, q))

    def distances(self, params, handle):
        center, axes = self.placement(params, handle)
        R, joints, verts = self.pose(params[4:])
        uvw = (verts - center) @ axes.T
        return handle.clearance(uvw), joints, uvw

    def close(self, q, t):
        """Start in an open C shape, seat the ulnar fingers, then close the thumb over the index."""
        require(0 <= t <= 1, "invalid grasp time")
        result = np.array(q, copy=True, dtype=float)

        def ease(a, b):
            s = np.clip((t - a) / (b - a), 0, 1)
            return s * s * (3 - 2 * s)

        start = np.array(
            [[84, 59, 38], [1, 14, 24], [4, 21, 32], [8, 24, 36], [12, 28, 40]], dtype=float
        )
        spread = np.array(
            [[11, -4, -12], [4, 0, 0], [1, 0, 0], [-3, 0, 0], [-10, -2, 0]], dtype=float
        )
        for k, onset in enumerate((0.39, 0.14, 0.10, 0.055, 0)):
            for j in range(3):
                w = ease(onset + 0.042 * j, (1 if k == 0 else 0.78 + 0.018 * j))
                i = k * 3 + j
                result[4 + i] = start[k, j] * (1 - w) + q[4 + i] * w
                result[19 + i] = spread[k, j] * (1 - w) + q[19 + i] * w
        return result

    def solve(self, handle, start=None, margin=1.6, max_steps=44, hinge=83):
        L = self.length
        target = np.array(
            [
                0.395 * L,
                -0.02 * L,
                4,
                -3,
                52,
                8,
                -21,
                37,
                123,
                170,
                37,
                123,
                170,
                37,
                122,
                168,
                32,
                109,
                147,
                4,
                -23,
                -34,
                3,
                -4,
                -1,
                0,
                -4,
                -1,
                -3,
                -2,
                -1,
                -7,
                0,
                2,
            ]
        )
        scale = np.array(
            [
                L * 0.06,
                L * 0.08,
                14,
                13,
                14,
                25,
                26,
                *([13, 15, 19] * 4),
                17,
                17,
                20,
                *([6, 9, 10] * 4),
            ]
        )
        lo = np.array(
            [
                0.17 * L,
                -0.35 * L,
                -38,
                -36,
                16,
                -46,
                -80,
                *([10, 60, 95] * 4),
                -32,
                -69,
                -69,
                *([-23, -34, -35] * 4),
            ]
        )
        hi = np.array(
            [
                0.85 * L,
                0.27 * L,
                38,
                36,
                94,
                72,
                48,
                *([75, 145, 196] * 4),
                56,
                48,
                42,
                *([31, 32, 31] * 4),
            ]
        )

        def residual(q):
            gaps, joints, local = self.distances(q, handle)
            near = np.array([np.partition(gaps[ix], 6)[:6] for ix in self.probes])
            # Enforce opposing contacts, not just an empty hole in the fist.
            zone = np.min(near, 1)
            pads = np.array([gaps[k].min() for k in self.tips])
            diff = np.diff(q[7:19].reshape(4, 3), axis=1)
            bend = (diff - np.clip(diff, [31, 10], [hinge, 66])) * 0.63
            thumb = joints[0, 1:]
            opposing = joints[1:, 1:].reshape(-1, 3)
            r = L * 0.267
            # Keep thumb pads out of the other digits and index away from middle finger.
            d = np.linalg.norm(thumb[:, None, :] - opposing, axis=2)
            avoid = np.minimum(d - r, 0) * 0.62
            lateral = np.diff(joints[1:, :, 2], axis=0)
            fan = np.maximum(lateral + 0.196 * L, 0) * 0.55
            contact = (
                cKDTree(local[np.concatenate(self.tips[1:3])]).query(local[self.tips[0]])[0].min()
            )
            board = (
                []
                if handle.board is None
                else [min(0.0, local[:, 1].min() + handle.board - 2) * 1.6]
            )
            return np.r_[
                (q - target) / scale,
                bend.ravel(),
                avoid.ravel(),
                fan.ravel(),
                board,
                (np.minimum(near - margin, 0) * 3.2).ravel(),
                (zone - margin - 0.25) * 1.45,
                (pads[1:] - margin - 1.6) * 0.56,
                (pads[0] - L * 0.137) * 0.18,
                (np.min(d) - r) * 0.24,
                (contact - 1.6) * 0.88,
            ]

        initial = target if start is None else np.clip(start, lo, hi)
        result = least_squares(
            residual, initial, bounds=(lo, hi), max_nfev=max_steps, ftol=1e-6, diff_step=1e-4
        )
        return result.x

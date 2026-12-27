"""Optional ClimbGear. Keep the saved Climb, leg motion, pelvis and supporting wrist targets."""

from copy import deepcopy

import numpy as np
from base import YUP, norm, points, ramp, require, unit
from bundle import quaternion
from scipy.ndimage import gaussian_filter1d
from scipy.optimize import least_squares
from scipy.spatial.transform import Rotation


def turn(a, b):
    a = unit(a)
    b = unit(b)
    return Rotation.from_quat([*np.cross(a, b), 1 + a @ b]).as_matrix()


def samples(cut, m):
    out = []
    for owner in ("Spine", "Ribs", "Chest"):
        v = np.vstack([q.v for q in cut.book["E39"] if q.weights == owner])
        mask = (v[:, 1] < 0) & (v[:, 2] < m.h * 0.79)
        verts = v[mask]
        ids = np.unique(np.round(verts / 36), axis=0, return_index=True)[1]
        out.append(verts[ids])
    return out


class Pose:
    def __init__(self, b, m, world, f, groups):
        self.b = b
        self.f = f
        self.W = world
        self.skin = world @ b.ibm
        name = b.g.names
        self.id = name

        def at(k):
            return world[name[k], :3, 3]

        self.a, self.b0, self.c0 = [at(k) for k in ("Spine", "Ribs", "Chest")]
        self.upper, self.elbow, self.wrist = [at(k + ".L") for k in ("UpperArm", "Forearm", "Hand")]
        self.chest = self.skin[name["Chest"], :3, :3]
        self.shoulder = self.upper - self.c0
        self.reach = norm(self.upper - self.elbow) + norm(self.wrist - self.elbow)
        self.points = [
            points(self.skin[name[k]], v) - center
            for k, center, v in zip(("Spine", "Ribs", "Chest"), (self.a, self.b0, self.c0), groups)
        ]
        self.thigh = np.array([at("Thigh.R"), at("Thigh.L")])
        self.legs = np.array([at("Shin.R"), at("Shin.L")]) - self.thigh
        self.length2 = np.sum(self.legs**2, axis=1)
        self.lock = ramp(f, 3, 9) * ramp(f, 25, 17)
        self.radius = m.d["thigh"]
        self.measure = m
        self.hip = at("Pelvis")
        self.axis = unit(self.skin[name["Pelvis"], :3, 2])

    def forward(self, q):
        # Cumulative deltas in world coordinates. Rotate each segment about its own head.
        A, B, C = Rotation.from_rotvec(q.reshape(3, 3)).as_matrix()
        b = self.a + A @ (self.b0 - self.a)
        c = b + B @ (self.c0 - self.b0)
        return (A, B, C), (self.a, b, c), c + C @ self.shoulder

    def residual(self, q, prior):
        R, centers, upper = self.forward(q)
        placed = np.vstack([p @ r.T + t for r, p, t in zip(R, self.points, centers)])
        length = norm(upper - self.wrist)
        # Preserve arm span at support and avoid a dislocated shoulder.
        cost = [
            max(0, length - self.reach + 2) * self.lock * 1.65,
            *(((upper - self.upper) * [0.024, 0.018, 0.026]) * self.lock),
        ]
        for idx in (0, 1):
            delta = placed - self.thigh[idx]
            t = np.clip((delta @ self.legs[idx]) / self.length2[idx], 0, 1)
            dist = norm(delta - t[:, None] * self.legs[idx])
            r = self.radius * (1.12 - 0.35 * ramp(t, 0.33, 1.0)) * ramp(t, -0.6, 0.24)
            loss = np.minimum(dist - r, 0)
            cost.extend([float(np.min(loss)) * 0.23, norm(loss) * 0.025])
        # Prevent compression of the lower lames through the pelvic belt.
        local = (placed - self.hip) @ self.axis
        cost.append(min(0, local.min() - (self.measure.waist - self.measure.hip[2] + 26)) * 0.044)
        qs = q.reshape(3, 3)
        return np.r_[cost, q * 5, np.diff(qs, axis=0).ravel() * 11, (q - prior) * 5]

    def targets(self, q):
        (A, B, C), _, sh = self.forward(q)
        idx = self.id
        W = self.W
        matrices = {
            idx[k]: r @ W[idx[k], :3, :3] for k, r in zip(("Spine", "Ribs", "Chest"), (A, B, C))
        }
        # Two-bone solve. Zero change at the ends. Preserve the observed wrist in support.
        upper, elbow, wrist = self.upper, self.elbow, self.wrist
        a = norm(elbow - upper)
        b = norm(wrist - elbow)
        target = self.lock * wrist + (1 - self.lock) * (sh + C @ (wrist - upper))
        L = np.clip(norm(target - sh), abs(a - b) + 0.02, a + b - 0.02)
        axis = unit(target - sh)
        d = (a * a + L * L - b * b) / (2 * L)
        old = unit(wrist - upper)
        pole = unit(elbow - upper - old * ((elbow - upper) @ old))
        guide = turn(old, axis) @ pole
        E = sh + d * axis + np.sqrt(max(0, a * a - d * d)) * guide
        W1 = sh + axis * L
        R1 = turn(elbow - upper, E - sh)
        R2 = turn(wrist - elbow, W1 - E)
        target_r = Rotation.from_rotvec(
            (1 - self.lock) * Rotation.from_matrix(C).as_rotvec()
        ).as_matrix()
        r1 = turn(C @ (elbow - upper), E - sh) @ C
        # The twist transitions to a direct, hand-preserving rotation as support increases.
        r2 = turn(C @ (wrist - elbow), W1 - E) @ C

        def twist(r, x):
            return (
                Rotation.from_rotvec(
                    self.lock * Rotation.from_matrix(x @ r.T).as_rotvec()
                ).as_matrix()
                @ r
            )

        ru, rf = twist(r1, R1), twist(r2, R2)
        for k, r in [("UpperArm.L", ru), ("Elbow.L", ru), ("Forearm.L", rf), ("Hand.L", target_r)]:
            j = idx[k]
            matrices[j] = r @ W[j, :3, :3]

        def absolute(i):
            if i in matrices:
                return matrices[i]
            if i not in self.b.g.parent:
                return W[i, :3, :3]
            par = self.b.g.parent[i]
            return absolute(par) @ np.linalg.inv(W[par, :3, :3]) @ W[i, :3, :3]

        return {
            k: YUP.T @ np.linalg.inv(absolute(self.b.g.parent[k])) @ v @ YUP
            for k, v in matrices.items()
        }

    def solve(self, prior):
        return least_squares(
            lambda x: self.residual(x, prior), prior, max_nfev=28, ftol=3e-5, bounds=(-0.92, 0.92)
        ).x


def correction(b, m, g, cut):
    times = np.arange(39)
    world = g.pose("Climb", times / 60)
    groups = samples(cut, m)
    states = [Pose(b, m, w, int(f), groups) for f, w in enumerate(world)]
    vals = []
    for p in states:
        vals.append(p.solve(vals[-1] if vals else np.zeros(9)))
    smooth = gaussian_filter1d(np.array(vals), 1.25, axis=0)
    vals = np.stack([p.solve(q) for p, q in zip(states, smooth)])
    smooth = gaussian_filter1d(vals, 0.8, axis=0)
    for k in range(9, 18):
        # A final projection fixes small residual reach errors after smoothing.
        p = states[k]
        v = smooth[k]
        for _ in range(3):

            def gap(u):
                return norm(p.forward(u)[2] - p.wrist) - p.reach + 1.5

            err = gap(v)
            if err <= 0:
                break
            jac = np.array([(gap(v + d) - err) / 0.00001 for d in np.eye(9) * 0.00001])
            v -= jac * (err / (jac @ jac))
    return smooth * ramp(times, 2, 6)[:, None] * ramp(times, 27, 19)[:, None]


def append_trial(package, b, m, values):
    g = package.rig
    world = g.pose("Climb", np.arange(39) / 60)
    take = deepcopy(g.clips["Climb"])
    take["name"] = "ClimbGear"
    rows = [Pose(b, m, w, i, []).targets(q) for i, (w, q) in enumerate(zip(world, values))]
    updated = set()
    for channel in take["channels"]:
        node = channel["target"]["node"]
        if channel["target"]["path"] == "rotation" and node in rows[0]:
            matrices = np.stack([r[node] for r in rows])
            q = quaternion(matrices)
            sm = take["samplers"][channel["sampler"]]
            require(len(g.arr(sm["input"])) == len(q), "unexpected clip fps")
            sm["output"] = package.acc(q)
            updated.add(node)
    require(updated == set(rows[0]), "missing correction channels")
    package.doc["animations"].append(take)

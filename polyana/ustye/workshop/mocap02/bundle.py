"""Sparse-in-time damped Gauss-Newton on measured landmarks.

Each bone carries an absolute rotation. Eight independent translations remain:
pelvis, 3 spine offsets and the four limb sockets. All other joints are welded.
Per-frame increments act on rotations from the left. No joint angle targets,
contact metadata, action names or reference poses.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import Rotation, arrayfile, digest, mv, norm, np, read, rig_at, rotation, save, tr, write
from motionfit import FLOAT, LEGS, ik, obs
from scipy.linalg import solveh_banded
from time import perf_counter

SIZE = 31 * 3 + 8 * 3


def cross_jac(v):
    # matrix taking omega to omega cross v
    x, y, z = np.moveaxis(v, -1, 0)
    zero = x * 0
    return np.stack([zero, z, -y, -z, zero, x, y, -x, zero], -1).reshape(v.shape + (3,))


def so3(v):
    return Rotation.from_rotvec(v.reshape(-1, 3)).as_matrix().reshape(v.shape + (3,))


def log3(R):
    return Rotation.from_matrix(R.reshape(-1, 3, 3)).as_rotvec().reshape(R.shape[:-1])


def angular_delta(D):
    return log3(D[1:] @ tr(D[:-1]))


def radius_limit(x, size):
    return x * np.minimum(1, size / np.maximum(norm(x), 1e-12))[..., None]


def rot_slice(j):
    return slice(3 * (j - 1), 3 * j)


class Model:
    def __init__(self, rig, G, P):
        self.rig = rig
        self.T = len(P)
        self.free = [rig.index(k) for k in FLOAT]
        self.P = P.copy()
        self.D = G @ tr(rig.G)
        self.refresh()

    def refresh(self):
        rig, P, D = self.rig, self.P, self.D
        J = np.zeros((len(P), 32, 3, SIZE))
        for j in range(1, 32):
            h = rig.parent[j]
            if j in self.free:
                J[:, j, :, rot_slice(32 + self.free.index(j))] = np.eye(3)
            else:
                arm = D[:, h] @ (rig.P[j] - rig.P[h])
                P[:, j] = P[:, h] + arm
                J[:, j] = J[:, h]
                J[:, j, :, rot_slice(h)] += cross_jac(arm)
        self.J = J

    def markers(self):
        j = self.rig.bone
        arm = mv(self.D[:, j], self.rig.offset)
        v = self.P[:, j] + arm
        J = self.J[:, j].copy()
        cross = cross_jac(arm)
        for k, bone in enumerate(j):
            J[:, k, :, rot_slice(bone)] += cross[:, k]
        return v, J

    def skin_jac(self):
        """Map [dtheta, dt] to differential of all 32 linear skin matrices (4 x 3)."""
        D = self.D
        mat = np.zeros((self.T, 32, 4, 3, SIZE))
        mat[:, :, 3] = self.J
        offset = mv(D, -self.rig.P)
        vec = np.concatenate([tr(D), offset[:, :, None]], axis=2)
        r = cross_jac(vec)
        for j in range(1, 32):
            mat[:, j, :, :, rot_slice(j)] += r[:, j]
        return mat.reshape(self.T, -1, SIZE)

    def update(self, step, alpha=1.0):
        x = step.reshape(self.T, -1, 3)
        self.P[:, self.free] += radius_limit(x[:, 31:], 0.085) * alpha
        self.D[:, 1:] = so3(radius_limit(x[:, :31], 0.38) * alpha) @ self.D[:, 1:]
        self.refresh()

    def state(self):
        return self.D @ self.rig.G, self.P.copy()


def directions(model):
    """Weak, yaw-relative twist convention. No mirrored cycle or imposed wrist opening."""
    P, D, rig = model.P, model.D, model.rig
    torso = P[:, 4] - P[:, 1]
    yaw = rotation("z", np.rad2deg(np.arctan2(-torso[:, 0], torso[:, 1])))
    ori = np.broadcast_to(yaw[:, None], D.shape).copy()
    for j in range(1, 32):
        base = yaw
        if j in (7, 8, 9):
            base = D[:, 6]
        if 20 <= j <= 23:
            base = D[:, 1]
        if j in (1, 2, 3, 10, 15):
            delta = P[:, j + 1] - P[:, j]
        else:
            delta = D[:, j] @ rig.links[j]
        if np.min(norm(delta)) > 1.0e-6:
            ori[:, j] = ik.oriented(rig.links[j], delta, base)
    return yaw, ori


class Equations:
    def __init__(self, model):
        self.model = model
        self.H = np.zeros((model.T, SIZE, SIZE))
        self.b = np.zeros((model.T, SIZE))

    def observe(self, J, residual, weight):
        # weight is inverse variance relative to a single confident detection
        n = self.model.T
        J = J.reshape(n, -1, SIZE)
        err = residual.reshape(n, -1)
        w = np.broadcast_to(weight, residual.shape).reshape(n, -1)
        jt = tr(J * w[..., None])
        self.H += jt @ J
        self.b += mv(jt, err)

    def landmarks(self, d, sigma, strength=1.0):
        X, J = self.model.markers()
        for v, (A, b) in enumerate(zip(d["A"], d["b"])):
            s = norm(A[0])
            r = (d["uv"][:, v] - b - X @ A.T) / s
            conf = d["conf"][:, v]
            weight = conf**2 / (1 + (norm(r) / sigma) ** 2)
            weight[:, 40:] *= 0.38
            self.observe((A / s) @ J, r, strength * weight[..., None])

    def regularize(self, strength=1.0):
        model = self.model
        P, D, J, rig = model.P, model.D, model.J, model.rig
        yaw, ori = directions(model)
        # Axial twist is unobservable on collinear points. Aim otherwise free axes
        # along each variable socket, and use a soft minimal-twist convention.
        penalty = np.full((31, 1), 0.019)
        penalty[np.array([1, 2, 3, 10, 15]) - 1] = 0.060
        penalty[np.array([4, 6, 14, 19, 27, 31]) - 1] = 0.009
        w = np.repeat(penalty**2 * strength, 3)
        idx = np.arange(93)
        self.H[:, idx, idx] += w
        self.b[:, :93] += log3(ori[:, 1:] @ tr(D[:, 1:])).reshape(model.T, -1) * w
        rows = []
        # Flexible spine and sliding shoulders/hips. The prior has a much wider
        # envelope than measurement precision and can be overridden by the film.
        for j in model.free[1:]:
            p = rig.parent[j]
            off = rig.P[j] - rig.P[p]
            if j in (2, 3):
                f = (rig.P[j, 1] - rig.P[1, 1]) / (rig.P[4, 1] - rig.P[1, 1])
                target = (1 - f) * P[:, 1] + f * P[:, 4]
                ref = rig.P[j] - (1 - f) * rig.P[1] - f * rig.P[4]
                r = target + yaw @ ref - P[:, j]
                jac = J[:, j] - (1 - f) * J[:, 1] - f * J[:, 4]
                wt = 0.21
            else:
                frame = D[:, 1] if j in (24, 28) else yaw
                q = frame @ off
                r = P[:, p] + q - P[:, j]
                jac = J[:, j] - J[:, p]
                if j in (24, 28):
                    jac[:, :, rot_slice(1)] -= cross_jac(q)
                wt = 0.29 if j in (24, 28) else 0.087
            rows.append((jac, r, wt))
        # Keep bend planes near, but not locked to, anatomical sides.
        for leg in LEGS:
            j, k, w, t = ik.chain_indices(rig, leg)
            for h in (k, w, t):
                normal = yaw[:, :, 0]
                delta = P[:, h] - P[:, j]
                r = (rig.P[h, 0] - rig.P[j, 0]) - (delta * normal).sum(-1)
                jac = np.einsum("ni,nij->nj", normal, J[:, h] - J[:, j])
                rows.append((jac[:, None], r[:, None], 0.13 if h == k else 0.085))
        self.observe(
            np.concatenate([row[0] for row in rows], 1),
            np.concatenate([row[1] for row in rows], 1),
            np.concatenate([np.full(len(row[1][0]), row[2] ** 2 * strength) for row in rows])[None],
        )

    def solve(self, damp=0.02, time_strength=1.0):
        # First-order angular velocities in the world frame. Time curvature of both
        # angular and linear velocities introduces only two extra diagonals per DOF.
        n, m = self.b.shape
        idx = np.arange(m)
        self.H[:, idx, idx] += np.r_[np.full(93, 0.14**2), np.ones(24)] * damp
        band = np.zeros((2 * m + 1, n, m))
        i, j = np.tril_indices(m)
        band[i - j, :, j] = self.H[:, i, j].T
        model = self.model
        vel = np.concatenate(
            [angular_delta(model.D[:, 1:]), np.diff(model.P[:, model.free], axis=0)], axis=1
        )
        acc = np.diff(vel, axis=0)
        scale = np.r_[np.full(31, 0.043), np.full(8, 0.46)]
        knee = np.r_[np.full(31, 0.25), np.full(8, 0.025)]
        w = time_strength * scale**2 / np.sqrt(1 + (norm(acc) / knee) ** 2)
        w = np.repeat(w, 3, axis=1)
        val = acc.reshape(n - 2, m)
        for i, wi in enumerate((1, -2, 1)):
            self.b[i : i + n - 2] -= wi * w * val
            for j, wj in enumerate((1, -2, 1)):
                if i >= j:
                    band[m * (i - j), j : j + n - 2] += wi * wj * w
        x = solveh_banded(band.reshape(2 * m + 1, -1), self.b.ravel(), lower=True, check_finite=False)
        return x.reshape(n, m)


def bundle(rig, d, G, P, steps=12):
    model = Model(rig, G, P)
    for i in range(steps):
        frac = max(0, 1 - i / (steps * 0.7))
        eq = Equations(model)
        eq.landmarks(d, 0.014 + 0.09 * frac**2)
        eq.regularize(1 + frac * 2)
        step = eq.solve(0.0008 + 0.027 * frac, 1)
        model.update(step, 0.90)
    return model.state()


def solve(base, bank, mode, tag):
    folder = base / bank
    rig = rig_at(base)
    src = folder / "obs" / mode / (tag + ".npz")
    sha = digest(src)
    d = obs.load(src, rig)
    dest = folder / "solve" / mode / tag
    init = arrayfile(dest / "kin.npz")
    assert str(init["obs"]) == sha
    t = perf_counter()
    G, P = bundle(rig, d, init["G"], init["P"])
    elapsed = perf_counter() - t
    save(dest / "joint.npz", G=G, P=P, obs=sha)
    write(dest / "joint.json", dict(seconds=elapsed))
    return elapsed


if __name__ == "__main__":
    base = Path(sys.argv[1])
    bank = sys.argv[2]
    for mode in sys.argv[3:] or obs.MODES:
        for tag in read(base / bank / "films.json"):
            print("JOINT_OK", mode, tag, round(solve(base, bank, mode, tag), 3), flush=True)

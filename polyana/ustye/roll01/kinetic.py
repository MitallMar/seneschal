"""Kinematic primitives. All positions are in metres, vectors in glTF axes, angles in degrees.
There are no clip, character or joint names in this module.
"""

import numpy as np
from scipy.interpolate import CubicSpline, PchipInterpolator
from scipy.ndimage import gaussian_filter1d
from scipy.sparse import csr_matrix
from scipy.spatial.transform import Rotation


def norm(v):
    return np.linalg.norm(v, axis=-1)


def unit(v):
    mag = norm(v)
    if np.any(mag < 1.0e-9):
        raise ValueError("degenerate direction")
    return v / mag[..., None]


def tr(a):
    return a.swapaxes(-1, -2)


def dot(a, b):
    return np.einsum("...i,...i->...", a, b)


def act(r, p):
    return np.einsum("...ij,...j->...i", r, p)


def mat(v):
    shape = np.shape(v)
    return (
        Rotation.from_rotvec(np.asarray(v).reshape(-1, 3), degrees=True)
        .as_matrix()
        .reshape(shape + (3,))
    )


def rv(r):
    shape = np.shape(r)
    return (
        Rotation.from_matrix(np.asarray(r).reshape(-1, 3, 3)).as_rotvec(degrees=True).reshape(shape[:-1])
    )


def spin(axis, deg):
    return mat(np.asarray(axis) * np.asarray(deg)[..., None])


def X(a):
    return spin((1.0, 0.0, 0.0), a)


def Y(a):
    return spin((0.0, 1.0, 0.0), a)


def Z(a):
    return spin((0.0, 0.0, 1.0), a)


def aim(a, b):
    v, w = unit(a), unit(b)
    cross = np.cross(v, w)
    q = np.concatenate((cross, (1 + dot(v, w))[..., None]), axis=-1)
    return Rotation.from_quat(unit(q).reshape(-1, 4)).as_matrix().reshape(q.shape[:-1] + (3, 3))


def mix(a, b, t):
    return a + (b - a) * t


def geodesic(a, b, t):
    return mat(rv(b @ tr(a)) * np.asarray(t)[..., None]) @ a


def fade(x, a, b):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * u * (10 + u * (-15 + 6 * u))


def track(t, keys, monotone=False):
    """Continuous angle winding is part of the command. Do not wrap at 180°."""
    k = np.array(keys, float)
    spline = (
        PchipInterpolator(k[:, 0], k[:, 1:])
        if monotone
        else CubicSpline(k[:, 0], k[:, 1:], bc_type="clamped")
    )
    return spline(np.clip(t, k[0, 0], k[-1, 0]))


def hinge(root, end, pole, a, b):
    """Analytic two-link solution. No stretching, even for an impossible request.
    A positive outer or inner residual means the caller must move another link.
    """
    r = end - root
    u = unit(r)
    d = norm(r)
    lo, hi = abs(a - b) + 1.0e-6, a + b - 1.0e-6
    direction = unit(pole - u * dot(u, pole)[..., None])
    h = np.clip(d, lo, hi)
    x = (a * a - b * b + h * h) / (2 * h)
    vertex = root + x[..., None] * u + np.sqrt(np.maximum(0, a * a - x * x))[..., None] * direction
    return vertex, root + h[..., None] * u, d - h


def three_link(root, end, pole, lengths, flex):
    """Solve a coplanar three-link chain for a requested distal bend.
    The pole sets the side of the proximal fold. The distal fold is opposed.
    Return feasibility residuals like hinge(), without scaling links.
    """
    a, b, c = lengths
    alpha = np.deg2rad(flex)
    l = np.sqrt(b * b + c * c + 2 * b * c * np.cos(alpha))
    axis = unit(end - root)
    side = unit(pole - axis * dot(axis, pole)[..., None])
    d = norm(end - root)
    length = np.clip(d, abs(a - l) + 1.0e-6, a + l - 1.0e-6)
    x = (a * a - l * l + length * length) / (2 * length)
    y = np.sqrt(np.maximum(0, a * a - x * x))
    joint = root + axis * x[..., None] + side * y[..., None]
    towards = axis * length[..., None] + root - joint
    normal = axis * y[..., None] + side * (length - x)[..., None]
    ankle = (
        joint
        + (towards * (b + c * np.cos(alpha))[..., None] - normal * (c * np.sin(alpha))[..., None])
        * (b / (l * l))[..., None]
    )
    return joint, ankle, root + axis * length[..., None], d - length


def smooth_peak(y, sigma, budget):
    """Smooth a sampled support envelope, then restore the unilateral inequality.
    Maximum separation at keys is bounded by 'budget'. No interpolation guarantee.
    """
    if sigma <= 0:
        return y
    z = gaussian_filter1d(y, sigma, axis=0, mode="nearest")
    return np.maximum(y, np.minimum(z + budget * 0.35, y + budget))


def smooth_bound(y, lo, hi, sigma=2.0, jerk=1.0):
    """Minimum squared motion curvature and jerk under per-sample limits."""
    from scipy.optimize import minimize

    # Short stencils, with exact finite-difference transpose for the gradient.
    def loss(x):
        d = x - y
        a = np.diff(x, 2)
        j = np.diff(a)
        value = d @ d + sigma**4 * (a @ a + jerk * (j @ j))
        a[:-1] -= jerk * j
        a[1:] += jerk * j
        grad = d.copy()
        grad[:-2] += sigma**4 * a
        grad[1:-1] -= 2 * sigma**4 * a
        grad[2:] += sigma**4 * a
        return 0.5 * value, grad

    result = minimize(
        loss,
        y.clip(lo, hi),
        jac=True,
        method="L-BFGS-B",
        bounds=list(zip(lo, hi)),
        options={"maxiter": 500, "gtol": 1.0e-7, "ftol": 1.0e-14},
    )
    if not result.success and result.nit >= 500:
        raise ValueError(f"trajectory solver {result.message}")
    return result.x


def advect(xyz, band, weights=None):
    """Fit one horizontal velocity to local material velocities near the floor.
    A new surface point may come into contact every instant. Never freeze a
    centroid of the moving contact patch as if it were a planted marker.
    """
    y = (xyz[1:, :, 1] + xyz[:-1, :, 1]) * 0.5
    k = np.exp(-(y - y.min(1, keepdims=True)) / band)
    if weights is not None:
        k *= weights
    k /= k.sum(1, keepdims=True)
    return np.stack([-np.einsum("ij,ij->i", np.diff(xyz[:, :, i], axis=0), k) for i in [0, 2]], axis=1)


class Skin:
    def __init__(self, vertices, indices, weights, bind):
        n = len(vertices)
        lane, part = np.where(weights > 0)
        bone = indices[lane, part]
        xyzw = np.column_stack([vertices, np.ones(n)])[lane]
        basis = weights[lane, part, None] * act(bind[bone], xyzw)
        self.basis = csr_matrix(
            (basis.ravel(), (lane.repeat(4), (bone[:, None] * 4 + np.arange(4)).ravel())),
            shape=(n, len(bind) * 4),
        )
        self.mass_area = None

    def points(self, transforms, subset=None, axes=slice(0, 3)):
        basis = self.basis if subset is None else self.basis[subset]
        m = transforms[..., axes, :]
        s = m.shape
        y = basis @ m.swapaxes(-2, -3).reshape(-1, s[-3] * 4).T
        return y.T.reshape(*s[:-3], s[-2], -1).swapaxes(-2, -1)


def contact_pitch(xyz, front, rear, steps=12, bound=25.0):
    """Find a common tangent to two groups by rotating around world X.
    Assumes the front lies at more negative Z. Return the residual explicitly.
    """

    def height(ids, k):
        return np.min(xyz[:, ids, 1] - xyz[:, ids, 2] * k[:, None], axis=1)

    lo = np.full(len(xyz), -np.tan(np.deg2rad(bound)))
    hi = -lo
    for _ in range(steps):
        k = (lo + hi) * 0.5
        below = height(front, k) < height(rear, k)
        lo, hi = np.where(below, k, lo), np.where(below, hi, k)
    k = (lo + hi) * 0.5
    return np.rad2deg(np.arctan(k)), (height(front, k) - height(rear, k)) / np.sqrt(1 + k * k)


def centre(p, d, weights, local):
    """Mass sites in joint space, evaluated in the *current* pose."""
    centres = p + act(d, local)
    return np.einsum("...ij,i->...j", centres, weights / weights.sum())


def transforms(p, d, neutral):
    result = np.empty(p.shape[:-1] + (3, 4))
    result[..., :3] = d @ neutral[..., :3, :3]
    result[..., 3] = p
    return result

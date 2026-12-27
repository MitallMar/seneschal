"""Reflect frames, polar vectors and rotations independently of any skeleton."""

import numpy as np

from .common import numeric, require


def plane(normal, distance_mm=0):
    """Homogeneous reflection about dot(unit_normal, point) = distance_mm."""
    n = np.asarray(normal, dtype=float)
    require(
        n.shape == (3,) and np.isfinite(n).all() and np.linalg.norm(n) > 1e-9,
        "invalid mirror normal",
    )
    n = n / np.linalg.norm(n)
    out = np.eye(4)
    out[:3, :3] -= 2 * np.outer(n, n)
    out[:3, 3] = 2 * numeric(distance_mm, "plane distance", -1e6, 1e6) * n
    return out


def _basis(a, sign, tol=1e-7):
    m = np.asarray(a, dtype=float)
    require(m.shape == (3, 3) and np.isfinite(m).all(), "invalid basis")
    u, scales, v = np.linalg.svd(m)
    require(
        max(abs(scales - 1)) < tol and np.linalg.det(u @ v) * sign > 0,
        "scale, shear or wrong handedness",
    )
    return u @ v


def _frame(x):
    m = np.asarray(x, dtype=float)
    require(
        m.shape == (4, 4)
        and np.isfinite(m).all()
        and np.allclose(m[3], [0, 0, 0, 1], atol=1e-9, rtol=0),
        "invalid affine frame",
    )
    return m


def _reflection(x):
    m = _frame(x)
    _basis(m[:3, :3], -1)
    require(
        np.max(abs(m @ m - np.eye(4))) < 1e-7 and abs(m.trace() - 2) < 1e-7,
        "expected one plane reflection",
    )
    return m


def reflect_mount(
    reflection, source, partner=None, *, tolerance_mm=0.01, axis_tol=0.001
):
    """Mount handedness flips. Bone rotation matrices must remain proper instead."""
    s = _reflection(reflection)
    a = _frame(source)
    _basis(a[:3, :3], np.sign(np.linalg.det(a[:3, :3])), 0.001)
    result = s @ a
    if partner is not None:
        delta = result - _frame(partner)
        require(
            np.linalg.norm(delta[:3, 3])
            <= numeric(tolerance_mm, "head tolerance", 0, 1e4)
            and np.max(abs(delta[:3, :3]))
            <= numeric(axis_tol, "axis tolerance", 0, 0.1),
            "asymmetric mounts",
        )
    return result


def vector(local, xyz, *, axial=False):
    """Translation or direction is polar. A rotation axis is axial."""
    m = _basis(local, -1)
    v = np.asarray(xyz, dtype=float)
    require(v.shape == (3,) and np.isfinite(v).all(), "invalid vector")
    return (-m if axial else m) @ v


def rotation(local, delta):
    m = _basis(local, -1)
    return m @ _basis(delta, 1) @ m.T


def calibrate(
    rest, parents, pairs, reflection, *, tolerance_mm, expected=None, axis_tol=0.001
):
    """Return left -> right local maps after checking the parent chain and origins."""
    s = _reflection(reflection)
    numeric(tolerance_mm, "head tolerance", 0, 1e4)
    numeric(axis_tol, "axis tolerance", 0, 0.1)
    require(
        pairs and len(set(pairs) | set(pairs.values())) == 2 * len(pairs),
        "need unique disjoint bone pairs",
    )
    result = {}
    for i, j in pairs.items():
        parent = parents.get(i)
        require(pairs.get(parent, parent) == parents.get(j), "non-mirror parent")
        a, b = _frame(rest[i]), _frame(rest[j])
        left, right = (_basis(m[:3, :3], 1, 0.001) for m in (a, b))
        error = float(np.linalg.norm((s @ a - b)[:3, 3]))
        require(error <= tolerance_mm, f"asymmetric bone origins {i}, {j}: {error} mm")
        local = right.T @ s[:3, :3] @ left
        if expected is not None:
            require(
                np.max(abs(local - _basis(expected, -1))) <= axis_tol,
                "recalibrate axes",
            )
        result[i] = {"partner": j, "head_mm": error, "local": local.tolist()}
    return result

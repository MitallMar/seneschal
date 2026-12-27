"""Straight guides and section measurements in a part's local millimetre frame."""

import numpy as np

from .common import numeric, require


def stations(z, minimum=3):
    t = np.asarray(z, dtype=float)
    require(
        t.ndim == 1
        and len(t) >= minimum
        and np.isfinite(t).all()
        and np.all(np.diff(t) > 0),
        "need finite, increasing stations",
    )
    return t


def locked_line(z, minimum, half_angle):
    """Fit direction, cap lean, translate outward to clear every sampled support."""
    t = stations(z)
    v = np.asarray(minimum, dtype=float)
    require(t.shape == v.shape and np.isfinite(v).all(), "invalid guide supports")
    numeric(half_angle, "lean", 0, 89)
    x = t - t.mean()
    slope = (x @ (v - v.mean())) / (x @ x)
    tangent = np.tan(np.deg2rad(half_angle))
    slope = float(np.clip(slope, -tangent, tangent))
    return np.array([slope, np.max(v - slope * t)])


def blend_guide(offset, full, fade):
    """Unit weight on the rigid spine, smooth falloff towards the sides."""
    numeric(full, "full", 0, 180)
    numeric(fade, "fade", 0, 180)
    require(fade > full and np.isfinite(offset).all(), "invalid transition")
    q = np.clip((fade - np.abs(offset)) / (fade - full), 0.0, 1.0)
    return q * q * (3 - 2 * q)


def band_envelope(z, radii, width, margin=0):
    """For straps, include both lips and any fold inside the sampled width."""
    t = stations(z)
    a = np.asarray(radii, dtype=float)
    require(
        a.ndim == 2
        and len(a) == len(t)
        and a.shape[1]
        and np.isfinite(a).all()
        and (a > 0).all(),
        "invalid radii",
    )
    reach = numeric(width, "band width", 1e-6, 1e5) * 0.5 + numeric(
        margin, "margin", 0, 1e5
    )
    return np.stack([a[abs(t - s) <= reach].max(0) for s in t])


def section(triangles, z):
    """Intersect edges with a half-open local Z plane, including sparse triangles."""
    tri = triangles[(triangles[:, :, 2].min(1) <= z) & (triangles[:, :, 2].max(1) > z)]
    a = tri.reshape(-1, 3)
    b = tri[:, [1, 2, 0]].reshape(-1, 3)
    mask = (a[:, 2] <= z) != (b[:, 2] <= z)
    a, b = a[mask], b[mask]
    require(len(a) >= 2, f"missing section at {z:.5f} mm")
    return (
        a[:, :2]
        + (b[:, :2] - a[:, :2]) * ((z - a[:, 2]) / (b[:, 2] - a[:, 2]))[:, None]
    )


def supports(triangles, z, count=90):
    """Cross-section support in evenly spaced directions, beginning at local -Y."""
    t = stations(z)
    numeric(count, "directions", 3, 4096, integer=True)
    tri = np.asarray(triangles, dtype=float)
    require(
        tri.ndim == 3 and tri.shape[1:] == (3, 3) and np.isfinite(tri).all(),
        "invalid triangles",
    )
    a = np.arange(count) * (2 * np.pi / count)
    normal = np.stack((np.sin(a), -np.cos(a)))
    rows = []
    for level in t:
        contour = section(tri, level)
        require(len(contour) >= 6, "undersampled surface")
        rows.append((contour @ normal).max(axis=0))
    return np.array(rows)


def bow(z, xy):
    """Residual to the fitted 3D line at the same stations, in both projections."""
    t = stations(z)
    p = np.asarray(xy, dtype=float)
    require(p.shape == (len(t), 2) and np.isfinite(p).all(), "invalid edge")
    x = np.column_stack([t, np.ones(len(t))])
    line = np.linalg.lstsq(x, p, rcond=None)[0]
    residual = p - x @ line
    error = np.linalg.norm(residual, axis=1)
    return {
        "max_mm": float(error.max()),
        "worst_z_mm": float(t[error.argmax()]),
        "side_peak_to_peak_mm": float(np.ptp(residual[:, 1])),
        "lean_deg": float(np.degrees(np.arctan(line[0, 1]))),
        "cross_lean_deg": float(np.degrees(np.arctan(line[0, 0]))),
        "line_xy": line.tolist(),
    }


def check_edge(
    triangles,
    z,
    *,
    tolerance_mm,
    max_lean_deg,
    direction=(0, -1),
    max_cross_lean_deg=None,
):
    """Check the actual exported edge. Z along guide, direction in the XY plane."""
    t = stations(z)
    tri = np.asarray(triangles, dtype=float)
    v = np.asarray(direction, dtype=float)
    require(
        tri.ndim == 3 and tri.shape[1:] == (3, 3) and np.isfinite(tri).all(),
        "need finite triangles",
    )
    require(
        v.shape == (2,) and np.isfinite(v).all() and np.linalg.norm(v) > 1e-9,
        "invalid edge direction",
    )
    v = v / np.linalg.norm(v)
    # With front = -Y the measurement frame coincides with the source frame.
    basis = np.array([[-v[1], v[0]], -v]).T
    edges = []
    for s in t:
        contour = section(tri, s) @ basis
        edges.append(contour[contour[:, 1].argmin()])
    data = bow(t, edges)
    numeric(tolerance_mm, "tolerance", 1e-9, 1e5)
    numeric(max_lean_deg, "max lean", 0, 90)
    require(
        data["max_mm"] < tolerance_mm and abs(data["lean_deg"]) <= max_lean_deg + 1e-10,
        f"straight guide outside tolerance: {data}",
    )
    if max_cross_lean_deg is not None:
        numeric(max_cross_lean_deg, "max cross lean", 0, 90)
        require(abs(data["cross_lean_deg"]) <= max_cross_lean_deg + 1e-10, "cross lean")
    return dict(data, samples=len(t), interval_mm=[float(t[0]), float(t[-1])])

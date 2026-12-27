"""Keep a straight generatrix while fitting measured supports, in millimetres."""

import numpy as np


def locked_line(z, minimum, half_angle):
    """The straight supporting line nearest the sampled profile in least squares.

    Positive ordinates point out. Limiting the slope preserves the design
    direction. Translate just far enough to clear every support sample.
    """
    t = np.asarray(z, dtype=float)
    v = np.asarray(minimum, dtype=float)
    if t.ndim != 1 or t.shape != v.shape or len(t) < 3 or not np.all(np.diff(t) > 0):
        raise ValueError("need matching ordered stations")
    if not (0 <= half_angle < 89 and np.isfinite(v).all() and np.isfinite(t).all()):
        raise ValueError("invalid straight-line constraint")
    slope = ((t - t.mean()) @ (v - v.mean())) / ((t - t.mean()) @ (t - t.mean()))
    tangent = np.tan(np.deg2rad(half_angle))
    slope = float(np.clip(slope, -tangent, tangent))
    intercept = float(np.max(v - slope * t))
    return np.array([slope, intercept])


def bow(z, xy):
    p = np.asarray(xy)
    x = np.column_stack([z, np.ones(len(z))])
    line = np.linalg.lstsq(x, p, rcond=None)[0]
    residual = p - x @ line
    return {
        "max_mm": float(np.linalg.norm(residual, axis=1).max()),
        "side_peak_to_peak_mm": float(np.ptp(residual[:, 1])),
        "lean_deg": float(np.degrees(np.arctan(line[0, 1]))),
    }

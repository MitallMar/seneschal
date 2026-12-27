"""Recover original part labels after export only when entire triangles agree."""

import itertools

import numpy as np
from scipy.spatial import cKDTree

from .common import numeric, require
from .rig import joined


def match_faces(source, exported, tolerance_mm):
    """Match triangles by centroid, verify all three vertices regardless of winding."""
    numeric(tolerance_mm, "mapping tolerance", 1e-9, 1)
    a, b = (np.asarray(t, dtype=float) for t in (source, exported))
    require(
        a.shape == b.shape
        and a.ndim == 3
        and a.shape[1:] == (3, 3)
        and len(a) > 0
        and np.isfinite(a).all()
        and np.isfinite(b).all(),
        "incompatible triangle sets",
    )
    dist, ix = cKDTree(a.mean(1)).query(b.mean(1), k=2)
    require(
        np.max(dist[:, 0]) <= tolerance_mm
        and np.min(dist[:, 1]) > tolerance_mm
        and len(np.unique(ix[:, 0])) == len(b),
        "missing or ambiguous face match",
    )
    order = ix[:, 0]
    ref = a[order]
    error = np.full(len(a), np.inf)
    for indices in itertools.permutations(range(3)):
        deviation = np.linalg.norm(ref[:, indices, :] - b, axis=2).max(1)
        error = np.minimum(error, deviation)
    require(error.max() <= tolerance_mm, "changed triangle despite matching centre")
    return order, float(error.max())


def part_labels(raw, exported, *, tolerance_mm):
    x, f, parts = joined(raw)
    y, g, _ = joined(exported)
    order, worst = match_faces(x[f], y[g], tolerance_mm)
    return parts[order], worst

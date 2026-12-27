"""Cut open garments at continuous planes, interpolating joint data at intersections."""

import numpy as np
from base import require


def clip(v, f, js, ws, normal, level):
    """Keep x.normal >= level. Reuse shared intersections; never retain an unused cap vertex."""
    dist = v @ normal - level
    mask = dist[f] >= 0
    full = f[mask.all(1)]
    partial = f[mask.any(1) & ~mask.all(1)]
    extra = []
    edges = {}
    points = []
    joints = []
    weights = []

    def intersect(a, b):
        if dist[a] == 0:
            return a
        if dist[b] == 0:
            return b
        key = (min(a, b), max(a, b))
        if key in edges:
            return edges[key]
        t = dist[a] / (dist[a] - dist[b])
        offset = len(v) + len(points)
        edges[key] = offset
        p = (1 - t) * v[a] + t * v[b]
        points.append(p)
        blend = np.bincount(
            np.r_[js[a], js[b]], weights=np.r_[ws[a] * (1 - t), ws[b] * t], minlength=4
        )
        top = blend.argsort()[-4:]
        joints.append(top)
        weights.append(blend[top] / blend[top].sum())
        return offset

    for tri in partial:
        row = []
        for a, b in zip(tri, np.roll(tri, -1)):
            if dist[a] >= 0:
                row.append(a)
            if (dist[a] < 0) != (dist[b] < 0):
                row.append(intersect(a, b))
        row = list(dict.fromkeys(row))
        for i in range(1, len(row) - 1):
            extra.append([row[0], row[i], row[i + 1]])
    require(len(extra) > 2, "cut missed its mesh")
    all_faces = np.vstack([full, extra])
    ids, faces = np.unique(all_faces.ravel(), return_inverse=True)
    return (
        np.vstack([v, points])[ids],
        faces.reshape(-1, 3),
        np.vstack([js, joints])[ids],
        np.vstack([ws, weights])[ids],
    )


def trim(v, f, js, ws, axis, minimum, maximum=None):
    v, f, js, ws = clip(v, f, js, ws, axis, minimum)
    if maximum is not None:
        v, f, js, ws = clip(v, f, js, ws, -axis, -maximum)
    require((v @ axis >= minimum - 0.0001).all(), "open hem")
    return v, f, js, ws

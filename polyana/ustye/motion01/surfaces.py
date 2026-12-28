"""Independent segment/triangle cross-check on the copied GLB, in rig mm."""

import sys
from pathlib import Path

import numpy as np


def pierce(s, t):
    # Test three open edges of s against the interior of t. Coplanar pairs are
    # intentionally inconclusive. An empty set alone cannot clear a BVH alarm.
    ok = np.zeros(len(t), dtype=bool)
    xyz = np.zeros((len(t), 3))
    a, b, c = t.transpose(1, 0, 2)
    u, v = b - a, c - a
    n = np.cross(u, v)
    for k in range(3):
        start = s[:, k]
        d = s[:, (k + 1) % 3] - start
        den = (n * d).sum(axis=1)
        good = abs(den) > 1e-10
        den = np.where(good, den, 1)
        r = ((a - start) * n).sum(axis=1) / den
        w = np.cross(start - a, d)
        p = -(w * v).sum(axis=1) / den
        q = (w * u).sum(axis=1) / den
        hit = good & (r > 0) & (r < 1) & (p > 0) & (q > 0) & ((p + q) < 1)
        xyz[hit] = start[hit] + d[hit] * r[hit, None]
        ok |= hit
    return ok, xyz


def crossings(A, B):
    lo, hi = A.min(1), A.max(1)
    left, right = B.min(1), B.max(1)
    candidates = np.flatnonzero(((lo <= right.max(0)) & (hi >= left.min(0))).all(1))
    found = []
    for i in candidates:
        jj = np.flatnonzero(((left <= hi[i]) & (right >= lo[i])).all(1))
        if not len(jj):
            continue
        s = np.broadcast_to(A[i], (len(jj), 3, 3))
        t = B[jj]
        x, p = pierce(s, t)
        y, q = pierce(t, s)
        for j in np.flatnonzero(x | y):
            point = p[j] if x[j] else q[j]
            found.append([int(i), int(j), *point.round(4).tolist()])
    return found


def inspect(folder, series):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "outfit01"))
    from reading import Actor

    rows = []
    for mesh in ("detail", "lod"):
        actor = Actor(folder / "room/orc_m" / (mesh + ".glb"))
        for clip in ("Climb", "ClimbGear"):
            for frame, skin in actor.frames(clip, times=[11.5, 12, 12.5]):
                belt = actor.items["EQ17"].triangles(skin)
                for side in ["L", "R"]:
                    sleeve = actor.items["E37." + side].triangles(skin)
                    hits = crossings(sleeve, belt)
                    expected = series[mesh]["E37." + side + "/EQ17"][clip][
                        round(frame * 2)
                    ]
                    rows.append(
                        {
                            "mesh": mesh,
                            "clip": clip,
                            "frame": frame,
                            "side": side,
                            "bvh": expected,
                            "strict": len(hits),
                            "points": hits,
                        }
                    )
    return rows

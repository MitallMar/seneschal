"""Intersect calibrated joint limits, blend support phases and audit contact trials."""

import numpy as np

from .common import keys, numeric, require


def _interval(pair):
    require(
        isinstance(pair, (list, tuple)) and len(pair) == 2,
        "expected [min, max] in degrees",
    )
    a, b = [numeric(v, "degrees", -360, 360) for v in pair]
    require(b > a, "empty motion range")
    return [a, b]


def envelope(body, equipment):
    """Same calibrated rest and axes. None = unknown, 'free' = no added stop.

    Each participating profile explicitly covers the requested axes. An omitted
    axis in an item is unknown. A known bound on such an axis is only provisional.
    """
    keys(body, ("frame", "ranges"))
    require(
        isinstance(body["frame"], str) and body["frame"].strip() and body["ranges"],
        "missing calibrated frame or axes",
    )
    bounds = {k: _interval(v) for k, v in body["ranges"].items()}
    unknown = {}
    for item, profile in equipment.items():
        keys(profile, ("frame", "ranges"))
        require(profile["frame"] == body["frame"], "different joint frame")
        ranges = profile["ranges"]
        require(
            isinstance(ranges, dict) and ranges.keys() <= bounds.keys(), "unknown axis"
        )
        for axis, (lo, hi) in bounds.items():
            value = ranges.get(axis)
            if value is None:
                unknown.setdefault(axis, []).append(item)
            elif value != "free":
                a, b = _interval(value)
                require(min(b, hi) > max(lo, a), "empty motion range " + axis)
                bounds[axis] = [max(a, lo), min(b, hi)]
    return {"frame": body["frame"], "ranges": bounds, "unknown": unknown}


def load_weight(frames, intervals, transition):
    """Closed contact intervals in source frames. Include partial frames."""
    t = np.asarray(frames, dtype=float)
    numeric(transition, "support transition", 1e-6, 1e6)
    require(t.size and np.isfinite(t).all() and (t >= 0).all(), "invalid frames")
    require(isinstance(intervals, list), "unknown support phase")
    weight = np.zeros_like(t)
    previous = -1
    for start, end in intervals:
        numeric(start, "contact start", 0, 1e8)
        numeric(end, "contact end", start, 1e8)
        require(start > previous, "unordered or overlapping support phases")
        previous = end
        u = np.clip(np.maximum(start - t, t - end) / transition, 0, 1)
        weight = np.maximum(weight, 1 - u * u * (3 - 2 * u))
    return weight


def phase_bounds(profile, free, loaded, weight):
    w = np.asarray(weight, dtype=float)
    require(
        w.size and np.isfinite(w).all() and (w >= 0).all() and (w <= 1).all(),
        "invalid load weight",
    )
    require(
        (free not in profile["unknown"] or np.all(w == 1))
        and (loaded not in profile["unknown"] or np.all(w == 0)),
        "unknown joint restriction",
    )
    a, b = (
        np.array(_interval(profile["ranges"][k]), dtype=float) for k in (free, loaded)
    )
    return a + (b - a) * w[..., None]


def softness(value, lo, hi, width=2.0):
    """C1 transition into a hard stop. Does not solve support or change the source."""
    numeric(width, "soft range", 1e-9, 360)
    v, lo, hi = np.broadcast_arrays(
        *(np.asarray(x, dtype=float) for x in (value, lo, hi))
    )
    require(
        v.size and np.isfinite([v, lo, hi]).all() and (hi > lo).all(),
        "invalid limits or angle",
    )
    width = np.minimum(width, (hi - lo) * 0.25)
    x = np.clip((v - lo + width) / (2 * width), 0, 1)
    y = np.clip((hi + width - v) / (2 * width), 0, 1)
    return np.where(
        v < lo + width,
        lo + width * x * x,
        np.where(v > hi - width, hi - width * y * y, v),
    )


def select_cap(trials, required):
    """Pick the least restrictive tested cap. Require all modes for a successful trial.

    A failed trial may stop early. Caller verifies mesh, clip, controls and sampling
    before supplying counts. Contacts at rest require a new fit, never an angle cap.
    """
    require(
        required and len(set(required)) == len(required),
        "missing or repeated contact test",
    )
    last = 361
    for row in trials:
        keys(row, ("cap", "rest_hits", "hits"))
        cap = numeric(row["cap"], "cap", 0, 360)
        require(cap < last, "expected decreasing caps")
        last = cap
        require(
            numeric(row["rest_hits"], "rest hits", 0, 1e9, integer=True) == 0,
            "contact at rest: adjust fit first",
        )
        hits = row["hits"]
        require(hits and hits.keys() <= set(required), "invalid contact trial")
        counts = [numeric(n, "hits", 0, 1e9, integer=True) for n in hits.values()]
        if not any(counts):
            require(hits.keys() == set(required), "incomplete contact trial")
            return cap
    raise ValueError("no tested cap clears all surfaces")

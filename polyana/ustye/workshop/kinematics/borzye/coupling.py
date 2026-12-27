"""Exact flexion bounds for a chain of three directions in space. Angles in degrees."""

from reach import leg_lengths, triangle, unit
from tracks import GAITS, LEGS, angle, norm, np, require


def acos(value):
    return np.degrees(np.arccos(np.clip(value, -1.0, 1.0)))


def angle_domain(D, a, b, c):
    """Proximal bend with distal bend free. Swap a,c to get the marginal distal bend."""
    require(a > 0 and b > 0 and c > 0 and np.all(D > 0), "positive lengths")
    low = np.maximum(abs(a - b), abs(D - c))
    high = np.minimum(a + b, D + c)
    return (
        low <= high + 1e-10,
        acos((high * high - a * a - b * b) / (2 * a * b)),
        acos((low * low - a * a - b * b) / (2 * a * b)),
    )


def conditioned(D, a, b, c, alpha):
    """Fix elbow alpha. Angle between b and c is the angle between generators of two cones."""
    rho = triangle(a, b, alpha)
    require(np.all(rho > 1e-9), "undefined intermediate direction")
    possible = (D <= rho + c + 1e-10) & (D >= abs(rho - c) - 1e-10)
    eta = acos((rho * rho + b * b - a * a) / (2 * rho * b))
    zeta = acos((D * D - rho * rho - c * c) / (2 * rho * c))
    return possible, abs(eta - zeta), 180 - abs(180 - eta - zeta)


def bounds(a, b, c, alpha, beta):
    """All endpoint distances given both flexions. Vary only the angle of the bend planes."""
    aa, bb = np.radians(alpha), np.radians(beta)
    longitudinal = b + a * np.cos(aa) + c * np.cos(bb)
    up, down = a * np.sin(aa), c * np.sin(bb)
    return np.hypot(longitudinal, up - down), np.hypot(longitudinal, up + down)


def violation(D, a, b, c, alpha, beta):
    low, high = bounds(a, b, c, alpha, beta)
    return np.maximum.reduce([low - D, D - high, np.zeros_like(D)]) * 1000


def factors(p, leg):
    x = p.chain(leg)
    v = np.diff(x, axis=1)
    D = norm(x[:, 3] - x[:, 0])
    a, b, c = leg_lengths(p.rig, leg)
    al, be = angle(v[:, 0], v[:, 1]), angle(v[:, 1], v[:, 2])
    _, lo, hi = angle_domain(D, c, b, a)
    ok, low, high = conditioned(D, a, b, c, al)
    return D, al, be, lo, hi, ok, low, high


def regular_rank(v):
    """Point skeleton, two tangent directions per fixed-length segment, fixed proximal pivot.
    Rank for: endpoint, endpoint + last direction, those + the position of the elbow.
    """
    r = unit(v)
    e = np.eye(3)[np.argmin(abs(r), axis=2)]
    u = unit(np.cross(r, e))
    z = np.cross(r, u)
    J = (np.stack([u, z], -1) * norm(v)[:, :, None, None]).transpose(0, 2, 1, 3).reshape(len(v), 3, 6)
    tail = J.copy()
    tail[:, :, :4] = 0.0
    elbow = J.copy()
    elbow[:, :, 2:] = 0.0
    angles = np.concatenate((J, tail, elbow), axis=1)
    return np.stack([np.linalg.matrix_rank(angles[:, :k], tol=1e-7) for k in (3, 6, 9)], axis=1)


def inspect(rig):
    raw = []
    worst = 0.0
    ranks = {}
    widths = []
    for c, p in rig.clips.items():
        for leg in LEGS:
            v = np.diff(p.chain(leg)[:, :4], axis=1)
            r = regular_rank(v)
            vals, counts = np.unique(r, axis=0, return_counts=True)
            for x, count in zip(vals, counts):
                k = "/".join(str(int(i)) for i in x)
                ranks[k] = ranks.get(k, 0) + int(count)
            a, b, l = leg_lengths(rig, leg)
            D, al, be, lo, hi, ok, low, high = factors(p, leg)
            error = float(violation(D, a, b, l, al, be).max())
            require(error < 0.01 and ok.all(), "coupled reach")
            worst = max(worst, error)
            widths.append(np.stack([hi - lo, high - low], 1))
            if c not in GAITS:
                continue
            # Deliberate negative control: every angle exists in the same clip and leg.
            # Remove the duplicate key, then pair the proximal bend with the opposite phase.
            D, al, be, lo, hi = [m[:-1] for m in (D, al, be, lo, hi)]
            wrong = np.roll(be, len(be) // 2)
            inside = (lo <= wrong) & (wrong <= hi)
            miss = violation(D, a, b, l, al, wrong)
            raw.append(
                {
                    "clip": c,
                    "leg": leg,
                    "count": len(D),
                    "independent": int(inside.sum()),
                    "missed": int(((miss > 5) & inside).sum()),
                    "failures": int((miss > 5).sum()),
                    "peak_mm": float(miss.max()),
                }
            )
    stats = {k: sum(r[k] for r in raw) for k in ("count", "independent", "missed", "failures")}
    total = np.vstack(widths)
    return {
        "control": stats,
        "raw": raw,
        "reach_error_mm": worst,
        "ranks": ranks,
        "median_width_deg": np.median(total, axis=0).tolist(),
    }


def stop_case(rig):
    p = rig.clips["stop"]
    i = 16
    leg = "FR"
    a, b, c = leg_lengths(rig, leg)
    D, al, be, lo, hi, ok, low, high = factors(p, leg)
    bad = 25.0
    wrong = violation(D[i], a, b, c, al[i], bad)
    require(ok[i] and lo[i] <= bad <= hi[i] and wrong > 1.0, "wrist negative control")
    return {
        "lengths_mm": (leg_lengths(rig, leg) * 1000).tolist(),
        "distance_mm": float(D[i] * 1000),
        "elbow": float(al[i]),
        "wrist": float(be[i]),
        "marginal": [float(lo[i]), float(hi[i])],
        "allowed": [float(low[i]), float(high[i])],
        "test": bad,
        "shortfall_mm": float(wrong),
    }

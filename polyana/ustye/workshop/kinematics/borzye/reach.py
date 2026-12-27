"""3D reach of one M2 leg. Hip/shoulder and base of the toes prescribed.
No claim of collision clearance, anatomical feasibility, load or comfort.
"""

from tracks import LEGS, angle, norm, np, require


def magnitude(a):
    return norm(a)[..., None]


def unit(a):
    d = magnitude(a)
    require(np.all(d > 1e-10), "zero length or undefined direction")
    return a / d


def dot(a, b):
    return np.sum(a * b, axis=-1)


def triangle(a, b, theta):
    """Distance between ends of the first two segments. Zero flexion is straight."""
    return np.sqrt(np.maximum(0.0, a * a + b * b + 2 * a * b * np.cos(np.radians(theta))))


def band(D, a, b, c, floor=0.0, ceiling=180.0):
    """Allowed cone around O->B for the vector W->B. Empty intervals are never clamped to valid."""
    require(
        a > 0 and b > 0 and c > 0 and np.all(D > 1e-9) and 0 <= floor <= ceiling <= 180, "chain parameters"
    )
    lo = triangle(a, b, ceiling)
    hi = triangle(a, b, floor)
    near = abs(D - c)
    far = D + c
    free = (near <= hi + 1e-10) & (far >= lo - 1e-10)

    def gamma(radius):
        return np.degrees(np.arccos(np.clip((D * D + c * c - radius * radius) / (2 * D * c), -1.0, 1.0)))

    return free, gamma(lo), gamma(hi), np.maximum(np.maximum(near - hi, lo - far), 0.0)


def leg_lengths(rig, leg):
    j = rig.ix
    bones = ("Arm", "Radius", "Carpus", "PawF") if leg[0] == "F" else ("Thigh", "Shin", "Tarsus", "PawH")
    points = rig.rest[[j[k + leg[1]] for k in bones]]
    return norm(np.diff(points, axis=0))


def solve(O, W, pole, a, b):
    """Choose one elbow/knee on the circle. Reject an impossible target before calling."""
    axis = unit(W - O)
    d = magnitude(W - O)
    require(np.all((d >= abs(a - b) - 1e-8) & (d <= a + b + 1e-8)), "two-link reach")
    h = (a * a - b * b + d * d) / (2 * d)
    axis2 = unit(pole - axis * dot(pole, axis)[:, None])
    return O + h * axis + axis2 * np.sqrt(np.maximum(0.0, a * a - h * h))


def example(p, leg, scale=1.0, floor=0.0, ceiling=180.0):
    O, K, W, B, _ = p.chain(leg).transpose(1, 0, 2)
    a0, b0, c = leg_lengths(p.rig, leg)
    a, b = a0 * scale, b0 * scale
    D = norm(B - O)
    gamma = angle(B - O, B - W)
    valid, lo, hi, miss = band(D, a, b, c, floor, ceiling)
    d = norm(W - O)
    upper = triangle(a, b, floor)
    lower = triangle(a, b, ceiling)
    excess = np.maximum(0.0, np.maximum(d - upper, lower - d))
    same = excess < 1e-5  # export tolerance of 0.01 mm
    locked = p.hold[:, LEGS.index(leg)]
    flex = angle(K - O, W - K)
    # Closest feasible angle in the original radial plane, with original elbow pole.
    keep = valid
    base = unit(B - O)
    h = unit(B - W)
    radial = h - dot(h, base)[:, None] * base
    # In a collinear case azimuth is arbitrary. Pick the best conditioned coordinate axis.
    bad = norm(radial) < 1e-9
    alt = np.eye(3)[np.argmin(abs(base[bad]), axis=1)]
    radial[bad] = alt - dot(alt, base[bad])[:, None] * base[bad]
    radial = unit(radial)
    goal = np.clip(gamma, lo, hi)
    co = np.cos(np.radians(goal))[:, None]
    si = np.sin(np.radians(goal))[:, None]
    candidate = B - c * (co * base + si * radial)
    ck = solve(O[keep], candidate[keep], (K - O)[keep], a, b)
    err = np.array(
        [0.0]
        + [
            float(np.max(abs(norm(x) - target)))
            for x, target in ((ck - O[keep], a), (ck - candidate[keep], b), ((B - candidate)[keep], c))
            if len(ck)
        ]
    )
    require(err.max() < 1e-7, "IK roundtrip")
    if len(ck):
        bend = angle(ck - O[keep], candidate[keep] - ck)
        require(bend.min() >= floor - 0.0001 and bend.max() <= ceiling + 0.0001, "bend domain")
    if scale == 1.0 and floor == 0.0 and ceiling == 180.0:
        require(valid.all() and same.all(), "unexpected reach problem")
        require(abs(norm(B - W) - c).max() < 1e-5, "heel length")
        require(norm(ck - K).max() < 0.0001, "wrong branch")
    return {
        "theta": flex,
        "gamma": gamma,
        "available": hi,
        "minimum": lo,
        "valid": valid,
        "same": same,
        "excess": excess * 1000,
        "missing": miss * 1000,
        "locked": locked,
        "spare": (upper - d) * 1000,
        "change": abs(goal - gamma),
        "joint_mm": norm(ck - K[keep]) * 1000,
        "self_error_mm": err.max() * 1000,
        "movement": norm(candidate - W) * 1000,
    }


def aggregate(records):
    a = {
        k: np.concatenate([r[k] for r in records])
        for k in (
            "theta",
            "gamma",
            "available",
            "valid",
            "same",
            "excess",
            "missing",
            "locked",
            "spare",
            "change",
        )
    }
    data = {}
    for tag, mask in (("all", np.ones(len(a["theta"]), bool)), ("stance", a["locked"])):
        good = mask & a["same"]
        fix = mask & ~a["same"] & a["valid"]
        bad = mask & ~a["valid"]
        require(good.sum() + fix.sum() + bad.sum() == mask.sum(), "ambiguous reach status")
        if not mask.any():
            continue
        data[tag] = {
            "total": int(mask.sum()),
            "valid": int(good.sum()),
            "recoverable": int(fix.sum()),
            "impossible": int(bad.sum()),
            "excess_mm": float(a["excess"][mask].max()),
            "deficit_mm": float(a["missing"][mask].max()),
            "spare_mm": float(a["spare"][mask].min()),
            "max_reorient_deg": float(a["change"][fix].max()) if fix.any() else 0.0,
        }
    return data


def stress(rig):
    result = {}
    for scale, floor in ((1.0, 0.0), (0.95, 0.0), (0.9, 0.0), (0.95, 15.0), (0.9, 15.0)):
        rows, front, rear, run = [], [], [], []
        for p in rig.clips.values():
            for leg in LEGS:
                d = example(p, leg, scale, floor)
                rows.append(d)
                (front if leg[0] == "F" else rear).append(d)
                if p.clip == "run":
                    run.append(d)
        result[f"{scale:.2f}/{floor:.0f}"] = {
            "whole": aggregate(rows),
            "front": aggregate(front),
            "rear": aggregate(rear),
            "run": aggregate(run),
            "max_length_error_mm": float(max(d["self_error_mm"] for d in rows)),
            "max_joint_change_mm": float(max(d["joint_mm"].max(initial=0.0) for d in rows)),
        }
    return result

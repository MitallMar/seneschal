"""Held-body kinematic probe. Only geometric center lines and pad markers are generated."""

from dataclasses import dataclass

from reach import band, dot, solve, triangle, unit
from rhythm import fit, phase, signals
from scipy.spatial.transform import Slerp
from tracks import GAITS, LEGS, Rotation, act, angle, norm, np, require, rv, tr


@dataclass
class Schedule:
    hold: np.ndarray
    path: np.ndarray
    time: np.ndarray


@dataclass
class Rest:
    rest: np.ndarray
    ix: dict
    book: dict


def input_only(rig, c):
    p = rig.clips[c]
    require(abs(p.path[:, 2]).max() < 1e-6 and np.max(np.abs(p.path[0])) < 1e-5, "straight cycles only")
    return (
        Rest(rig.rest.copy(), rig.ix.copy(), {"paw_rest": rig.book["paw_rest"].copy()}),
        Schedule(p.hold.copy(), p.path.copy(), p.time.copy()),
    )


def smooth(s):
    u = np.clip(s, 0.0, 1.0)
    return u**3 * (10 + u * (-15 + 6 * u))


def shortest(origin, target):
    """Shortest rotation from a rest axis. A singular reversal needs a second reference."""
    base = np.broadcast_to(unit(origin), target.shape)
    dest = unit(target)
    cos = dot(base, dest)
    require(np.min(cos) > -1 + 1e-7, "axis reversal")
    q = np.column_stack((np.cross(base, dest), 1 + cos))
    return Rotation.from_quat(q).as_matrix()


def resample(time, origin, rays, neutral):
    """Bake at 60 Hz. Play back four local rotations and a translated leg root at 240 Hz."""
    n = len(time) - 1
    require(len(origin) * 4 == n, "sampling")
    tm = time[::4]

    def loop(x):
        return np.concatenate([x, x[:1]])

    pos0 = np.column_stack([np.interp(time, tm, loop(v)) for v in origin.T])
    chain = [pos0]
    parent = np.broadcast_to(np.eye(3), (len(tm), 3, 3))
    full = np.broadcast_to(np.eye(3), (len(time), 3, 3))
    angle_steps = []
    for k, v in enumerate(neutral):
        m = loop(shortest(v, rays[:, k]))
        rel = tr(parent) @ m
        angle_steps.append(norm(rv(tr(rel[:-1]) @ rel[1:])))
        full = full @ Slerp(tm, Rotation.from_matrix(rel))(time).as_matrix()
        chain.append(chain[-1] + act(full, v))
        parent = m
    return np.stack(chain, axis=1), float(np.max(angle_steps))


def plant(schedule, j, marks, toes, neutral, ramp=0.22):
    """One anchor on the unwrapped cycle. Flat pad in stance. Blend through part of swing."""
    order = np.argsort(phase(schedule, j, False)[::4])
    n = len(order)
    hold = schedule.hold[:-1:4, j]
    count = int(hold.sum())
    require(hold[order[:count]].all() and not hold[order[count:]].any(), "plant window")
    path = schedule.path[:-1:4].copy()
    path[:, 2] = path[:, 1]
    path[:, 1] = 0.0
    step = schedule.path[-1, [0, 2, 1]]
    path[order[order < order[0]]] += step
    anchor = (marks + path)[order[:count]].mean(0)
    anchor[1] = 0.0
    r = np.empty(n)
    r[order] = np.arange(n)
    swing = (r - count + 1) / (n - count + 1)
    w = 1.0 - smooth(np.minimum(swing, 1 - swing) / ramp)
    fixed = anchor[None, :] + (swing[:, None] > 0.5) * step - path
    toe = unit(toes * (1.0 - w[:, None]) + unit(neutral) * w[:, None])
    result = (1.0 - w[:, None]) * marks + w[:, None] * fixed
    result[:, 1] = np.maximum(0.0, result[:, 1])
    return result, toe


def project(O, B, ray, a, b, c, floor, planted):
    """Prefer a distal reorientation. A free mark may retreat. A planted mark may not."""
    D = norm(B - O)
    axis = unit(B - O)
    limit = triangle(a, b, floor)
    ok, _, _, _ = band(D, a, b, c, floor)
    require(not np.any(~ok & planted), "unreachable anchor")
    require((D + c > abs(a - b)).all(), "collapsed chain")
    retreat = np.maximum(D - limit - c, 0.0)
    B = B - retreat[:, None] * axis
    D = norm(B - O)
    ok, low, high, _ = band(D, a, b, c, floor)
    require(ok.all(), "unreachable after swing adjustment")
    inc = angle(axis, ray)
    des = np.clip(inc, low, high)
    plane = unit(ray - dot(ray, axis)[:, None] * axis)
    v = np.cos(np.radians(des))[:, None] * axis + np.sin(np.radians(des))[:, None] * plane
    return B, B - c * v, retreat, abs(des - inc)


def annotate(p, j, count):
    """Optional oracle. One world anchor, plus evenly scheduled samples of the free pad only."""
    ids = np.argsort(phase(p, j, False)[::4])
    start = int(ids[0])
    n = len(ids)
    last = int(p.hold[:-1:4, j].sum()) - 1
    swing = np.rint(np.linspace(last, n, count + 1)[1:-1]).astype(int)
    idx = np.r_[0, swing]
    require(len(idx) == len(set(idx)) == count, "mark density")
    points = p.pad[4 * ids[idx], j].copy()
    points[ids[idx] < start] += p.path[-1, [0, 2, 1]]
    points[0, 1] = 0.0
    return idx, points


def amend(s, j, foot, hints):
    """Correct the swing relative to the predicted trajectory, without prescribing a joint pose."""
    from scipy.interpolate import CubicSpline

    idx, target = hints
    n = len(foot)
    ids = np.argsort(phase(s, j, False)[::4])
    last = int(s.hold[:-1:4, j].sum()) - 1
    route = s.path[:-1:4, [0, 2, 1]].copy()
    route[ids[ids < ids[0]]] += s.path[-1, [0, 2, 1]]
    actual = (foot + route)[ids]
    delta = target - actual[idx]
    out = foot.copy()
    out[ids[: last + 1]] += delta[0]
    if len(idx) > 1:
        knots = np.r_[last, idx[1:], n]
        spline = CubicSpline(knots, np.vstack((delta, delta[0])), bc_type="clamped")
        out[ids[last + 1 :]] += spline(np.arange(last + 1, n))
    else:
        frac = (np.arange(last + 1, n) - last) / (n - last)
        out[ids[last + 1 :]] += delta[0] * (1 - smooth(np.minimum(frac, 1 - frac) / 0.22))[:, None]
    out[:, 1] = np.maximum(0.0, out[:, 1])
    require(abs((out + route)[ids[idx]] - target).max() < 0.00002, "anchor mismatch")
    return out


def generate(rest, s, donors, c, j, h=3, correct=True, floor=15.0, hints=None):
    """The blind transfer gets no animated target pose. Optional hints are explicit point targets."""
    leg = LEGS[j]
    keys = phase(s, j, False)[::4]
    y = np.mean([fit(phase(d.clips[c], j, False), signals(d.clips[c], j), keys, h) for d in donors], axis=0)
    parts = ("Arm", "Radius", "Carpus", "PawF") if leg[0] == "F" else ("Thigh", "Shin", "Tarsus", "PawH")
    points = rest.rest[[rest.ix[k + leg[1]] for k in parts]]
    neutral = np.diff(np.vstack((points, rest.book["paw_rest"][leg])), axis=0)
    a, b, l, r = norm(neutral)
    O = points[0] + y[:, 15:18] * (a + b + l)
    rays = unit(y[:, 3:15].reshape(-1, 4, 3))
    raw = O + np.einsum("tsd,s->td", rays, norm(neutral))
    stats = {}
    if correct:
        foot, front = plant(s, j, raw, rays[:, 3], neutral[3])
        if hints is not None:
            foot = amend(s, j, foot, hints)
        B, W, retreat, swivel = project(O, foot - front * r, rays[:, 2], a, b, l, floor, s.hold[:-1:4, j])
        K = solve(O, W, rays[:, 0], a, b)
        rays = np.stack((K - O, W - K, B - W, front * r), axis=1)
        stats = {
            "retreat_mm": float(retreat.max() * 1000),
            "swivel_deg": float(swivel.max()),
            "retreat_keys": int((retreat > 1e-6).sum()),
        }
    result, peak = resample(s.time, O, rays, neutral)
    require(abs(norm(np.diff(result, axis=1)) - norm(neutral)).max() < 1e-7, "variable length")
    stats["jump_deg"] = peak
    return result, stats


def evaluate_pose(p, j, chain):
    world = chain[:, -1].copy()
    world[:, [0, 2]] += p.path[:, :2]
    true = p.chain(LEGS[j])
    hold = p.hold[:, j]
    metrics = {}
    # Use one continuous window through the loop seam, not two reset points.
    idx = np.argsort(phase(p, j, False))[: hold[:-1].sum()]
    gap = world[idx] - world[idx[0]]
    gap[idx < idx[0], :] += [p.path[-1, 0], 0.0, p.path[-1, 1]]
    metrics["drift_mm"] = float(norm(gap).max() * 1000)
    metrics["height_mm"] = float(abs(world[hold, 1]).max() * 1000)
    metrics["pad_p95_mm"] = float(np.percentile(norm(world[:-1] - p.pad[:-1, j]), 95) * 1000)
    metrics["anchor_mm"] = float(norm(world[idx[0]] - p.pad[idx[0], j]) * 1000)
    metrics["floor_mm"] = float(max(0.0, -world[:, 1].min()) * 1000)
    metrics["pivot_p95_mm"] = float(np.percentile(norm(chain[:-1, :4] - true[:-1, :4]), 95) * 1000)
    v = np.diff(chain[:, :4], axis=1)
    metrics["min_bend_deg"] = float(angle(v[:, 0], v[:, 1]).min())
    metrics["pass5"] = max(metrics["drift_mm"], metrics["height_mm"]) < 5
    return metrics


def trial(rigs):
    out = []
    for kind, r in rigs.items():
        others = [d for k, d in rigs.items() if k != kind]
        for c in GAITS:
            rest, s = input_only(r, c)
            for j, leg in enumerate(LEGS):
                row = {"kind": kind, "gait": c, "leg": leg}
                for key, count in (
                    ("plain", 0),
                    ("held", 0),
                    ("one", 1),
                    ("two", 2),
                    ("four", 4),
                    ("six", 6),
                ):
                    hints = annotate(r.clips[c], j, count) if count else None
                    z, stats = generate(rest, s, others, c, j, correct=(key != "plain"), hints=hints)
                    row[key] = {**stats, **evaluate_pose(r.clips[c], j, z)}
                out.append(row)
    summary = {}
    for key in ("plain", "held", "one", "two", "four", "six"):
        rows = [r[key] for r in out]
        summary[key] = {
            k: {
                "median": float(np.median([r[k] for r in rows])),
                "peak": float(max(r[k] for r in rows)),
                "min": float(min(r[k] for r in rows)),
            }
            for k in rows[0]
            if k != "pass5"
        }
        summary[key]["pass5"] = sum(bool(r["pass5"]) for r in rows)
    return {"models": summary, "data": out}

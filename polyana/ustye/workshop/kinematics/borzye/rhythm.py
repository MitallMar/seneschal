"""Rhythmic descriptions vs leave-one-body-out estimates. No random frame split."""

from reach import leg_lengths, unit
from tracks import GAITS, LEGS, norm, np, require, sagittal


def phase(p, j, split):
    """Exclude the duplicate final sample. Rejoin wrapped support before choosing touchdown."""
    mask = p.hold[:-1, j]
    n = len(mask)
    (start,) = np.flatnonzero(mask & ~np.roll(mask, 1))
    count = int(mask.sum())
    rel = (np.arange(n) - start) % n
    require(1 < count < n and np.array_equal(mask, rel < count), "non-cyclic contact")
    if not split:
        return rel / n
    end = count - 1
    return np.where(rel <= end, 0.5 * rel / end, 0.5 + 0.5 * (rel - end) / (n - end))


def basis(x, h):
    arg = 2 * np.pi * x[:, None] * np.arange(1, h + 1)
    return np.column_stack((np.ones(len(x)), np.cos(arg), np.sin(arg)))


def fit(x, y, u, h):
    if h is None:
        return np.column_stack([np.interp(u, x, v, period=1.0) for v in y.T])
    return basis(u, h) @ np.linalg.lstsq(basis(x, h), y, rcond=None)[0]


def score(x):
    return {
        "mean": float(np.mean(x)),
        "rms": float(np.sqrt(np.mean(np.square(x)))),
        "p95": float(np.percentile(abs(x), 95)),
        "peak": float(np.max(abs(x))),
    }


def planarity(y):
    val = np.linalg.svd(y - y.mean(0), compute_uv=False) ** 2
    return float(val[-1] / val.sum() * 100)


def signals(p, j):
    leg = LEGS[j]
    chain = p.chain(leg)[:-1]
    require(np.max(abs(p.path[:, 2])) < 1e-6, "straight cycles only")
    v = np.diff(chain, axis=1)[:, :3]
    scale = leg_lengths(p.rig, leg).sum()
    name = ("Arm" if leg[0] == "F" else "Thigh") + leg[1]
    base = p.rig.rest[p.rig.ix[name]]
    pad = p.pad[:-1, j].copy()
    pad[:, [0, 2]] -= p.path[:-1, :2]
    off = (chain[:, 0] - base) / scale
    rays = unit(v).reshape(len(v), -1)
    last = unit(pad - chain[:, 3])
    return np.column_stack((sagittal(v), rays, last, off))


def reconstructed(rig, leg, y):
    """Neutral dimensions only. Orientations are renormalized before the forward pass."""
    lengths = leg_lengths(rig, leg)
    root = rig.rest[rig.ix[("Arm" if leg[0] == "F" else "Thigh") + leg[1]]]
    radius = norm(rig.rest[rig.ix["Paw" + leg]] - rig.book["paw_rest"][leg])
    rays = unit(y[:, 3:12].reshape(-1, 3, 3))
    off = np.einsum("tsd,s->td", rays, lengths) + unit(y[:, 12:15]) * radius
    return root + lengths.sum() * y[:, 15:18] + off


def predict(test, donors, c, j, split, h):
    # For a held-out test body only its scheduled stance and neutral dimensions enter here.
    t = phase(test.clips[c], j, split)
    pred = np.mean([fit(phase(d.clips[c], j, split), signals(d.clips[c], j), t, h) for d in donors], axis=0)
    return pred[:, :3], reconstructed(test, LEGS[j], pred)


def evaluate(p, j, q, mark):
    y = signals(p, j)
    delta = q - y[:, :3]
    world = mark.copy()
    world[:, [0, 2]] += p.path[:-1, :2]
    err = world - p.pad[:-1, j]
    # Drift of the predicted mark within a contact, including the loop boundary.
    where = np.argsort(phase(p, j, False))[: p.hold[:-1, j].sum()]
    distance = world[where] - world[where[0]]
    distance[where < where[0], :] += [p.path[-1, 0], 0.0, p.path[-1, 1]]
    return {
        "angle_rms": score(delta)["rms"],
        "pad_p95_mm": score(norm(err) * 1000)["p95"],
        "drift_mm": float(norm(distance).max() * 1000),
        "stance_y_mm": float(abs(world[where, 1]).max() * 1000),
    }


def experiments(rigs):
    out, summary = [], {}
    for kind, rig in rigs.items():
        others = [r for k, r in rigs.items() if k != kind]
        require(len(others) == 2 and all(r.kind != kind for r in others), "split")
        for c in GAITS:
            p = rig.clips[c]
            for j, leg in enumerate(LEGS):
                x = phase(p, j, False)
                y = signals(p, j)
                ref = y[:, :3]
                check = reconstructed(rig, leg, y)
                check[:, [0, 2]] += p.path[:-1, :2]
                require(norm(check - p.pad[:-1, j]).max() < 0.00002, "pad reconstruction")
                item = {
                    "kind": kind,
                    "gait": c,
                    "leg": leg,
                    "samples": len(x),
                    "plane_loss_percent": planarity(ref),
                }
                fitset = item["fit"] = {}
                for h in (1, 3, 6):
                    q = fit(x, ref, x, h)
                    frac = 100 * (
                        1 - np.sum((q - ref) ** 2, axis=0) / np.sum((ref - ref.mean(0)) ** 2, axis=0)
                    )
                    fitset[str(h)] = {"per_link_percent": frac.tolist(), "rms_deg": score(q - ref)["rms"]}
                tests = item["tests"] = {}
                for h in (0, 1, 3, 6, None):
                    for mode in ("self", "hold", "split"):
                        if mode == "self" and h is None:
                            continue
                        label = mode + ("Raw" if h is None else str(h))
                        q, pt = predict(rig, [rig] if mode == "self" else others, c, j, mode == "split", h)
                        tests[label] = evaluate(p, j, q, pt)
                out.append(item)
    for label in out[0]["tests"]:
        rows = [r["tests"][label] for r in out]
        summary[label] = {
            k: {"median": float(np.median([v[k] for v in rows])), "peak": float(max(v[k] for v in rows))}
            for k in rows[0]
        }
        summary[label]["pass5"] = sum(max(v["drift_mm"], v["stance_y_mm"]) < 5 for v in rows)

    def share(rows):
        result = {}
        for h in ("1", "3", "6"):
            y = np.array([e["fit"][h]["per_link_percent"] for e in rows])
            result[h] = {"mean": float(y.mean()), "min": float(y.min()), "median": float(np.median(y))}
        loss = np.array([e["plane_loss_percent"] for e in rows])
        result["third"] = {"median": float(np.median(loss)), "peak": float(loss.max())}
        return result

    groups = {c: share([r for r in out if r["gait"] == c]) for c in GAITS}
    groups["all"] = share(out)
    return {"models": summary, "by_gait": groups, "data": out}

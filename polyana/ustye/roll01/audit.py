"""Re-read the candidate, including every quarter-key. Separate contact and mesh claims."""

import sys
import time
from pathlib import Path

from bake import immutable, world
from cross import probe, regions
from kinetic import act, dot, norm, rv, tr, unit
from morph import GLB, LEGS, PROFILE, Body, np, read, require, tag, write


def ranges(mask):
    return [
        [int(i), int(j - 1)]
        for i, j in np.flatnonzero(np.diff(np.r_[False, mask, False])).reshape(-1, 2)
    ]


def flag(x):
    return {
        "peak": float(x.max()),
        "tick": int(x.argmax()),
        "ticks": int(np.count_nonzero(x)),
        "ranges": ranges(x > 0),
    }


def bends(p):
    u = unit(np.diff(p, axis=1))
    return np.rad2deg(np.arccos(np.clip(dot(u[:, :-1], u[:, 1:]), -1, 1)))


def crossings(b, v):
    # Connected components after welding UV seams. Keep single-piece folds,
    # non-neighbour intrusions, and designed overlapping attachments distinct.
    component, group, bone = regions(b)
    boneid = np.array([b.id[n] for n in bone])
    distal = np.array([tag(n) in ("Radius", "Carpus", "Shin", "Tarsus", "PawF", "PawH") for n in bone])
    which = np.full(len(b.names), -1)
    for i, leg in enumerate(LEGS):
        which[b.chain[leg]] = i
    limb = which[boneid]
    head = np.isin(bone, ["Head", "Jaw", "EarL", "EarR"])
    tail = np.isin(bone, ["Tail1", "Tail2", "Tail3"])
    core = np.isin(bone, ["Chest", "Ribs", "Lumbar", "Pelvis"])
    result = {}
    pairs = {}
    for start in range(0, len(v), 48):
        ix, a, c = probe(b, v[start : start + 48]).T
        ix += start
        same = component[a] == component[c]
        far = (limb[a] >= 0) & (limb[c] >= 0) & (limb[a] != limb[c])
        distal_core = (distal[a] & core[c]) | (distal[c] & core[a])
        other = ((head[a] | tail[a]) & ((limb[c] >= 0) | core[c])) | (
            (head[c] | tail[c]) & ((limb[a] >= 0) | core[a])
        )
        near = (
            (group[a] == "toe") & (group[c] == "leg") | (group[a] == "leg") & (group[c] == "toe")
        ) & (boneid[a] != boneid[c])
        filters = {
            "self": same,
            "legs": far,
            "distal_core": distal_core,
            "head_tail": other,
            "digits": near,
        }
        for name, mask in filters.items():
            dest = result.setdefault(name, np.zeros(len(v), int))
            dest += np.bincount(ix[mask], minlength=len(v))
        selected = np.logical_or.reduce(list(filters.values()))
        for tick, x, y in zip(ix[selected], a[selected], c[selected]):
            key = " / ".join(sorted([str(bone[x]), str(bone[y])]))
            pairs.setdefault(key, np.zeros(len(v), int))[tick] += 1
    return {
        "groups": {k: flag(x) for k, x in result.items()},
        "pairs": {k: flag(x) for k, x in pairs.items()},
    }


def pose_eval(b, sk):
    p = sk[:, :, :3, 3]
    q = sk[:, :, :3, :3] @ tr(b.rest[:, :3, :3])
    return p, q, np.ascontiguousarray(b.skin.points(sk[:, :, :3, :]))


def trace(b, g, book, clip="recover"):
    sk = world(g, book, clip)
    p, q, v = pose_eval(b, sk)
    cm = b.center(p, q)
    floor = 1000 * v[:, :, 1].min(1)
    ids = np.arange(len(v))
    contact = []
    for i in ids:
        use = np.flatnonzero(v[i, :, 1] <= 0.005)
        row = []
        for j in np.unique(b.dominant[use]):
            sel = use[b.dominant[use] == j]
            nearest = sel[v[i, sel, 1].argmin()]
            row.append([int(j), *v[i, nearest].round(5).tolist(), len(sel)])
        contact.append(row)
    data = book["clips"][clip]
    windows = {}
    pads = b.pads(p, q)
    for i, k in enumerate(LEGS):
        windows[k] = []
        for start, end in data["contacts"][k]:
            lo, hi = np.rint(np.array([start, end]) * 240).astype(int)
            windows[k].append(
                dict(
                    first=int(lo), last=int(hi), **flag(norm(pads[lo : hi + 1, i] - pads[lo, i]) * 1000)
                )
            )
            windows[k][-1]["tick"] += int(lo)
        if k in data.get("edges", {}):
            e = data["edges"][k]
            lo, hi = np.rint(np.array(e["window"]) * 240).astype(int)
            xyz = v[lo : hi + 1, e["vertex"]]
            windows[k + "-rim"] = [dict(first=int(lo), last=int(hi), **flag(norm(xyz - xyz[0]) * 1000))]
            windows[k + "-rim"][0]["tick"] += int(lo)
    angles = {leg: bends(p[:, j]) for leg, j in b.chain.items()}
    protected = np.isin(b.parts, PROFILE["forbidden"])
    a = 1000 * v[:, protected, 1].min(1)
    r = rv(tr(q[:-1]) @ q[1:])
    velocity = norm(r) * 240
    bank = np.column_stack(
        [
            np.degrees(np.unwrap(np.arctan2(-q[:, b.id[k], 1, 0], q[:, b.id[k], 0, 0])))
            for k in ["Pelvis", "Chest"]
        ]
    )
    for column in bank.T:
        if np.median(column) < 0:
            column += 360
    return {
        "sk": sk,
        "p": p,
        "q": q,
        "v": v,
        "cm": cm,
        "floor": floor,
        "contact": contact,
        "windows": windows,
        "angles": angles,
        "protected": a,
        "velocity": velocity,
        "bank": bank,
    }


def check(b, folder, extra=()):
    start = time.perf_counter()
    g = GLB(folder / (b.kind + ".glb"))
    book = read(folder / "motion.json")
    immutable(b, g, book, ["recover", *extra])
    d = trace(b, g, book)
    q, p, v = d["q"], d["p"], d["v"]
    floor = d["floor"]
    cm = d["cm"]
    entry = world(g, book, "fall")[-1]
    root_inv = np.linalg.inv(b.rest[0])
    joined = entry[0] @ root_inv @ d["sk"][0]
    exit_pose = d["sk"][-1, 0] @ root_inv @ world(g, book, "start")[0]
    seams = [np.max(abs(entry - joined)), np.max(abs(exit_pose - d["sk"][-1]))]
    require(max(seams) < 0.00001, "external route seam")
    require(np.max(abs(floor)) < 5, "floor")
    # A contact already present at the exact incoming seam must be released
    # immediately. No new use of this vertex or other protected groups.
    edge = np.where(d["protected"] <= 5)[0]
    if len(edge):
        source = b.mesh(*b.start)[0]
        tail = b.parts == "Tail3"
        other = np.isin(b.parts, [name for name in PROFILE["forbidden"] if name != "Tail3"])
        require(
            source[tail, 1].min() < 0.0001
            and edge[0] == 0
            and edge[-1] < 5
            and v[:, other, 1].min() > 0.005
            and v[edge, :, 1].min() > -0.00015
            and np.all(np.diff(d["protected"][edge]) > 0),
            "excluded load",
        )
    locks = max((item["peak"], k, item["tick"]) for k, w in d["windows"].items() for item in w)
    require(locks[0] < 5, "locked drift")
    require(
        len(d["windows"]) == 6
        and np.max(np.diff(d["bank"], axis=0)) < 4
        and np.max(abs(d["bank"][-1] - 360)) < 0.1,
        "winding or supports",
    )
    lengths = {}
    for k, j in b.chain.items():
        delta = abs(norm(np.diff(p[:, j], axis=1)) - b.length[k])
        lengths[k] = float(delta.max() * 1000)
        require(lengths[k] < 0.02, "link lengths " + k)
        limits = PROFILE["chains"][k[0]]
        for x, key in enumerate(["bend_limits", "heel_limits"]):
            low, high = limits[key]
            require(
                low <= d["angles"][k][:, x].min() and d["angles"][k][:, x].max() <= high, k + " " + key
            )
    slide = act(tr(q[:, b.par]), p - p[:, b.par]) - b.link
    glide = {n: float(norm(slide[:, i]).max()) for i, n in enumerate(b.names)}
    require(
        max(x for n, x in glide.items() if n not in PROFILE["translation"]) < 0.00002, "unexpected slide"
    )
    for leg, j in b.chain.items():
        require(
            glide[b.names[j[0]]] < b.height * PROFILE["chains"][leg[0]]["slide_max"], "shoulder travel"
        )
    vel = d["velocity"]
    vi, vj = np.unravel_index(vel.argmax(), vel.shape)
    acc = np.diff(cm[::4], 2, axis=0) * 3600
    bounds = {}
    for name, groups in [
        ("front", ["Chest", "Ribs", "Arm", "Radius"]),
        ("rear", ["Pelvis", "Thigh", "Shin", "Lumbar"]),
    ]:
        bounds[name] = v[:, np.isin(b.parts, groups), 1].min(1) * 1000
    inverted = np.where((d["bank"].mean(1) >= 155) & (d["bank"].mean(1) <= 205))[0]
    patches = np.maximum(bounds["front"][inverted], bounds["rear"][inverted])
    require(len(inverted) > 10 and np.mean(patches <= 5) > 0.6, "back support")
    polygons = crossings(b, v)
    neutral = crossings(b, b.v[None])["pairs"]
    results = {
        "form": b.kind,
        "samples": len(p),
        "triangles": len(b.f),
        "vertices": len(b.v),
        "locks": locks,
        "seam_max": list(map(float, seams)),
        "ground_min_mm": float(floor.min()),
        "ground_max_mm": float(floor.max()),
        "low_tick": int(floor.argmin()),
        "high_tick": int(floor.argmax()),
        "excluded_gap_mm": float(d["protected"].min()),
        "inherited_tip_ticks": edge.tolist(),
        "neutral_intersections": neutral,
        "lengths_mm": lengths,
        "glide": glide,
        "inverted": {
            "samples": len(inverted),
            "both": int(sum(patches <= 5)),
            "worst_mm": float(patches.max()),
            "ticks": inverted[[0, -1]].tolist(),
        },
        "max_speed": [float(vel.max()), int(vi), b.names[vj]],
        "com_key_accel": [acc.min(0).tolist(), acc.max(0).tolist()],
        "windows": d["windows"],
        "cross": polygons,
        "elapsed_s": round(time.perf_counter() - start, 3),
    }
    write(folder / "audit.json", results)
    return results


def validate_crossings(results, grace=0.22):
    """Distinguish folds and unrelated components from assembly seams.
    A pair represented already in neutral geometry is still reported for review.
    """
    g = results["cross"]["groups"]
    for name in ["legs", "digits"]:
        require(not g.get(name, {}).get("ticks", 0), "new crossing " + name)
    for name, item in g.items():
        if name in {"self", "distal_core", "head_tail"}:
            late = any(end >= grace * 240 for _, end in item["ranges"])
            if name == "self" or not results.get("neutral_intersections"):
                require(not late, "late fold " + name)
    inherited = set(results.get("neutral_intersections", {}))
    for label, record in results["cross"].get("pairs", {}).items():
        if label not in inherited:
            require(all(end < grace * 240 for _, end in record["ranges"]), "late crossing " + label)
    return sorted(inherited.intersection(results["cross"].get("pairs", {})))


if __name__ == "__main__":
    result = check(Body(sys.argv[2] if len(sys.argv) > 2 else "Hound"), Path(sys.argv[1]), sys.argv[3:])
    print({k: v for k, v in result.items() if k not in ["windows", "cross", "glide"]})
    print(result["cross"]["groups"])
    validate_crossings(result)

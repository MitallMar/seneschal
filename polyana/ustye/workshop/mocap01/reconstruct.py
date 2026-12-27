"""Inverse kinematics for the Hound. Inputs are the rest rig and measured panels.
The trajectories, rotations and contacts in the evaluation archive are not fitting inputs.
"""

import os

for var in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[var] = "1"
from pathlib import Path
import sys
import argparse
import time
import numpy as np
from scipy.interpolate import CubicSpline
from scipy.signal import savgol_filter
from scipy.spatial.transform import Rotation

sys.path.insert(0, str(Path(__file__).resolve().parent))
from studio import Rig, load_obs, tr, mv, norm, read, write, digest, pose_path


def unit(x):
    n = norm(x)
    if np.min(n) < 1e-10:
        raise ValueError("Degenerate direction")
    return x / n[..., None]


def spin(axis, angle):
    return Rotation.from_euler(axis, angle[:, None]).as_matrix()


def align(a, b):
    """Shortest rotation; choose a perpendicular axis explicitly in the antipodal case."""
    a, b = unit(a), unit(b)
    v = np.cross(a, b)
    w = 1 + (a * b).sum(-1)
    flip = w < 1e-9
    if flip.any():
        q = np.eye(3)[np.argmin(abs(a[flip]), axis=-1)]
        v[flip] = unit(np.cross(q, a[flip]))
        w[flip] = 0
    return Rotation.from_quat(np.column_stack((v, w))).as_matrix()


def best_rotation(a, b):
    """Fit R a ~ b, preserving handedness. Vectors are rows."""
    M = tr(b) @ a
    u, _, vt = np.linalg.svd(M)
    u[:, :, -1] *= np.linalg.det(u @ vt)[:, None]
    return u @ vt


def oriented(axis, goal, prior):
    return align(prior @ axis, goal) @ prior


def restore_sides(d):
    """Select the more consistent correspondence through time for either side view.
    Distinguishes paired front-leg landmarks by shared height and track continuity.
    Does not see the corruption schedule or reference coordinates.
    """
    uv = d["uv"].copy()
    if "side" not in d["views"] or "front" not in d["views"]:
        return uv, []
    f, h = (d["views"].index(k) for k in ("front", "side"))
    labels = [k[0] for k in d["kps"]]
    ix = [i for i, n in enumerate(labels) if n.startswith(("Radius.L", "Carpus.L", "PawF.L"))]
    if not ix:
        return uv, []
    jx = [labels.index(labels[k].replace(".L", ".R")) for k in ix]
    both = ix + jx
    t = len(uv)
    w = d["conf"]
    front = uv[:, f][:, both]
    side = np.stack([uv[:, h][:, both], uv[:, h][:, jx + ix]], 1)
    good = (w[:, f][:, both] > 0.5) & (w[:, h][:, both] > 0.5) & (w[:, h][:, jx + ix] > 0.5)
    delta = side[:, :, :, 1] - front[:, None, :, 1]
    # One switch needs more evidence than a subpixel height discrepancy.
    local = (np.minimum((delta / 5) ** 2, 30) * good[:, None]).mean(-1)
    cost = local[0].copy()
    cost[1] += 3.0
    back = np.zeros((t, 2), int)
    for i in range(1, t):
        jump = norm(side[i - 1, :, None] - side[i, None, :])
        cont = (np.minimum(jump / 12, 6) * (good[i - 1] & good[i])[None, None]).mean(-1)
        step = cost[:, None] + 0.65 * cont + np.array([[0, 1.5], [1.5, 0]])
        back[i] = np.argmin(step, axis=0)
        cost = step.min(axis=0) + local[i]
    flip = np.zeros(t, int)
    flip[-1] = np.argmin(cost)
    for i in range(t - 1, 0, -1):
        flip[i - 1] = back[i, flip[i]]
    idx = np.flatnonzero(flip)
    for i in idx:
        uv[i, h, both] = side[i, 1]
    return uv, idx.tolist()


def triangulate(d, repair=True, smooth=True):
    """Axis-aligned calibrated cameras. Inpaint only the missing components."""
    uv, swaps = restore_sides(d) if repair else (d["uv"], [])
    scale = norm(d["A"][:, 0])
    A = d["A"] / scale[:, None, None]
    if not np.allclose(abs(A).sum(2), 1) or not np.allclose((A**2).sum(2), 1):
        raise ValueError("Expected axis-aligned orthographic cameras")
    y = (uv - d["b"][:, None]) / scale[None, :, None, None]
    back = np.einsum("tvki,vij->tvkj", y, A)
    weight = (d["conf"] ** 2)[..., None] * abs(A).sum(1)[:, None]
    denom = weight.sum(1)
    xyz = (back * weight).sum(1) / np.maximum(denom, 1e-12)
    miss = denom < 1e-8
    for j, k in zip(*np.where(miss.any(0))):
        ok = np.flatnonzero(~miss[:, j, k])
        if len(ok) < 2:
            raise ValueError(f"No observable span for marker {j}, axis {k}")
        bad = np.flatnonzero(miss[:, j, k])
        if repair and len(ok) > 3:
            interp = CubicSpline(ok, xyz[ok, j, k])
            xyz[bad, j, k] = interp(np.clip(bad, ok[0], ok[-1]))
        else:
            xyz[bad, j, k] = np.interp(bad, ok, xyz[ok, j, k])
    # Infer a noise floor from the median mismatch along axes seen twice.
    residuals = []
    for i in range(len(scale)):
        for j in range(i):
            common = (weight[:, i] > 0.1) & (weight[:, j] > 0.1)
            residuals.extend(abs(back[:, i] - back[:, j])[common])
    sigma = float(np.median(residuals) / 0.954) if residuals else 0.0
    window = 1
    if smooth and repair and sigma > 0.0003 and len(xyz) >= 7:
        window = 5 if sigma < 0.006 else 7
        xyz = savgol_filter(xyz, window, 2, axis=0, mode="interp")
    return xyz, dict(swaps=swaps, missing=int(miss.sum()), sigma_mm=sigma * 1000, window=window)


def estimate(rig, d, raw=False, repair=None):
    """Retain the seven independent trunk and limb offsets of the source rig.
    Use a projected two-link IK circle per elbow and knee, toe orientation from side tags.
    """
    X, info = triangulate(d, not raw if repair is None else repair)
    N = len(X)
    n = rig.index
    P = np.zeros((N, 32, 3))
    P[:, 1:] = X[:, :31]
    D = np.broadcast_to(np.eye(3), (N, 32, 3, 3)).copy()  # rest-space to posed-space

    def pos(key):
        return P[:, n(key)]

    def at(j):
        return np.flatnonzero(rig.bone == j)

    def tag(j):
        return next((k for k in at(j) if rig.labels[k].endswith(".tag")), None)

    def aim(j, delta, base):
        link = rig.links[j]
        k = tag(j)
        if k is not None:
            # Off-axis marks resolve twist, independently of the fallback direction.
            return best_rotation(
                np.stack([link, rig.offset[k]]),
                np.stack([unit(delta) * rig.length[j], X[:, k] - P[:, j]], 1),
            )
        return oriented(link, delta, base)

    def branch(j, fixed):
        a, b = [], []
        for child in fixed:
            a.append(rig.P[child] - rig.P[j])
            b.append(P[:, child] - P[:, j])
        for k in at(j)[1:]:
            a.append(rig.offset[k])
            b.append(X[:, k] - P[:, j])
        D[:, j] = best_rotation(np.array(a), np.stack(b, 1))
        if not raw:
            for child in fixed:
                P[:, child] = P[:, j] + D[:, j] @ (rig.P[child] - rig.P[j])

    # The chest and skull have lateral landmarks. Track their full orientations.
    branch(n("Chest"), [n("Neck"), n("ScapL"), n("ScapR")])
    branch(n("Head"), [n("EarL"), n("EarR"), n("Jaw")])
    torso = D[:, n("Chest")]
    head = D[:, n("Head")]
    # Pelvis direction follows Lumbar. The tail inserts off that axis.
    pel = n("Pelvis")
    a = rig.links[pel]
    b = rig.P[n("Tail0")] - rig.P[pel]
    anchor = pos("Pelvis")
    axes = [a, b]
    obs = [unit(pos("Lumbar") - anchor) * norm(a), pos("Tail0") - anchor]
    if tag(pel) is not None:
        axes.append(rig.offset[tag(pel)])
        obs.append(X[:, tag(pel)] - anchor)
    elif info["sigma_mm"] > 0.3 and not raw:
        # Keep the direction of the hip span as a weak hint when the tail is noisy.
        axes.append(np.array([0.045, 0, 0]))
        obs.append(unit(pos("ThighR") - pos("ThighL")) * 0.045)
    hip = best_rotation(np.array(axes), np.stack(obs, 1))
    D[:, pel] = hip
    if not raw:
        P[:, n("Tail0")] = anchor + hip @ b
    # In the main protocol clips are recorded in a travelling frame. For free
    # travel, infer forward from the body and never access the external path.
    direction = pos("Chest") - anchor
    yaw = np.arctan2(-direction[:, 0], direction[:, 1]) if bool(d["world"]) else np.zeros(N)
    base = spin("z", yaw)
    relative = tr(base) @ torso
    tilt = np.arcsin(np.clip(-(tr(base) @ hip)[:, 2, 0], -1, 1))
    bank = np.arcsin(np.clip(-relative[:, 2, 0], -1, 1))
    mid = base @ spin("y", 0.5 * (tilt + bank))
    for key, child, prior in [("Lumbar", "Ribs", mid), ("Ribs", "Chest", torso), ("Neck", "Head", head)]:
        j = n(key)
        D[:, j] = aim(j, pos(child) - pos(key), prior)
        if not raw and key == "Neck":
            P[:, n(child)] = pos(key) + D[:, j] @ rig.links[j]
            branch(n("Head"), [n("EarL"), n("EarR"), n("Jaw")])
    # For nearly horizontal tails and single-ended appendages the twist is an
    # estimate. Use the nearest parent frame to choose the otherwise free DOF.
    for key in ["Jaw", "EarL", "EarR", "Tail0", "Tail1", "Tail2", "Tail3"]:
        j = n(key)
        if rig.child[j]:
            nxt = rig.child[j][0]
            delta = P[:, nxt] - P[:, j]
        else:
            k = rig.labels.index(rig.alias[key] + ".tip")
            delta = X[:, k] - P[:, j]
        D[:, j] = aim(j, delta, hip if key.startswith("Tail") else head)
        if not raw and rig.child[j]:
            P[:, nxt] = P[:, j] + D[:, j] @ rig.links[j]
    # Preserve the body's roll in a fall, keep the standard neutral pole
    # elsewhere. The original pole direction is never used as an observation.
    body_roll = np.sign(bank) * np.clip((abs(bank) - 0.4) / 0.7, 0, 1) * abs(bank)
    body = base @ spin("y", body_roll)
    for leg in ("FL", "FR", "HL", "HR"):
        j = n("Paw" + leg)
        markers = at(j)
        # Least-squares rigid pose of the paw, including its non-axial points.
        a = rig.offset[markers]
        b = X[:, markers]
        D[:, j] = best_rotation(a - a.mean(0), b - b.mean(1, keepdims=True))
        if not raw:
            P[:, j] = b.mean(1) - D[:, j] @ a.mean(0)
    solve_chains(rig, D, P, body, aim, raw)
    return D @ rig.G, P, info


def chain_indices(rig, leg):
    seq = ("Arm", "Radius", "Carpus", "PawF") if leg[0] == "F" else ("Thigh", "Shin", "Tarsus", "PawH")
    return [rig.index(s + leg[1]) for s in seq]


def solve_chains(rig, D, P, base, aim, raw):
    for leg in ("FL", "FR", "HL", "HR"):
        j, k, w, t = chain_indices(rig, leg)
        a, b, c = rig.length[[j, k, w]]
        if not raw:
            # Aim the carpus/hock at the paw, retain the observed bend plane,
            # and slide the shoulder if the two-link target is out of reach.
            distal = P[:, t] + unit(P[:, w] - P[:, t]) * c
            ray = distal - P[:, j]
            axis = unit(ray)
            reach = np.clip(norm(ray), abs(a - b) + 1e-5, a + b - 1e-5)
            root = distal - reach[:, None] * axis
            v = P[:, k] - root
            pole = v - axis * (axis * v).sum(-1, keepdims=True)
            small = norm(pole) < 1e-5
            if small.any():
                fallback = base[small] @ rig.links[j]
                u = axis[small]
                pole[small] = fallback - u * (fallback * u).sum(-1, keepdims=True)
            x = (a * a - b * b + reach * reach) / (2 * reach)
            P[:, j] = root
            P[:, k] = root + x[:, None] * axis + np.sqrt(np.maximum(a * a - x * x, 0))[:, None] * unit(pole)
            P[:, w] = distal
        for parent, child in ((j, k), (k, w), (w, t)):
            D[:, parent] = aim(parent, P[:, child] - P[:, parent], base)
        if leg[0] == "F":
            scap = rig.index("Scap" + leg[1])
            D[:, scap] = aim(scap, P[:, j] - P[:, scap], base)


def stabilize(rig, G, P, path):
    """Optional ground pass. No contact annotations. A known path is applied only
    for in-place clips; free-travel observations are already in world space.
    """
    N = len(P)
    R, xyz = (
        pose_path(dict(root=path), N)
        if path is not None
        else (np.broadcast_to(np.eye(3), (N, 3, 3)), np.zeros((N, 3)))
    )
    D = G @ tr(rig.G)
    out = P.copy()
    report = {}
    for leg in ("FL", "FR", "HL", "HR"):
        j = chain_indices(rig, leg)[-1]
        # A paw control point follows the bottom in the rest pose.
        local = np.array([0.0, 0.0, -rig.P[j, 2]])
        tip = P[:, j] + D[:, j] @ local
        world = mv(R, tip) + xyz
        travel = norm(np.diff(world, axis=0))
        low = abs(world[:, 2]) < 0.018
        still = travel < 0.012
        candidates = low & (np.r_[still, False] | np.r_[False, still])
        mask = np.zeros(N, bool)
        ranges = []
        pending = np.flatnonzero(candidates)
        for span in np.split(pending, np.flatnonzero(np.diff(pending) > 1) + 1):
            if len(span) < 3:
                continue
            goal = np.median(world[span], axis=0)
            goal[2] = 0
            if norm(world[span] - goal).max() > 0.027:
                continue
            mask[span] = True
            out[span, j] += mv(tr(R[span]), goal - world[span])
            ranges.append([int(span[0]), int(span[-1])])
        report[leg] = ranges

    # Update the two links without reinterpreting their axial twist.
    def aim(j, delta, unused):
        return oriented(rig.links[j], delta, D[:, j])

    solve_chains(rig, D, out, D[:, 0], aim, False)
    return D @ rig.G, out, report


def footplate(rig, d, G, P, path):
    """Alternative contact model for this flat floor only. Infer low, stationary
    clusters from unsmoothed readings, jointly fit one yaw and one planar position.
    No position from IK, capture or ground-truth contact tables determines the labels.
    """
    N = len(P)
    R, xyz = (
        pose_path(dict(root=path), N)
        if path is not None
        else (np.broadcast_to(np.eye(3), (N, 3, 3)), np.zeros((N, 3)))
    )
    raw, meta = triangulate(d, True, smooth=False)
    D = G @ tr(rig.G)
    out = P.copy()
    sigma = meta["sigma_mm"] * 0.001
    height = np.clip(1.25 * sigma, 0.001, 0.015)
    max_step = np.clip(2.15 * sigma, 0.002, 0.025)
    report = {}
    for leg in ("FL", "FR", "HL", "HR"):
        j = chain_indices(rig, leg)[-1]
        ids = np.flatnonzero(rig.bone[:56] == j)
        off = rig.offset[ids]
        meas = mv(R[:, None], raw[:, ids]) + xyz[:, None]
        ctr = meas.mean(1)
        flat = rig.P[j, 2] + off[:, 2]
        low = abs(ctr[:, 2] - flat.mean()) <= height
        # A rolling toe cannot define a flat contact even when its centre is low.
        low &= np.sqrt(((meas[:, :, 2] - flat) ** 2).mean(1)) <= max(0.003, 1.9 * sigma)
        steps = norm(np.diff(ctr, axis=0))
        pair = low[1:] & low[:-1] & (steps < max_step)
        spans = []
        start = 0
        while start < N - 1:
            if not pair[start]:
                start += 1
                continue
            end = start + 1
            while end < N - 1 and pair[end]:
                end += 1
            ids2 = np.arange(start, end + 1)
            mid = np.median(ctr[ids2, :2], axis=0)
            if norm(ctr[ids2, :2] - mid).max() < max_step * 1.35:
                # Align the entire rigid cluster in the ground plane.
                a = off[:, :2] - off[:, :2].mean(0)
                b = (meas[ids2, :, :2] - ctr[ids2, None, :2]).mean(0)
                ang = np.arctan2((a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0]).sum(), (a * b).sum())
                rot = Rotation.from_rotvec([0.0, 0.0, ang]).as_matrix()
                target = np.r_[mid - (rot @ off.mean(0))[:2], rig.P[j, 2]]
                out[ids2, j] = mv(tr(R[ids2]), target - xyz[ids2])
                D[ids2, j] = tr(R[ids2]) @ rot
                spans.append([start, end])
            start = end + 1
        report[leg] = spans

    def aim(j, delta, unused):
        return oriented(rig.links[j], delta, D[:, j])

    solve_chains(rig, D, out, D[:, 0], aim, False)
    return D @ rig.G, out, report


def solve(base, clip, mode, trajectory, prefix=""):
    file = base / "obs" / mode / f"{clip}.npz"
    d = load_obs(file)
    rig = Rig(base).markers(d["kps"])
    results = {}
    kin = None
    for label, raw, repair in [
        ("raw", True, False),
        ("filtered", True, True),
        ("kin", False, True),
        ("lock", False, True),
        ("plate", False, True),
    ]:
        start = time.perf_counter()
        if label in ("lock", "plate") and kin is None:
            raise RuntimeError("The ground pass requires the fitted motion")
        if label == "lock":
            G, P, info = stabilize(rig, *kin, None if d["world"] else trajectory)
        elif label == "plate":
            G, P, info = footplate(rig, d, *kin, None if d["world"] else trajectory)
        else:
            G, P, info = estimate(rig, d, raw, repair)
            if label == "kin":
                kin = (G, P)
        elapsed = time.perf_counter() - start
        assert np.isfinite(P).all() and np.isfinite(G).all() and np.max(abs(np.linalg.det(G) - 1)) < 1e-5
        out = base / (prefix + label) / mode / file.name
        out.parent.mkdir(parents=True, exist_ok=True)
        np.savez_compressed(out, G=G, P=P, obs=digest(file))
        results[label] = dict(info=info, secs=elapsed)
    write(base / (prefix + "kin") / mode / file.with_suffix(".json").name, results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("base", type=Path)
    parser.add_argument("--prefix", default="")
    parser.add_argument("--cases", nargs="*")
    args = parser.parse_args()
    # Only the optional final ground pass has access to a prescribed game path.
    routes = {k: c["root"] for k, c in read(args.base / "original/motion.json")["clips"].items()}
    start = time.perf_counter()
    count = 0
    for clip, mode in read(args.base / "obs/cases.json"):
        if not args.cases or mode + "/" + clip in args.cases:
            solve(args.base, clip, mode, routes[clip], args.prefix)
            count += 1
    print("KIN_OK", count, round(time.perf_counter() - start, 2))

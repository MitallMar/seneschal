"""Separate rotational excursion, travelling pivots and correlated controls."""

from tracks import LEGS, Rotation, act, norm, np, require, rv, tr


def diameter(m):
    """Furthest pair on SO(3), sign-independent, in degrees. Never combine unrelated xyz extrema."""
    q = Rotation.from_matrix(m.reshape(-1, 3, 3)).as_quat()
    lo = 1.0
    for i in range(0, len(q), 192):
        lo = min(lo, float(abs(q[i : i + 192] @ q[: i + 192].T).min()))
    return float(np.degrees(2 * np.arccos(np.clip(lo, 0.0, 1.0))))


def modes(x):
    """RMS along principal directions. These describe the sample, not the constraints."""
    return np.linalg.svd(x - x.mean(0), compute_uv=False) / np.sqrt(len(x))


def by_joint(p):
    return [diameter(p[:, j]) for j in range(p.shape[1])]


def ablate(p, omitted):
    """Remove chosen local translations, leave all rotations intact, measure final pad displacement."""
    change = np.zeros_like(p.pos)
    for j, k in enumerate(p.rig.names):
        parent = p.rig.parents[j]
        change[:, j] = change[:, parent]
        if k in omitted:
            change[:, j] -= act(p.rot[:, parent], p.slide[:, j])
    return norm(change[:, [p.rig.ix["Paw" + k] for k in LEGS]]) * 1000


def farthest(x, p):
    i, k = np.unravel_index(x.argmax(), x.shape)
    return [float(x[i, k]), p.clip, LEGS[k], i / 4]


def survey(rig):
    poses = list(rig.clips.values())
    A = np.vstack([p.local for p in poses])
    P = np.vstack([p.slide for p in poses])
    rot = rv(A)
    peak = norm(P).max(0) * 1000
    mobile = [k for k, x in zip(rig.names, peak) if x > 0.1 and k != "Pelvis"]
    require(set(mobile) == {"Lumbar", "Ribs", "Chest", "ArmL", "ArmR", "ThighL", "ThighR"}, "moving pivots")
    axes = rig.vector / norm(rig.vector)[:, None]
    data = {}
    for j, k in enumerate(rig.names):
        # Twist about the rest bone. Singular 180-degree swings are excluded explicitly.
        q = Rotation.from_matrix(A[:, j]).as_quat(canonical=True)
        s = q[:, :3] @ axes[j]
        require(np.hypot(s, q[:, 3]).min() > 0.01, "undefined twist")
        twist = np.degrees(2 * np.arctan2(s, q[:, 3]))
        d = rot[:, j]
        sdev = modes(d)
        data[k] = {
            "parent": rig.names[rig.parents[j]] if j else None,
            "slide_mm": float(peak[j]),
            "local_xyz_min_deg": d.min(0).tolist(),
            "local_xyz_max_deg": d.max(0).tolist(),
            "twist_deg": [float(twist.min()), float(twist.max())],
            "rms_deg": sdev.tolist(),
            "span_keys_deg": diameter(np.vstack([p.local[::4, j] for p in poses])),
            "slide_rms_mm": modes(P[:, j] * 1000).tolist(),
        }
    byclip = {}
    i = rig.ix
    for p in poses:

        def span_between(a, b, p=p):
            return diameter(tr(p.rot[:, i[a]]) @ p.rot[:, i[b]])

        reduction = {}
        for label, forbidden in (
            ("all", mobile),
            ("spine", ["Lumbar", "Ribs", "Chest"]),
            ("shoulder", ["ArmL", "ArmR"]),
            ("hip", ["ThighL", "ThighR"]),
        ):
            gap = ablate(p, forbidden)
            reduction[label] = {
                "peak": farthest(gap, p),
                "hold": farthest(np.where(p.hold, gap, 0), p),
                "over_5mm": int(((gap > 5) & p.hold).sum()),
                "held": int(p.hold.sum()),
            }
        byclip[p.clip] = {
            "span_deg": dict(zip(rig.names, by_joint(p.local))),
            "global_deg": dict(zip(rig.names, by_joint(p.rot))),
            "head_chest_deg": span_between("Chest", "Head"),
            "chest_pelvis_deg": span_between("Pelvis", "Chest"),
            "tail_pelvis_deg": span_between("Pelvis", "Tail3"),
            "without_slide": reduction,
        }
    total = {}
    for label in ("all", "spine", "shoulder", "hip"):
        rows = [v["without_slide"][label] for v in byclip.values()]
        total[label] = {k: max(v[k] for v in rows) for k in ("peak", "hold")}
        total[label].update({k: sum(v[k] for v in rows) for k in ("over_5mm", "held")})
    return {"joints": data, "clips": byclip, "no_slide": total}


def describe(stats, form):
    print(form, stats["no_slide"]["all"])
    for k in [
        "Pelvis",
        "Lumbar",
        "Ribs",
        "Chest",
        "Neck",
        "Head",
        "Jaw",
        "Tail0",
        "Tail1",
        "Tail3",
        "ScapR",
        "ArmR",
        "RadiusR",
        "CarpusR",
        "ThighR",
        "ShinR",
        "TarsusR",
    ]:
        d = stats["joints"][k]
        x = [stats["clips"][c]["span_deg"][k] for c in ("walk", "trot", "run", "alert", "strike")]
        print(k, np.round(x + [d["span_keys_deg"], *d["rms_deg"]], 1).tolist())
    for k in ("head_chest_deg", "chest_pelvis_deg", "tail_pelvis_deg"):
        print(
            k,
            np.round(
                [stats["clips"][c][k] for c in ("walk", "trot", "run", "alert", "strike")], 1
            ).tolist(),
        )

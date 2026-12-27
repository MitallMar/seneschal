"""Obtain compact relations from three cycles. Verify with other clips and the actual generator."""

from tracks import B2G, GAITS, Rotation, act, norm, np, require, rotate


def decode(rig, c, undo_roll=True):
    p = rig.clips[c]
    R = B2G.T @ p.rot[::4] @ B2G
    pre = np.broadcast_to(np.eye(3), (len(R), 3, 3))
    if c == "fall" and undo_roll:
        # In this specific clip twist and bank of the thorax before collapse are zero.
        # Its transverse axis identifies the common rotation. Linear combinations cancel the translation.
        e = R[:, rig.ix["Chest"], :, 0]
        pre = rotate([0.0, 1.0, 0.0], -np.arctan2(-e[:, 2], e[:, 0]))

    def pos(j):
        return act(pre, p.pick(j)[::4] @ B2G) - rig.rest[rig.ix[j]] @ B2G

    hip, L, M, C = [pos(j) for j in ("Pelvis", "Lumbar", "Ribs", "Chest")]
    u = L - 0.65 * hip - 0.35 * C
    v = M - (2 / 7) * hip - (5 / 7) * C

    def xyz(name):
        return Rotation.from_matrix(pre @ R[:, rig.ix[name]]).as_euler("xyz", degrees=True)

    tail = np.stack([xyz("Tail" + str(i)) for i in range(4)], 1)
    estimate = tail[:, 0:1] + (tail[:, 3:4] - tail[:, 0:1]) * np.arange(4)[None, :, None] / 3
    # Roll about the forward axis is common along the tail. It belongs to the pelvic control.
    estimate[:, :, 1] = tail[:, 0:1, 1]
    neck = np.column_stack((xyz("Chest")[:, 1], xyz("Head")[:, 1], xyz("Neck")[:, 1]))
    return u, v, neck, tail - estimate


def identify(n):
    s = np.linalg.svd(n[:, :2], compute_uv=False)
    weights = np.linalg.lstsq(n[:, :2], n[:, 2], rcond=None)[0]
    return {
        "singular": s.tolist(),
        "conditioning": float(s[0] / s[1]),
        "weights": weights.tolist(),
        "informative": bool(s[1] / s[0] > 0.001),
    }


def verify(rigs):
    base = rigs["Hound"]
    a, b, n, _ = (np.vstack(v) for v in zip(*(decode(base, c) for c in GAITS)))
    gain = float((a[:, 2] @ b[:, 2]) / (a[:, 2] @ a[:, 2]))
    gait_only = identify(n)
    with_look = identify(np.vstack([n, decode(base, "alert")[2]]))
    require(not gait_only["informative"] and with_look["informative"], "neck control observability")
    weights = np.array(with_look["weights"])
    challenge = decode(base, "interrupt")[2]
    for data in (gait_only, with_look):
        data["interrupt_deg"] = float(np.max(abs(challenge[:, :2] @ data["weights"] - challenge[:, 2])))
    left = decode(rigs["Flanker"], "flankLeft")
    x, y = left[0][:, 0], left[1][:, 0]
    lateral = float((x @ y) / (x @ x))

    def measure(data):
        u, v, n, t = data
        spine = v - u * gain
        fixed = v - u * np.array([lateral, 0.0, gain])
        return {
            "n": len(v),
            "plain_mm": float(norm(spine).max() * 1000),
            "sagittal_only_mm": float(norm(v - u * np.array([0.0, 0.0, gain])).max() * 1000),
            "sideways_mm": float(abs(u[:, 0]).max() * 1000),
            "with_arc_mm": float(norm(fixed).max() * 1000),
            "neck_deg": float(np.max(abs(n[:, :2] @ weights - n[:, 2]))),
            "tail_deg": float(np.max(abs(t))),
        }

    results = {k: {c: measure(decode(r, c)) for c in r.clips} for k, r in rigs.items()}
    plain = {k: measure(decode(r, "fall", False)) for k, r in rigs.items()}
    held = [z for k, m in results.items() for c, z in m.items() if not (k == "Hound" and c in GAITS)]
    worst = {
        k: max(row[k] for row in held)
        for k in ("plain_mm", "sagittal_only_mm", "with_arc_mm", "neck_deg", "tail_deg")
    }
    require(abs(gain - 0.83) < 0.0001 and abs(lateral - 64 / 87) < 0.0001, "spine recovery")
    require(
        worst["neck_deg"] < 0.0002 and worst["tail_deg"] < 0.0002 and worst["with_arc_mm"] < 0.002,
        "trunk recovery",
    )
    return {
        "vertical": gain,
        "neck": weights.tolist(),
        "lateral": lateral,
        "other_clips": len(held),
        "worst": worst,
        "gait_only": gait_only,
        "with_look": with_look,
        "without_roll_correction": plain,
        "results": results,
    }

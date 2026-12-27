"""How much kinematic evidence survived the synthetic three-view experiment? No new training."""

from tracks import (
    B2G,
    LEGS,
    act,
    capture,
    homogeneous,
    norm,
    np,
    require,
    rotate,
    rv,
    skin,
    tr,
)


def quant(a):
    return {"median": float(np.median(a)), "p95": float(np.percentile(a, 95)), "peak": float(np.max(a))}


def sensitivity(rig, p):
    """Spin forearm around the line joining its two pivots. Compensate in the next local rotation."""
    j = rig.ix["RadiusR"]
    k = rig.ix["CarpusR"]
    require(np.flatnonzero(rig.parents == j).tolist() == [k], "forearm children")
    g = rig.g
    t = 20 / 60 if rig.kind != "Matron" else 30 / 60
    pose = g.forward("run", [t])[0]
    pin = pose[j, :3, 3]
    axis = pose[k, :3, 3] - pin
    r = rotate(axis / norm(axis), np.radians(30.0))
    alter = pose.copy()
    alter[j] = homogeneous(r, pin - r @ pin) @ pose[j]
    original = np.linalg.inv(pose[j]) @ pose[k]
    updated = np.linalg.inv(alter[j]) @ alter[k]
    require(
        norm(original[:3, 3] - updated[:3, 3]) < 1e-6
        and np.max(abs(alter[:, :3, 3] - pose[:, :3, 3])) < 1e-6,
        "center twist",
    )
    v, i, w, _ = g.geometry()
    mask = ((i == j) & (w > 0.01)).any(1)
    trial = skin(v[mask], i[mask], w[mask], np.stack([pose, alter]) @ g.bind)
    return {
        "deg": 30.0,
        "vertex_mm": quant(norm(trial[0] - trial[1]) * 1000),
        "centers_mm": float(norm(alter[:, :3, 3] - pose[:, :3, 3]).max() * 1000),
        "child_offset_mm": float(norm(original[:3, 3] - updated[:3, 3]) * 1000),
        "vertices": int(mask.sum()),
    }


def audit(rig):
    kind, b = rig.kind, rig.order
    p = rig.clips["run"]
    with capture(kind, "run") as z, capture(kind, "rotation") as R:
        require(list(z["names"][b]) == rig.names, "keypoint order")
        ref = z["heads"][:, b] @ B2G.T
        orientation = B2G @ R["G"][:, b]
    deg = norm(rv(tr(orientation) @ p.rot[::4] @ rig.neutral[:, :3, :3]))
    check = norm(ref - p.pos[::4]) * 1000
    require(check.max() < 0.01 and deg.max() < 0.002, "Blender-GLB cross check")
    result = {
        "agreement_mm": float(check.max()),
        "agreement_deg": float(deg.max()),
        "keys": len(ref),
        "twist": sensitivity(rig, p),
    }
    for label in ("joint", "edge"):
        with capture(kind, label) as z:
            pos = z["P"][:, b] @ B2G.T
            rot = B2G @ z["G"][:, b]
        err = norm(pos - ref) * 1000
        local = tr(rot[:, rig.parents]) @ rot
        expected = tr(orientation[:, rig.parents]) @ orientation
        omega = norm(rv(tr(expected) @ local))
        absolute = norm(rv(tr(orientation) @ rot))
        output = {
            "center_mm": quant(err[:, 1:]),
            "absolute_deg": quant(absolute[:, 1:]),
            "local_deg": quant(omega[:, 1:]),
        }
        clusters = {
            "front": ["CarpusL", "CarpusR", "PawFL", "PawFR"],
            "hind": ["ShinL", "ShinR", "TarsusL", "TarsusR"],
            "look": ["Neck", "Head"],
            "spine": ["Lumbar", "Ribs", "Chest"],
            "tail": ["Tail" + str(k) for k in range(4)],
        }
        output["by_group"] = {
            k: quant(omega[:, [rig.ix[x] for x in group]]) for k, group in clusters.items()
        }
        pads = {}
        for j, k in enumerate(LEGS):
            i = rig.ix["Paw" + k]
            d = rot[:, i] @ rig.neutral[i, :3, :3].T
            pad = pos[:, i] + act(d, np.asarray(rig.book["paw_rest"][k]) - rig.rest[i])
            pad[:, [0, 2]] += p.path[::4, :2]
            on = pad[p.hold[::4, j]]
            pads[k] = {
                "drift_mm": float(norm(on - on[0]).max() * 1000),
                "height_mm": float(abs(on[:, 1]).max() * 1000),
                "peak_error_mm": float(norm(pad - p.pad[::4, j]).max() * 1000),
            }
        output["pads"] = pads
        result[label] = output
    return result

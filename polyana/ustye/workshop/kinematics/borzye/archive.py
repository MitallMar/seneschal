"""Group repeated channels, measure the iterations and challenge the original solver."""

import json
import subprocess as sp

from reach import unit
from tracks import (
    B2G,
    GAITS,
    GLB,
    HERE,
    act,
    angle,
    digest,
    key,
    loaded,
    norm,
    np,
    read,
    require,
    rotate,
)


def signatures(g, motion):
    """Fingerprint all numeric channels by target, not by accessor ID or file path."""
    rig = [g.names, g.parent, digest(g.bind), digest(g.forward())]
    require(len(g.names) == 32 and set(g.clips) == set(motion["clips"]), "history")
    require(np.max(np.abs(g.forward() @ g.bind - np.eye(4))) < 1e-5, "rest inverse")
    out = {}
    for c, a in g.clips.items():
        rows = []
        for ch in a["channels"]:
            target = ch["target"]
            samp = a["samplers"][ch["sampler"]]
            rows.append(
                [
                    g.nodes[target["node"]]["name"],
                    target["path"],
                    samp.get("interpolation", "LINEAR"),
                    digest(g.array(samp["input"])),
                    digest(g.array(samp["output"])),
                ]
            )
        r = motion["clips"][c]
        out[c] = key([rig, sorted(rows), r["root"], r["contacts"]])
    return out


def history():
    data = {}
    groups, sets = {}, {}
    for tag, pair in loaded(True).items():
        g, b = GLB(pair[0]), read(pair[1])
        ids = signatures(g, b)
        unique = key(ids)
        if unique not in sets:
            sets[unique] = tag
        for c, signature in ids.items():
            groups.setdefault(signature, []).append([tag, c])
        run = b["clips"]["run"]
        t = np.arange(round(run["duration"] * 240) + 1) / 240
        sk = g.forward("run", t)
        a = sk[..., :3, 3][:, [g.names.index(n + "R") for n in ("Arm", "Radius", "Carpus", "PawF")]]
        v = np.diff(a, axis=1)
        bend = angle(v[:, 1], v[:, 2])
        data[tag] = {
            "clips": len(ids),
            "group": sets[unique],
            "run": ids["run"],
            "tracks": ids,
            "wrist_deg": [float(bend.min()), float(bend.max())],
            "samples": len(t),
        }

    def changes(before, after):
        a, b = (data[k]["tracks"] for k in (before, after))
        return sorted(k for k in (a.keys() | b.keys()) if a.get(k) != b.get(k))

    diff = changes("DI-0001@v10", "DI-0001@v11")
    require(diff == sorted(["run", "start", "stop", "runTrot", "trotRun"]), "v11 track count")
    return {
        "pairs": len(data),
        "sets": len(sets),
        "distinct": len(groups),
        "total": sum(d["clips"] for d in data.values()),
        "runs": len({d["run"] for d in data.values()}),
        "changed": diff,
        "data": data,
    }


def blender_probe(exe, rank=False):
    extra = ["--", "--rank"] if rank else []
    prefix = "BORZYE_RANK " if rank else "BORZYE_ORDER "
    result = sp.run(
        [
            str(exe),
            "--background",
            "--factory-startup",
            "--disable-autoexec",
            "--python-exit-code",
            "1",
            "--python",
            str(HERE / "order_probe.py"),
            *extra,
        ],
        capture_output=True,
        timeout=100,
        check=False,
        creationflags=getattr(sp, "CREATE_NO_WINDOW", 0),
    )
    log = result.stdout.decode("utf8", "replace")
    if result.returncode or "Traceback" in log or b"Traceback" in result.stderr:
        raise RuntimeError(log[-550:] + result.stderr.decode("utf8", "replace")[-550:])
    (answer,) = [l.split(" ", 1)[1] for l in log.splitlines() if l.startswith(prefix)]
    return json.loads(answer)


def ranks(exe):
    z = blender_probe(exe, True)
    require(len(z["results"]) == 28, "rank sample")
    for r in z["results"]:
        require(len(r["joints"]) == 32, "bone ranks")
        for name, j in r["joints"].items():
            require(
                j["locked"][1] <= j["joint"][1] <= j["rotation"][1] + j["offset"][1],
                "relative rank " + name,
            )
        require(r["joints"]["Jaw"]["rotation"] == [1, 1, 1], "jaw control")
        require(r["joints"]["Root"]["joint"] == [0, 0, 0], "external route")
        contacts = len(r["held"])
        require(r["all"] == [51] * 3 and r["centers"] == [35] * 3, "rank changed")
        require(
            r["locked"] == [51 - 6 * contacts] * 3
            and r["markers"]["point_free"] == [51 - 3 * contacts] * 3,
            "contact Jacobian",
        )
        for label, n in {"pads": 43, "toes": 47, "face": 50}.items():
            require(r["markers"]["extra"][label] == [n] * 3, "extra landmarks")
    return z


def order(rig, exe):
    """Match the isolated Blender probe against all six hind landmarks in the final GLB."""
    z = blender_probe(exe)
    landmark = z["joints"]
    ix = [rig.ix[n] for n in landmark]
    fields = {
        "replay": ("old", "glb"),
        "swap": ("swapped", "old"),
        "change": ("fixed", "old"),
        "corrected_swap": ("reversed", "fixed"),
        "lift": ("lift", "old"),
        "corrected_lift": ("lift_fixed", "fixed"),
    }
    total = 0
    results = {}
    for c, d in z["clips"].items():
        a = {k: np.asarray(v) for k, v in d.items()}
        a["glb"] = rig.clips[c].pos[::4, ix, :] @ B2G
        require(a["glb"].shape == a["old"].shape, c)
        total += len(a["old"])
        row = results[c] = {}
        for label, (left, right) in fields.items():
            gap = norm(a[left] - a[right]) * 1000
            i, j = np.unravel_index(gap.argmax(), gap.shape)
            row[label] = {
                "mm": float(gap[i, j]),
                "frame": int(i),
                "bone": landmark[j],
                "over_1mm": int(np.sum(gap.max(1) > 1)),
                "pad_pivot_mm": float(gap[:, 4:].max()),
            }
    worst = {k: max((r[k]["mm"], c) for c, r in results.items()) for k in fields}
    require(total == 1305 and len(results) == 24 and worst["replay"][0] < 0.001, "mechanism replay")
    require(worst["corrected_swap"][0] < 0.001 and worst["corrected_lift"][0] < 0.001, "independence")
    require(results["run"]["swap"]["mm"] > 160 and results["run"]["lift"]["mm"] > 13, "order control")
    return {
        "clips": len(results),
        "keys": total,
        "joints": landmark,
        "worst": worst,
        "changed_clips": sum(r["swap"]["mm"] > 1 for r in results.values()),
        "rear_first": z["rear_first"],
        "data": results,
    }


def rear_model(rig, leg, c, before):
    """Rebuild the hock two ways from exported endpoints, never reading its animated position as input."""
    p = rig.clips[c]
    scale = rig.book.get("scale_baked", 1.0)

    def body(v):
        return (v @ B2G) / scale

    def ray(key):
        # v11 changed the front reach in post-production. The generator saw the pre-edit mark.
        q = before.clips[c] if before and key == "FR" else p
        x = q.chain(key)[::4]
        return body(x[:, 3] - x[:, 0])

    O, _, H, B, _ = body(p.chain(leg)[::4]).transpose(1, 0, 2)
    part = [rig.ix[k + leg[1]] for k in ("Thigh", "Shin", "Tarsus", "PawH")]
    u, k, h, b = body(rig.rest[part])
    a0, b0, l = norm(k - u), norm(h - k), norm(b - h)

    def smooth(x):
        x = np.clip(x, 0, 1)
        return x * x * (3 - 2 * x)

    rel = B - b
    swing = np.clip(rel[:, 1], -0.45, 0.45)
    lift, fold = np.clip(rel[:, 2] / 0.25, 0, 1), smooth(rel[:, 2] / 0.12)
    line = B - O

    def calc(direction):
        pitch = swing * 94 - lift * 16 + fold * smooth((direction[:, 2] + 0.69) / 0.31) * 37
        q = rotate([0, 1, 0], np.clip(-line[:, 0] * 1.24, -0.39, 0.39)) @ rotate(
            [1, 0, 0], np.radians(pitch)
        )
        hv = act(q, b - h)
        alpha = (0.87 * smooth((norm(line - hv) - a0 - b0 + 0.109) / 0.104))[:, None]
        return B - unit((1 - alpha) * hv + alpha * unit(line) * l) * l

    prev = ray("FR" if leg == "HL" else "HL")
    return norm(H - calc(line)) * 1000 * scale, norm(H - calc(prev)) * 1000 * scale


def origins(rigs, before):
    results = {}
    for k, r in rigs.items():
        a, b = np.hstack(
            [
                np.vstack(rear_model(r, leg, c, before if k == "Hound" else None))
                for c in GAITS
                for leg in ("HL", "HR")
            ]
        )
        a_wins = int(((a < 0.01) & (b > 1)).sum())
        b_wins = int(((b < 0.01) & (a > 1)).sum())
        require(min(a.max(), b.max()) < 0.001 and max(a_wins, b_wins) > 100, "rear hypothesis")
        results[k] = {
            "n": len(a),
            "own_max_mm": float(a.max()),
            "previous_max_mm": float(b.max()),
            "own_unique": a_wins,
            "previous_unique": b_wins,
        }
    return results

"""Aggregate independent in-engine observations and write review cases for Kinematics."""

from pathlib import Path
import os

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import sys
import csv
import json
import numpy as np
from collections import Counter

HERE = Path(__file__).parent.resolve()
sys.path.insert(0, str(HERE))
from studio import read, write, digest, Rig, CORE, TESTS, C, tr, norm, pose_path, load_obs
from pack import METHODS
from evaluate import apply, angle
from episodes import intervals, ticks, CONTROLS


def reduce_runs(runs):
    data = {}
    for k in (
        "marker_mm",
        "key_marker_mm",
        "elbow_mm",
        "wrist_mm",
        "tip_mm",
        "angle_deg",
        "check_px",
        "fit_px",
    ):
        data[k] = [float(np.median([d[k][1] for d in runs])), max(d[k][2] for d in runs)]
    for k in ("drift_mm", "sole_mm", "below_mm"):
        values = [x[k] for x in runs]
        data[k] = [float(np.median(values)), max(values)]
    data["order"] = sum(y["order"] for y in runs)
    data["samples"] = sum(x["ticks"] * 2 for x in runs)
    data["flags"] = {
        k: dict(sum((Counter(d["flags"][k]) for d in runs), Counter()))
        for k in ("present", "kept", "new", "gone")
    }
    data["unreachable"] = sum("failed" in b for d in runs for b in d["arms"].values())
    data["worst_length"] = max(b["length_mm"] for d in runs for b in d["arms"].values())
    return data


def join_checks(base, archive):
    """Remove prescribed route once, compare endpoint poses of each compatible pair."""
    root = base / "logs" / read(base / "measure/coverage.json")["source"]
    header = read(root / "skin.json")
    motion = read(base / "original/motion.json")["clips"]
    joins = read(archive / "50-trials/Hound02/binds.json")["joins"]
    assert len(joins) == 457 and len({(a, b) for a, b, *_ in joins}) == 457
    H = np.memmap(root / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)
    rig = Rig(base)
    ix = [header["names"].index(j) for j in rig.names]
    summary = {}
    for label in ["ref", *METHODS]:
        pairs = []
        poses = {}
        for clip, c in motion.items():
            first, n = header["clips"]["clean/" + clip + "/" + label]
            m = H[[first, first + n - 1]]
            path, T = pose_path(c, 2)
            xyz = apply(m, ix, rig.P @ C.T)
            body = (xyz @ C - T[:, None]) @ path
            basis = tr(path[:, None]) @ C.T @ tr(m[:, ix, :3]) @ C
            poses[clip] = (body[:, 1:], basis[:, 1:])
        for a, b, *_ in joins:
            pos = norm(poses[a][0][1] - poses[b][0][0]) * 1000
            deg = angle(poses[a][1][1], poses[b][1][0])
            pairs.append(
                dict(
                    a=a,
                    b=b,
                    mm=float(pos.max()),
                    deg=float(deg.max()),
                    gap_bone=rig.names[pos.argmax() + 1],
                    angle_bone=rig.names[deg.argmax() + 1],
                )
            )
        write(base / f"trials/joins-{label}.json", pairs)
        summary[label] = dict(
            pairs=len(pairs),
            over=sum(v["mm"] > 1.0 or v["deg"] > 0.5 for v in pairs),
            max_pos=max(pairs, key=lambda v: v["mm"]),
            max_angle=max(pairs, key=lambda v: v["deg"]),
            loops=[v for v in pairs if v["a"] == v["b"] and v["a"] in ["walk", "run", "trot"]],
        )
    return summary


def runs_of(mask, loop):
    s = intervals(mask, loop)
    restored = np.zeros(len(mask), dtype=np.int32)
    for start, end, value in s:
        for i in ticks(start, end, len(mask)):
            assert not restored[i]
            restored[i] = value
    assert np.array_equal(mask, restored)
    return s


def summarize(base, archive):
    bench = base / "Stand/data"
    paths = read(base / "obs/cases.json")
    measured = base / "measure"
    cov = read(measured / "coverage.json")
    assert cov["sets"] == 33 + len(METHODS) * len(paths)
    db = {}
    dossiers = []
    cases = []
    episodic = {}
    controls = 0
    code = read(bench / "index.json")
    assert code["methods"] == METHODS
    for name, mode in paths:
        folder = measured / mode / name
        obsfile = base / "obs" / mode / f"{name}.npz"
        packet = load_obs(obsfile)
        meta = code["cases"][mode][name]
        assert meta["id"] == digest(obsfile)
        ui = read(bench / mode / f"{name}.json")
        ordered = (["ref"] if mode == "clean" else []) + METHODS
        timeline = {}
        for key in ordered:
            d = read(folder / (key + ".json"))
            assert d["obs"] == meta["id"] and [d["clip"], d["mode"], d["method"]] == [name, mode, key]
            db[mode, name, key] = d
            assert d["ticks"] == (len(packet["seconds"]) - 1) * 4 + 1
            cases.append(
                dict(
                    clip=name,
                    experiment=mode,
                    method=key,
                    frames=meta["keys"],
                    samples=d["ticks"],
                    marker_p95_mm=d["marker_mm"][1],
                    joint_angle_p95_deg=d["angle_deg"][1],
                    elbow_max_mm=d["elbow_mm"][2],
                    wrist_max_mm=d["wrist_mm"][2],
                    toe_max_mm=d["tip_mm"][2],
                    drift_max_mm=d["drift_mm"],
                    sole_max_mm=d["sole_mm"],
                    order=d["order"],
                    inherited=d["flags"]["kept"]["total"],
                    added=d["flags"]["new"]["total"],
                    removed=d["flags"]["gone"]["total"],
                )
            )
            with np.load(folder / (key + ".npz")) as file:
                flags = file["flags"]
                original = file["baseline"]
                marker = file["marker"]
                row = np.array(ui[key]["rows"])
                assert row.shape == (d["ticks"], 12)
                assert np.array_equal(row[:, 7:9], flags)
                assert abs(row[:, 0] - marker.max(1)).max() < 0.000051
                assert d["flags"] == ui[key]["flags"]
                timeline[key] = (flags, file["fore"], file["drift"], file["pairs"])
            for j, side in enumerate("LR"):
                entry = mode + "/" + name + "/" + key + "/" + side
                episodic[entry] = {
                    state: runs_of(v[:, j], d["loop"])
                    for state, v in [
                        ("kept", flags & original),
                        ("new", flags & ~original),
                        ("gone", original & ~flags),
                    ]
                }
                if key == "ref":
                    for c, s, f, expected in CONTROLS:
                        if c == name and s == side:
                            assert flags[int(f * 4), j] == expected
                            controls += 1
        # Compare each intervention separately, recording both gains and regressions.
        missing = [packet["kps"][int(j)][0] for j in np.flatnonzero((packet["conf"] == 0).any((0, 1)))]
        for before, after in [("raw", "filtered"), ("filtered", "kin"), ("kin", "lock"), ("kin", "plate")]:
            for j, side in enumerate("LR"):
                b, e, bd, bc = timeline[before]
                a, f, ad, ac = timeline[after]
                for field, old, new in [
                    ("wrist", e[:, j, 2], f[:, j, 2]),
                    ("elbow", e[:, j, 1], f[:, j, 1]),
                    ("drift", bd[:, j], ad[:, j]),
                ]:
                    for direction in (1, -1):
                        impact = direction * (old - new)
                        i = int(impact.argmax())
                        if impact[i] < 0.1:
                            continue
                        dossiers.append(
                            dict(
                                clip=name,
                                test=mode,
                                views=packet["views"],
                                hidden=missing,
                                from_stage=before,
                                to_stage=after,
                                side=side,
                                frame=i / 4,
                                field=field,
                                before_mm=round(float(old[i]), 4),
                                after_mm=round(float(new[i]), 4),
                                gain_mm=round(float(old[i] - new[i]), 4),
                                original_flags=int(original[i, j]),
                                before_flags=int(b[i, j]),
                                after_flags=int(a[i, j]),
                                pairs_before=int(bc[i, j]),
                                pairs_after=int(ac[i, j]),
                                new_intersection=bool(a[i, j] & 3 and not b[i, j] & 3),
                            )
                        )
                for status, window in [
                    ("appeared", (a[:, j] & 3 != 0) & (b[:, j] & 3 == 0)),
                    ("cleared", (a[:, j] & 3 == 0) & (b[:, j] & 3 != 0)),
                ]:
                    for start, end, _ in runs_of(window, db[mode, name, after]["loop"]):
                        i = start
                        dossiers.append(
                            dict(
                                clip=name,
                                test=mode,
                                views=packet["views"],
                                hidden=missing,
                                from_stage=before,
                                to_stage=after,
                                side=side,
                                frame=i / 4,
                                end=end / 4,
                                field="intersection",
                                status=status,
                                original_flags=int(original[i, j]),
                                before_flags=int(b[i, j]),
                                after_flags=int(a[i, j]),
                                wrist_before_mm=round(float(e[i, j, 2]), 4),
                                wrist_after_mm=round(float(f[i, j, 2]), 4),
                                pairs_before=int(bc[i, j]),
                                pairs_after=int(ac[i, j]),
                                new_intersection=status == "appeared",
                            )
                        )
    assert controls == 4
    assert sum(x["ticks"] for x in db.values()) == cov["ticks"]
    by_group = {}
    allnames = [name for name, mode in paths if mode == "clean"]
    for group in ["all", *TESTS]:
        mode = "clean" if group == "all" else group
        names = allnames if group == "all" else CORE
        by_group[group] = {
            k: reduce_runs([db[mode, n, k] for n in names])
            for k in (["ref", *METHODS] if mode == "clean" else METHODS)
        }
    reference = by_group["all"]["ref"]
    assert reference["samples"] == 13450
    assert [reference["flags"]["present"][k] for k in ["bend", "cross", "both", "total"]] == [
        215,
        418,
        90,
        543,
    ]
    sections = sum(len(x["kept"]) for k, x in episodic.items() if "/ref/" in k)
    assert sections == 40
    precision = {k: max(v[k] for v in db.values()) for k in ("import_mm", "import_deg", "archive_matrix")}
    out = base / "trials"
    report = dict(
        groups=by_group,
        precision=precision,
        controls=controls,
        episodes=sections,
        checks=len(db),
        poses=cov["ticks"],
        joins=join_checks(base, archive),
    )
    write(out / "results.json", report)
    write(out / "intervals.json", episodic)
    with (out / "handoff.jsonl").open("w", encoding="utf-8") as fp:
        for item in dossiers:
            fp.write(json.dumps(item, ensure_ascii=False, allow_nan=False) + "\n")
    with (out / "cases.csv").open("w", encoding="utf-8-sig", newline="") as fp:
        writer = csv.DictWriter(fp, fieldnames=cases[0])
        writer.writeheader()
        writer.writerows(cases)
    print("REPORT_OK", len(db), controls, sections, len(dossiers), precision)
    print(
        "joins",
        [
            (lab, v["over"], round(v["max_pos"]["mm"], 3), round(v["max_angle"]["deg"], 3))
            for lab, v in report["joins"].items()
        ],
    )


if __name__ == "__main__":
    summarize(Path(sys.argv[1]), Path(sys.argv[2]))

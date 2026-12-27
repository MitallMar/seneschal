"""Aggregate without counting identical controls twice. Preserve all instances in measure/."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.resolve()))
from common02 import np, read, write, digest, quant, arrayfile, CLIPS
from series import methods
from observations import MODES
from evaluate import mask_report
from asymmetry import decision
import csv
import json

CASES = [("v10", c) for c in CLIPS] + [("v11", "run")]
VARS = (
    "centres",
    "degrees",
    "local_deg",
    "wrist",
    "reach",
    "marker",
    "arms",
    "drift",
    "flags",
    "below",
    "stance",
    "step",
    "surface",
    "surface_max",
    "length",
    "pairs",
    "feet",
)


def load(root, v, c, m, k):
    folder = root / "measure" / v / c
    return arrayfile(folder / "ref.npz" if k == "ref" else folder / m / (k + ".npz"))


def concatenate(group):
    return {f: np.concatenate([x[f] for x in group]) for f in VARS}


def key(v, m, c, k):
    return "/".join([v, m, c, k])


def run_values(seq, ref):
    bend = seq["wrist"][:, 1]
    reach = seq["reach"][:, 1]
    peak = int(reach.argmax())
    b_peak = int(bend.argmax())
    max_reach = ref["reach"][:, 1].argmax()
    lead = abs(peak - max_reach)
    return dict(
        angle_min=float(bend.min()),
        angle_max=float(bend.max()),
        max_bend=b_peak / 4,
        max_reach=float(reach.max()),
        at=peak / 4,
        frame3=float(reach[12]),
        peak_shift=float(min(lead, len(reach) - 1 - lead) / 4),
        wrist_R=quant(abs(bend - ref["wrist"][:, 1])),
        wrist_L=quant(abs(seq["wrist"][:, 0] - ref["wrist"][:, 0])),
        heel=quant(seq["centres"][:, 17]),
        flags=np.count_nonzero(seq["flags"], axis=0),
        drift_R=float(seq["drift"][:, 1].max()),
    )


def analyze(root):
    results = read(root / "trials/results.json")
    joins = read(root / "trials/joins.json")
    ref = [load(root, v, c, "native", "ref") for v, c in CASES]
    original = concatenate(ref)
    assert np.allclose(ref[0]["wrist"][[83, 12, 36], 1], [67.71, 54.22, 34.16], atol=0.02)
    assert np.allclose(ref[-1]["wrist"][[83, 12, 36], 1], [12.08, 12, 12], atol=0.02)
    assert np.max(abs(ref[0]["arms"][:, 0] - ref[-1]["arms"][:, 0])) < 1e-5
    totals = {}
    comparison = {}
    pairs = {}

    handoff = []
    episodes = []

    coverage = read(root / "trials/coverage.json")
    source = root / "logs" / coverage["game"]
    assert coverage["sha"] == digest(source / "skin.bin")
    h = read(source / "skin.json")
    matrices = np.memmap(source / "skin.bin", dtype="<f4", mode="r").reshape(-1, 32, 4, 3)

    for mode in ("native", *MODES):
        for method in ["ref"] if mode == "native" else methods(mode):
            id = mode + "/" + method
            cases = [load(root, v, c, mode, method) for v, c in CASES]
            rec = [results[key(v, mode, c, method)] for v, c in CASES]
            # Both versions' four controls must be identical throughout playback.
            for c in CLIPS[1:]:
                chunks = []
                for v in ("v10", "v11"):
                    i, n = h["clips"][key(v, mode, c, method)]
                    chunks.append(matrices[i : i + n])
                assert np.max(abs(chunks[0] - chunks[1])) < 1e-5, (mode, method, c)
            group = concatenate(cases)
            score = decision(cases[0], cases[-1], ref[0], ref[-1])
            score.update(
                v10=run_values(cases[0], ref[0]),
                v11=run_values(cases[-1], ref[-1]),
                phase10=rec[0]["phase"],
                phase11=rec[-1]["phase"],
            )
            score["pass_timing"] = all(
                row["peak_shift"] <= 2
                and "R" in phase["events"]
                and abs(phase["events"]["R"]["first"] - 9) <= 2
                for row, phase in ((score["v10"], score["phase10"]), (score["v11"], score["phase11"]))
            )
            comparison[id] = score

            for ver in ("v10", "v11"):
                jt = joins[ver + "/" + id]
                over = [p for p in jt if p["mm"] > 1 or p["deg"] > 0.5]
                pairs[ver + "/" + id] = dict(
                    n=len(jt),
                    over=len(over),
                    mm=max(p["mm"] for p in jt),
                    deg=max(p["deg"] for p in jt),
                    run=next((p for p in jt if p["a"] == p["b"] == "run"), None),
                )
            acceptable = []
            for row, seq, truth, (v, c) in zip(rec, cases, ref, CASES):
                a = row["centres"][1] <= 50 and row["angles"][0] <= 10
                acceptable.append(a)
                if method != "ref":
                    for s in range(2):
                        # Reversible records with exact bit masks at quarter frames.
                        before = truth["flags"][:, s]
                        after = seq["flags"][:, s]
                        code = before * 8 + after
                        changes = np.flatnonzero(np.diff(code)) + 1
                        for span in np.split(np.arange(len(code)), changes):
                            lo, hi = int(span[0]), int(span[-1])
                            if code[lo] == 0:
                                continue
                            handoff.append(
                                dict(
                                    key=row["key"],
                                    side="LR"[s],
                                    ticks=[lo, hi],
                                    original=int(before[lo]),
                                    result=int(after[lo]),
                                    peak_pairs=int(seq["pairs"][span, s].max()),
                                    peak_error=float(seq["centres"][span, 12 + 5 * s].max()),
                                )
                            )
            flags = mask_report(group["flags"], original["flags"])
            totals[id] = dict(
                centres=quant(group["centres"]),
                keys=quant(np.concatenate([s["centres"][::4] for s in cases])),
                between=quant(
                    np.concatenate([s["centres"][np.arange(len(s["centres"])) % 4 != 0] for s in cases])
                ),
                deg=quant(group["degrees"]),
                local_deg=quant(group["local_deg"]),
                marker=quant(group["marker"]),
                wrist_error=quant(abs(group["wrist"] - original["wrist"])),
                drift=float(group["drift"].max()),
                floor=float(group["below"].min()),
                stance=float((abs(group["below"]) * group["stance"]).max()),
                jump=float(group["step"].max()),
                length=float(group["length"].max()),
                surface=quant(group["surface"]),
                flags=flags,
                ticks=len(group["flags"]),
                acceptable=acceptable,
                key_mm=max(x["key_mm"] for x in rec),
                key_deg=max(x["key_deg"] for x in rec),
            )
            if method in ("raw", "filtered", "kin", "joint", "stock", "edge", "plant"):
                for index, (v, c) in enumerate(CASES):
                    if method == "raw":
                        continue
                    src = {
                        "stock": "kin",
                        "filtered": "raw",
                        "kin": "filtered",
                        "joint": "kin",
                        "edge": "joint",
                        "plant": "edge",
                    }[method]
                    before = load(root, v, c, mode, src)
                    after = cases[index]
                    for side in range(2):
                        for sign in (-1, 1):
                            old = before["centres"][:, 12 + side * 5]
                            new = after["centres"][:, 12 + side * 5]
                            delta = sign * (new - old)
                            k = int(delta.argmax())
                            if delta[k] < 0.1:
                                continue
                            episodes.append(
                                dict(
                                    mode=mode,
                                    v=v,
                                    c=c,
                                    side="LR"[side],
                                    at=k / 4,
                                    start=src,
                                    end=method,
                                    before_mm=float(old[k]),
                                    after_mm=float(new[k]),
                                    before_cross=int(before["pairs"][k, side]),
                                    after_cross=int(after["pairs"][k, side]),
                                    ref_cross=int(ref[index]["pairs"][k, side]),
                                )
                            )
    # Check every encoded bit, including simultaneous new and inherited signs.
    restore = {}
    for row in handoff:
        seqkey, side = row["key"], row["side"]
        n = results[seqkey]["ticks"]
        if seqkey not in restore:
            restore[seqkey] = np.zeros((n, 2), np.int32)
        a, b = row["ticks"]
        restore[seqkey][a : b + 1, "LR".index(side)] = row["original"] * 8 + row["result"]
    for row in results.values():
        ver, mode, c, k = row["key"].split("/")
        if ver == "v11" and c != "run" or k == "ref":
            continue
        masks = load(root, ver, c, mode, k)["flags"]
        old = ref[CASES.index((ver, c))]["flags"]
        assert np.array_equal(old * 8 + masks, restore.get(row["key"], np.zeros_like(old)))
    out = root / "trials"
    write(out / "totals.json", totals)
    write(out / "run.json", comparison)
    write(out / "seams.json", pairs)
    write(out / "episodes.json", episodes)
    with (out / "handoff.jsonl").open("w", encoding="utf-8") as file:
        for record in handoff:
            file.write(json.dumps(record, allow_nan=False) + "\n")
    with (out / "scores.csv").open("w", encoding="utf-8-sig", newline="") as file:
        table = csv.writer(file)
        table.writerow(
            [
                "version",
                "condition",
                "clip",
                "method",
                "centres_p50_mm",
                "centres_p95_mm",
                "worst_mm",
                "key_p95_mm",
                "between_p95_mm",
                "global_deg50",
                "local_deg50",
                "drift_mm",
                "sole_mm",
                "below_mm",
                "new_cross",
                "kept_cross",
                "gone_cross",
                "new_bend",
                "peak_turn_deg",
            ]
        )
        for code, r in sorted(results.items()):
            table.writerow(
                [
                    *code.split("/"),
                    *r["centres"],
                    r["key_centres"][1],
                    r["between"][1],
                    r["angles"][0],
                    r["local_deg"][0],
                    r["drift_mm"],
                    r["stance_floor_mm"],
                    r["floor_mm"],
                    *(r["flags"][k]["cross"] for k in ("new", "kept", "gone")),
                    r["flags"]["new"]["bend"],
                    r["peak_step_deg"],
                ]
            )
    print("REPORT_OK", len(totals), len(handoff), len(episodes))


if __name__ == "__main__":
    analyze(Path(sys.argv[1]))

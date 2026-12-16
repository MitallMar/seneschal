from pathlib import Path
import json, re, csv, statistics as st, math, shutil, sys
from launch import w, dst

r = w / "test"


def metrics(tag):
    rows = json.loads((r / tag / "rows.json").read_text())
    span = 60 if tag in ("side", "front") else 155
    assert len(rows) == span * 5
    assert all(abs(q["t"] - p["t"] - 1 / 30) < 0.0001 for p, q in zip(rows, rows[1:]))
    assert all(abs(sum(x["weights"]) - 1) < 0.00001 and x["elf"] == 1 for x in rows)
    max_gap = max(math.dist(x["head"], x["joints"]["head"]) for x in rows)
    assert max_gap < 0.001
    print(tag, "head gap cm", max_gap, "predicted", set(tuple(x["lod"]) for x in rows))
    stats = []
    for j, idx in enumerate([0, 1, 2, 1, 0]):
        a = rows[j * span : (j + 1) * span]
        assert all(x["goal"] == x["state"] for x in a[1:])
        elapsed = next(i for i, x in enumerate(a) if x["weights"][idx] > 0.9999)
        assert elapsed == (0 if j == 0 else 18 if tag == "slow" and j == 2 else 6)
        assert all(x["weights"][idx] > 0.9999 for x in a[elapsed:])
        group = [x["joints"] for x in a[20:]]
        lift = max(x["foot_l"][2] for x in group) - min(x["foot_l"][2] for x in group)
        toes = min(x[s][2] - 499.9 for x in group for s in ("ball_l", "ball_r"))
        assert lift < 2 if not idx else lift > 5
        assert all(abs(x["root"][2] - 500) < 0.01 for x in group)
        stats.append([a[0]["goal"], elapsed, round(lift, 2), round(toes, 2)])
    print(stats)
    return stats


if __name__ == "__main__":
    tags = sys.argv[1:] or ["slow", "normal", "side", "front"]
    result = {tag: metrics(tag) for tag in tags}
    log = (r / "ue.log").read_text(encoding="utf-8-sig", errors="replace")
    matches = re.findall(
        r"LogPython: A4_BEGIN_(\w+).*?A4_END_\1.*?Capture Ended.*?/(Profile\(\d+_\d+\).csv)",
        log,
        re.S,
    )
    assert len(matches) == len(set(n for k, n in matches)) == 10
    data = {}
    for key, name in matches:
        f = r / key[:-1] / name
        if not f.exists():
            shutil.copy2(dst / "Saved/Profiling/CSV" / name, f)
        raw = list(
            csv.reader(f.read_text(encoding="utf-8-sig", errors="replace").splitlines())
        )
        assert raw[0] == raw[-2] and len(raw) == 93
        cols = [
            "FrameTime",
            "GPUTime",
            "GameThreadTime",
            "Exclusive/GameThread/Animation",
            "AnimationParallelEvaluation/TotalTaskTime",
            "AnimationParallelEvaluation/NumberOfTasks",
            "GPU/HairRendering",
        ]
        values = {
            k: round(st.median(float(x[raw[0].index(k)]) for x in raw[1:-2]), 4)
            for k in cols
        }
        data[key] = values
        print(key, *values.values())
    (r / "stats.json").write_text(json.dumps(dict(metrics=result, csv=data), indent=2))

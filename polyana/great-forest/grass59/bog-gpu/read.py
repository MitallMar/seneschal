import csv, json, sys
from pathlib import Path
import numpy as np

root = Path(__file__).resolve().parent


def read(p):
    return json.loads(p.read_text())


def series(tag):
    d = root / tag
    if (d / "setup.json").exists():
        s = read(d / "setup.json")
        plan = s["plan"]
        n = s["frames"]
        rows = [read(d / f"{i:02}.json") for i in range(len(plan))]
    else:
        plan = [["A", v] for v in range(4)]
        n = 96
        allrows = read(d / "rows.json")
        rows = [allrows[i : i + 205] for i in range(0, len(allrows), 205)]
    keys = "GPUTime GPU/ShadowDepths GPU/NaniteVisBuffer GPU/NaniteBasePass GPU/Basepass GPU/LumenScreenProbeGather GPU/Prepass FrameTime".split()
    hw = [
        r
        for r in csv.reader((root / "gpu.csv").read_text().splitlines())
        if len(r) == 6
    ]
    for i, (p, (m, v), path) in enumerate(
        zip(sorted(d.glob("Profile*.csv")), plan, rows, strict=True)
    ):
        with p.open(encoding="utf-8-sig") as src:
            data = [
                r
                for r in csv.DictReader(src)
                if (r.get("GPUTime") or "").replace(".", "").isdigit()
            ]
        assert len(data) == n, (p, len(data))
        win = path[66 : 66 + n]
        sizes = set(tuple(x[3]) for x in win)
        assert len(sizes) == 1
        overlap = [r for r in hw if win[0][1] <= int(r[0]) / 1000 <= win[-1][1]]
        vals = [np.median([float(x.get(k, "nan")) for x in data]) for k in keys]
        vals.append(np.percentile([float(x["GPUTime"]) for x in data], 95))
        yield (
            i,
            m,
            v,
            list(sizes)[0],
            np.array(vals),
            set(x[1] for x in overlap),
            np.array([x[2:] for x in overlap], float),
            np.array([x[2] for x in win]),
        )


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        print(tag, "GPU Shadow NV NB Base Lumen Pre Frame p95 / Editors, MB %, MHz W")
        for i, m, v, s, vals, ids, gpu, _ in series(tag):
            print(
                i,
                m,
                v,
                s,
                *vals.round(2),
                ids,
                *(np.median(gpu, axis=0).round().astype(int) if gpu.size else ()),
            )

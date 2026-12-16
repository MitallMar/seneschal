from pathlib import Path
import numpy as np
from PIL import Image
import sys, json, statistics, csv


def get(path):
    plan = json.loads((path / "setup.json").read_text())["plan"]
    for ix, (p, (m, v)) in enumerate(
        zip(sorted(path.glob("Profile*.csv")), plan, strict=True)
    ):
        section = json.loads((path / f"part{ix:02}.json").read_text())
        assert all(r[2] for r in section[63:157])
        with p.open(encoding="utf-8-sig") as src:
            rows = list(csv.DictReader(src))[:90]
        assert len(rows) == 90
        med = [
            statistics.median(float(x[k]) for x in rows)
            for k in ("GPUTime", "GPU/ShadowDepths", "FrameTime")
        ]
        im = Image.open(path / f"{ix}_{m}{v}.png").convert("L")
        s = section[162]
        assert im.size == tuple(s[9:11])
        yield m, v, s[1:11], med, np.asarray(im.resize((384, 240)), dtype=float)


data = {}
for a, b in zip(get(Path(sys.argv[1])), get(Path(sys.argv[2])), strict=True):
    assert a[1] == b[1] and np.allclose(a[2], b[2], atol=0.001), (a[2], b[2])
    diff = abs(a[4] - b[4])
    print(
        a[0] + b[0],
        a[1],
        round(a[2][0], 3),
        "L",
        round(a[4].mean(), 2),
        round(b[4].mean(), 2),
        "MAE",
        round(diff.mean(), 2),
        "p95",
        round(np.percentile(diff, 95), 2),
    )
    if a[0] == b[0]:
        continue
    for m, v, _, stats, _ in (a, b):
        data.setdefault((v, m), []).append(stats)
for k, vs in sorted(data.items()):
    print(k, len(vs), np.mean(vs, axis=0).round(2))

"""Разбор отрезков CSV и синхронных кадров."""

from pathlib import Path
import csv, json, statistics, sys
import numpy as np
from PIL import Image


def read(tag):
    d = Path(tag)
    info = json.loads((d / "setup.json").read_text())
    result = []
    for i, ((m, v), p) in enumerate(
        zip(info["plan"], sorted(d.glob("Profile*.csv")), strict=True)
    ):
        seg = json.loads((d / f"part{i:02}.json").read_text())
        assert len(seg) == 180 and all(x[2] for x in seg[63:164]), (tag, i)
        assert len(set(tuple(x[3:11]) for x in seg[63:164])) == 1 or tag.startswith("m")
        with p.open(encoding="utf-8-sig") as src:
            rows = list(csv.DictReader(src))[:90]
        assert len(rows) == 90
        vals = [
            statistics.median(float(x[k]) for x in rows)
            for k in (
                "GPUTime",
                "GPU/ShadowDepths",
                "GPU/LumenScreenProbeGather",
                "GPU/LumenReflections",
                "FrameTime",
            )
        ]
        result.append((m, v, vals, seg[162][1:11], d / f"{i}_{m}{v}.png"))
    return result


def frame(p):
    with Image.open(p) as im:
        return np.array(im.convert("L").resize((384, 240)), dtype=float)


def same(a, b):
    assert np.allclose(a[3], b[3], rtol=0, atol=0.001), (a[3], b[3])
    x, y = frame(a[4]), frame(b[4])
    delta = abs(x - y)
    return [
        y.mean() - x.mean(),
        delta.mean(),
        np.percentile(delta, 95),
        100 * (delta > 15).mean(),
    ]


if __name__ == "__main__":
    for tag in sys.argv[1:]:
        print(tag)
        for m, v, vals, pose, p in read(tag):
            print(m + str(v), *np.round(vals, 3))

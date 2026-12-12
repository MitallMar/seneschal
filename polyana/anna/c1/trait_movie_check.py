"""Compare every matching original portrait frame, before video compression."""

import hashlib
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

src, dst = map(Path, sys.argv[1:3])
before = np.array(json.loads((src / "drivers.json").read_text()))
rows = json.loads((dst / "shots.json").read_text())
after = np.array(
    [[r["frame"], r["smile"], r["blink"], *r["lip"], *r["eye"]] for r in rows]
)
assert len(rows) == 360 and all(
    r["post_curve"] == 1 and r["override"] == 0 for r in rows
)
assert np.array_equal(before[:, :9], after)
results = []
hashes = set()
for i in range(360):
    path = f"{i:03}.png"
    a, b = [cv.imread(str(d / path)) for d in (src, dst)]
    assert a.shape == b.shape == (1800, 1800, 3)
    hashes.add(hashlib.sha256(b).hexdigest())
    diff = cv.absdiff(a, b)

    def ears(pic):
        x = np.where((pic[675:1150].max(2) > 30).sum(0) > 5)[0]
        return [int(x[0]), int(x[-1])]

    results.append([i, float(diff.mean()), int(diff.max()), ears(a), ears(b)])
    assert np.max(abs(np.subtract(ears(a), ears(b)))) <= 2
assert len(hashes) == 360
report = {
    "max_driver_delta": 0,
    "distinct": len(hashes),
    "max_mean": max(r[1] for r in results),
    "mean": float(np.mean([r[1] for r in results])),
    "worst": max(results, key=lambda r: r[1]),
    "edge_max": int(np.max([np.abs(np.subtract(r[3], r[4])) for r in results])),
}
print(report)
report["frames"] = results
(dst / "portrait_check.json").write_text(json.dumps(report, indent=2))

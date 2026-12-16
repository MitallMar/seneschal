"""UE 2046x1280, azimuth -37. Segment visible lower contour against the black backdrop."""

import cv2 as cv, numpy as np, json
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor

cv.setNumThreads(1)


def line(a):
    mask = a[920:1140, 1240:1280].max(2)
    return [int(np.median(np.argmax(mask < th, 0))) + 920 for th in [20, 30, 40]]


def row(key):
    a, b = [cv.imread(f"{folder}/{key}.png") for folder in ("before", "final")]
    assert a.shape == b.shape == (1280, 2046, 3)
    diff = cv.absdiff(a, b)
    return dict(
        name=key,
        before=line(a),
        after=line(b),
        eye=float(diff[284:530, 995:1430].mean()),
        lower=float(diff[862:1090, 930:1360].mean()),
    )


keys = (
    ["rest_three", "repeat", "smile_three", "talk_three"]
    + ["lod" + str(i) for i in range(8)]
    + [f"speak{i:03}" for i in range(406)]
)
with ThreadPoolExecutor(4) as pool:
    rows = list(pool.map(row, keys))
Path("contour.json").write_text(json.dumps(rows, indent=2))
for r in rows[:12]:
    print(r)
ds = np.array([r["before"] for r in rows]) - np.array([r["after"] for r in rows])
s = ds[12:]
for j in range(3):
    print(
        "threshold",
        20 + 10 * j,
        "min/median/max",
        np.percentile(s[:, j], [0, 50, 100]),
        np.argmin(s[:, j]),
        np.argmax(s[:, j]),
    )
for k in ("eye", "lower"):
    print(
        k, "mean/max", np.mean([r[k] for r in rows[12:]]), max((r[k], r["name"]) for r in rows[12:])
    )

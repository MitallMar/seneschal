"""Сравнение с использованным фронтальным видом для контроля переноса."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

root = Path(sys.argv[-1])
out = root / "results"
ref = root.parents[2] / "Blender/_ref/anna/head_views/max/layers_v2/B_front_R4096.png"
n = 1080
result = {}
targets = {}
yy, xx = np.mgrid[:n, :n] / n
cheeks = (
    (xx > 0.25) & (xx < 0.78) & (yy > 0.505) & (yy < 0.60) & (abs(xx - 0.515) > 0.085)
)
forehead = (xx > 0.42) & (xx < 0.6) & (yy > 0.25) & (yy < 0.34)
for key, path in [("source", ref)] + [(tag, out / f"{tag}_0.png") for tag in "ABCD"]:
    img = cv.resize(
        np.asarray(Image.open(path).convert("RGB")), (n, n), interpolation=cv.INTER_AREA
    )
    r, g, b = img.transpose(2, 0, 1).astype("f")
    measures = {}
    for threshold in (0, 4, 8):
        mark = (b - g > threshold) & (r - g > 26) & cheeks
        mask = cv.morphologyEx(
            mark.astype("uint8"), cv.MORPH_CLOSE, np.ones((5, 5), "B")
        )
        _, labels, stats, centers = cv.connectedComponentsWithStats(mask)
        ids = np.where(stats[:, 4] > 100)[0][1:]
        assert len(ids) == 4, (key, threshold, stats[ids])
        points = centers[ids]
        points = points[points[:, 0].argsort()]
        mark = mask > 0
        if key == "source":
            targets[threshold] = mark, points
        target, expected = targets[threshold]
        measures[threshold] = {
            "area": int(mark.sum()),
            "iou": float((mark & target).sum() / (mark | target).sum()),
            "max_center_mm": float(
                np.linalg.norm(points - expected, axis=1).max() * 360 / n
            ),
        }
    gray = cv.cvtColor(img, cv.COLOR_RGB2GRAY).astype("f")
    detail = cv.GaussianBlur(gray, (0, 0), 0.7) - cv.GaussianBlur(gray, (0, 0), 2.6)
    result[key] = {"masks": measures, "detail_std": float(detail[forehead].std())}
    print(key, result[key])
(out / "metrics.json").write_text(json.dumps(result, indent=2))
assert min(item["iou"] for item in result["D"]["masks"].values()) > 0.85
assert max(item["max_center_mm"] for item in result["D"]["masks"].values()) < 2
assert result["D"]["detail_std"] >= 0.98 * result["B"]["detail_std"]

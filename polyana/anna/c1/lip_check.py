"""Сопоставление смещения изображения рта на одинаковой сетке 30 Гц."""

import itertools
import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np

root = Path(sys.argv[-1])
report = {}
for key, sub, stride in [("test", "frames", 1), ("smooth", "smooth/frames", 2)]:
    path = root / "cache" / sub
    series = np.array(json.loads((path / "drivers.json").read_text()))
    assert len(series) == 180 * stride
    imgs = np.array(
        [
            cv.imread(str(path / f"{i:03}.png"), 0)[550:700, 295:605]
            for i in range(0, 180 * stride, stride)
        ]
    )
    errors = np.mean(abs(np.diff(imgs.astype("f"), axis=0)), axis=(1, 2))
    offsets = []
    for a, b in itertools.pairwise(imgs[:43]):
        p = cv.goodFeaturesToTrack(cv.GaussianBlur(a, (5, 5), 1.2), 80, 0.03, 6)
        q, ok, _ = cv.calcOpticalFlowPyrLK(a, b, p, None, winSize=(23, 23), maxLevel=2)
        offsets.append(float(np.median(np.linalg.norm((q - p)[ok > 0], axis=1))))
    report[key] = {
        "mouth_step_peak": float(errors.max()),
        "joins": errors[[59, 119]].tolist(),
        "flow_p95_first_1_4_sec": float(np.percentile(offsets, 95)),
    }
    if stride == 2:
        report[key]["corner_range_mm_first_1_4_sec"] = float(
            np.linalg.norm(np.ptp(series[:84, 3:], axis=0)) * 10
        )
        report[key]["smile_peak"] = float(max(series[:, 1]))
        report[key]["blink_peak"] = float(max(series[:, 2]))
print(report)
(root / "results/smooth_check.json").write_text(json.dumps(report, indent=2))
assert report["smooth"]["mouth_step_peak"] < 0.35 * report["test"]["mouth_step_peak"]
assert (
    report["smooth"]["flow_p95_first_1_4_sec"]
    < 0.5 * report["test"]["flow_p95_first_1_4_sec"]
)
assert report["smooth"]["smile_peak"] > 0.75 and report["smooth"]["blink_peak"] > 0.95

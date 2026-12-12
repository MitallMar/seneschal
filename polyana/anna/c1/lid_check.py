"""Compare eye-band contrast in two blinks and the saved controls over the entire clip."""

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image

C = Path(sys.argv[1])


def stripe(path):
    a = np.asarray(Image.open(path).convert("L"), dtype=float)
    values = []
    for x in [311, 527]:
        roi = a[418:428, x : x + 62]
        p = roi.reshape(2, 5, 62).mean(axis=1)
        values.append(float(np.sqrt(np.mean((p[:, 3:] - p[:, :-3]) ** 2))))
    return values


def series(d, prefix=""):
    return np.array([stripe(d / f"{prefix}{f:03d}.png") for f in [52, 291]])


orig = series(C / "cache/smooth/frames")
tests = [series(C / "cache/lids/tests", f"v{v}_") for v in range(3)]
print(orig, [(q, 1 - q.mean() / orig.mean()) for q in tests])
d = C / "cache/lids"
final = series(d / "frames")
a, b = [
    np.array(json.loads((C / "cache" / s / "frames/drivers.json").read_text()))
    for s in ("smooth", "lids")
]
assert a.shape == b.shape == (360, 6) and np.array_equal(a[:, 0], np.arange(360))


def rgb(n):
    return np.asarray(Image.open(d / n).convert("RGB"))


src = rgb("T_Head_BC.png")
assert src.shape == (2048, 2048, 3)
for i in range(3):
    diff = np.any(src != rgb(f"T_Lids_{i}.png"), axis=2)
    diff[678:790, 645:900] = False
    diff[678:790, 1148:1403] = False
    assert not diff.any()
report = {
    "frames": [52, 291],
    "rms_baseline": orig.tolist(),
    "strengths": [0.65, 0.88, 1.0],
    "trial_reductions": [float(1 - q.mean() / orig.mean()) for q in tests],
    "selected": 0.88,
    "rms_final": final.tolist(),
    "final_reduction": float(1 - final.mean() / orig.mean()),
    "max_curve_delta": float(np.abs(a[:, 1:3] - b[:, 1:3]).max()),
    "max_left_lip_corner_delta_mm": float(
        np.linalg.norm(a[:, 3:] - b[:, 3:], axis=1).max() * 10
    ),
    "changed_pixels_outside_eyelids": 0,
}
print(report)
assert np.all(final < orig * 0.70)
assert (
    report["max_curve_delta"] < 1e-6 and report["max_left_lip_corner_delta_mm"] < 0.001
)
(C / "results/lid_check.json").write_text(json.dumps(report, indent=2))

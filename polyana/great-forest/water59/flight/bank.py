"""Check the actual installed pixels against the author's approved preview."""

import cv2, json, numpy as np
from pathlib import Path

src = Path("C:/Polyana/_work/BogWater1712/OliveShape")
import sys

dst = Path("Installed") / (sys.argv[1] if len(sys.argv) > 1 else "Bank")
a, b = [json.loads((p / "render.json").read_text()) for p in (src, dst)]
for k in ("cv", "seq", "first", "rate", "warm", "lake", "data", "samples", "width"):
    assert a[k] == b[k], k
frames = []
for i in range(b["count"]):
    imgs = [cv2.imread(str(p / f"Water.{i:04d}.png")) for p in (src, dst)]
    assert all(im.shape == (720, 1280, 3) for im in imgs)
    v = []
    for box in (
        np.s_[258:319, 600:854],
        np.s_[560:644, 676:955],
        np.s_[150:490, 1030:1150],
    ):
        x, y = [m[box] for m in imgs]
        v.extend(
            [np.median(x[:, :, 1]), np.median(y[:, :, 1]), cv2.absdiff(x, y).mean()]
        )
    frames.append(v)
print(len(frames), np.median(frames, 0).round(3))

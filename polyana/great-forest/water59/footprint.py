"""Project the existing world-space density map into a static MRQ camera."""

import json, math
from pathlib import Path
import cv2, numpy as np

root = Path(__file__).parent


def project(tag):
    out = root / tag
    t, x, y, z, p, yaw, roll, fov = json.loads(
        (out / "path.jsonl").read_text().splitlines()[-1]
    )
    assert abs(roll) < 0.001
    p, yaw = map(math.radians, (p, yaw))
    im = cv2.imread(str(out / "Water.0002.png")).astype(np.float32)
    rows, cols = im.shape[:2]
    j, i = np.mgrid[:rows, :cols]
    f = cols / 2 / math.tan(math.radians(fov / 2))
    r = (i + 0.5 - cols / 2) / f
    u = -(j + 0.5 - rows / 2) / f
    h = math.sin(p) + u * math.cos(p)
    d = (-125 - z) / np.minimum(-1e-5, h)
    a = math.cos(p) - u * math.sin(p)
    X = x + d * (a * math.cos(yaw) - r * math.sin(yaw))
    Y = y + d * (a * math.sin(yaw) + r * math.cos(yaw))
    m = cv2.imread("C:/Polyana/Export/Terrain/T_GF_Duckweed.png", 0)
    assert m.shape == (1024, 1024)
    q = cv2.remap(
        m,
        ((X / 8000 + 0.5) * 1024 - 0.5).astype("f"),
        ((Y / 8000 + 0.5) * 1024 - 0.5).astype("f"),
        cv2.INTER_LINEAR,
    )
    roi = {"TestBank": (600, 250, 855, 325), "TestView": (790, 409, 1008, 472)}[tag]
    x0, y0, x1, y1 = roi
    b, g, r = cv2.split(im)
    v = (g - r)[y0:y1, x0:x1]
    sel = v > 4
    qm = q[y0:y1, x0:x1]
    print(
        tag,
        sel.sum(),
        np.median(qm[sel]),
        np.median(qm[~sel]),
        np.corrcoef(qm.flatten(), v.flatten())[0, 1],
    )
    for mask in [sel, qm > 85]:
        jj, ii = np.where(mask)
        print(
            [(i.min(), i.max()) for i in [ii + x0, jj + y0]],
            [
                (
                    round(np.percentile(a[jj + y0, ii + x0], 1)),
                    round(np.percentile(a[jj + y0, ii + x0], 99)),
                )
                for a in [X, Y]
            ],
        )


for tag in ("TestBank", "TestView"):
    project(tag)

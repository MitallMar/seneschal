"""Сравнение кадров на общей сетке 1254². Шероховатость измеряется только как контраст изображения."""

import json
import sys
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image

C = Path(sys.argv[-1])
src = C.parents[2] / "Blender/_ref/anna/head_views/for_artist/6_cheek_temple"
n = 1254
stats = {}


def iou(a, b):
    return float((a & b).sum() / (a | b).sum())


for k, p in [
    ("render", next(src.glob("1_*"))),
    ("prior", next(src.glob("*astra.png"))),
    ("new", C / "test/cheek.png"),
]:
    a = np.asarray(Image.open(p).convert("RGB"))
    img = cv.resize(a, (n, n), interpolation=cv.INTER_AREA)
    r, g, b = img.transpose(2, 0, 1).astype("f")
    body = img.min(2) < 240
    yy, xx = np.mgrid[:n, :n] / n
    region = (xx > 0.105) & (xx < 0.53) & (yy > 0.59) & (yy < 0.78)
    mark = (b - g > 8) & (r - g > 26) & region
    mark = (
        cv.morphologyEx(mark.astype("uint8"), cv.MORPH_CLOSE, np.ones((7, 7), "B")) > 0
    )
    center = np.array(np.where(mark)).mean(1)
    if k == "render":
        target = body
        spot = mark
        cp = center
    Y = cv.cvtColor(img, cv.COLOR_RGB2GRAY).astype("f")
    band = cv.GaussianBlur(Y, (0, 0), 0.7) - cv.GaussianBlur(Y, (0, 0), 2.6)
    patch = (xx > 0.14) & (xx < 0.57) & (yy > 0.11) & (yy < 0.32)
    row = {
        "width": a.shape[1],
        "height": a.shape[0],
        "silhouette": iou(body, target),
        "mark": iou(mark, spot),
        "shift_mm": float(np.linalg.norm(center - cp) * 200 / n),
        "contrast": float(band[patch].std()),
    }
    row["geometry_ok"] = (
        row["silhouette"] >= 0.95 and row["mark"] >= 0.85 and row["shift_mm"] <= 2
    )
    print(k, row)
    stats[k] = row
(C / "test/metrics.json").write_text(json.dumps(stats, indent=2))

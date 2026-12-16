"""Front view sleeve widths. Input frames stay local. Run with the two art sources, set4 directory and a fresh output filename."""

import argparse, zipfile
from pathlib import Path
import numpy as np
import cv2
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
for name in ("early", "art", "frames", "out"):
    ap.add_argument(name, type=Path)
args = ap.parse_args()
assert not args.out.exists()
with zipfile.ZipFile(args.early) as z:
    early = cv2.imdecode(np.frombuffer(z.read("TRIPO_INPUT/front.png"), np.uint8), 1)
imgs = {"4k": early, "8k": cv2.imread(str(args.art))}
for k in "AE":
    imgs[k] = cv2.imread(str(args.frames / (k + "front.png")))
fig = plt.figure(figsize=(14, 6.45), dpi=110, facecolor="#13191f")
fig.text(
    0.025,
    0.924,
    "Анна   /   Где меняется ширина рукава",
    color="white",
    fontsize=20,
    weight="bold",
)
fig.text(
    0.025,
    0.865,
    "Поперечник в процентах от видимой высоты фигуры. Масштаб по высоте одинаковый, поза рук различается.",
    color="#bac5ce",
    fontsize=12,
)
colors = ["#2de3e6", "#ffce63", "#fb97b8"]
for n, (k, img) in enumerate(imgs.items()):
    ue = k in "AE"
    fg = (img.max(axis=2) > 20) if ue else (img[:, :, 0] < 135)
    high = img.shape[0]
    assert high == [4096, 8192, 550, 550][n]
    scale = high / (550 if ue else 780)
    ys = np.where(fg.any(axis=1))[0]
    h = (ys[-1] - ys[0] + 1) / scale
    a, b = np.array(
        [
            ([361, 267], [400, 347]),
            ([362, 279], [401, 357]),
            ([594, 212], [628, 244]),
            ([594, 190], [628, 222]),
        ][n],
        float,
    )
    u = b - a
    v = np.array([-u[1], u[0]]) / np.linalg.norm(u)
    ax = fig.add_axes([0.023 + n * 0.241, 0.254, 0.231, 0.515])
    ax.set_axis_off()
    half = h * 0.161
    mid = a + u * 0.16
    x, y = np.round((mid - half) * scale).astype(int)
    width = int(2 * half * scale)
    patch = img[y : y + width, x : x + width, ::-1]
    assert patch.shape[:2] == (width, width)
    ax.imshow(
        patch, extent=[x / scale, (x + width) / scale, (y + width) / scale, y / scale]
    )
    ax.set_title(
        ["Рисунок 4K", "Рисунок 8K", "01Б   /   A", "Примерка E"][n],
        color="#fff",
        pad=10,
        fontsize=14,
    )
    for i, t in enumerate([0.10, 0.50, 0.90]):
        lines = []
        for dt in np.arange(-0.04, 0.05, 0.01):
            pts = a + u * (t + dt) + v[None] * np.linspace(-36, 36, 721)[:, None]
            xy = np.round(pts * scale).astype(int)
            idx = np.where(~fg[xy[:, 1], xy[:, 0]])[0]
            lo = max(idx[idx < 360])
            hi = min(idx[idx > 360])
            lines.append(((hi - lo - 1) * 0.1, pts[lo + 1], pts[hi - 1]))
        width, p, q = sorted(lines, key=lambda row: row[0])[4]
        ax.plot(
            [p[0], q[0]],
            [p[1], q[1]],
            color=colors[i],
            lw=2.2,
            marker="o",
            ms=4.5,
            markeredgecolor="#12181e",
            markeredgewidth=0.6,
        )
        value = f"{width * 100 / h:.1f}".replace(".", ",") + " %"
        print(k, i, width, value)
        fig.text(
            0.028 + n * 0.241,
            0.195 - i * 0.060,
            ["У локтя", "Середина предплечья", "У манжеты"][i],
            color=colors[i],
            fontsize=11,
        )
        fig.text(
            0.245 + n * 0.241,
            0.195 - i * 0.060,
            value,
            ha="right",
            color="white",
            fontsize=12,
            weight="bold",
        )
fig.savefig(args.out)

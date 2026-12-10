"""Сравнение силуэта: точная маска из Blender против силуэта в сгенерированном ролике.

Запуск питоном ComfyUI (там есть av, cv2, PIL):
  python.exe -I silhouette_iou.py <ролик.mp4> <папка масок m_0001.png...> <out.json> [кадров_в_каркасе=240]

Маски — рендер Blender с прозрачностью (film_transparent, RGBA PNG), кадры 1..N того же облёта.
Печатает: масштаб (sx, sy), IoU без поправок / со сдвигом / со сдвигом и поправкой по времени,
сдвиги по кадрам (px в масштабе 768 по ширине) и отставание по времени (кадры каркаса).
Рядом с out.json кладёт полосу сравнения *_masks.png: серое — совпало, красное — только каркас, синее — только ролик.

Замеры 10.12.2026 (облёт Анны, 10 с): H3 Max 768P — IoU 0,79 / с поправкой по времени 0,86, отставание ~8 кадров,
дрейф до ±20 px; HappyWan Video Edit 1080P — IoU 0,88 / 0,89, отставания нет, сдвиг постоянный ~4 px.
"""
import sys, json
import av, cv2, numpy as np
from PIL import Image

video, mask_dir, out_json = sys.argv[1], sys.argv[2], sys.argv[3]
N_CLAY = int(sys.argv[4]) if len(sys.argv) > 4 else 240
W, H = 384, 672

c = av.open(video); R = [f.to_ndarray(format="rgb24") for f in c.decode(c.streams.video[0])]; c.close()
nR = len(R)

def cm(j):
    a = np.asarray(Image.open(f"{mask_dir}/m_{j + 1:04d}.png"))[:, :, 3]
    return np.asarray(Image.fromarray(a).resize((W, H), Image.BILINEAR)) > 127

def rm(i):
    im = np.asarray(Image.fromarray(R[i]).resize((W, H), Image.BILINEAR)).astype(np.float32)
    bg = np.median(np.concatenate([im[:, :24], im[:, -24:]], 1), 1)          # фон по строкам (градиент к полу)
    bg = cv2.GaussianBlur(bg.reshape(H, 1, 3), (1, 31), 0).reshape(H, 3)
    m = (np.sqrt(((im - bg[:, None, :]) ** 2).sum(2)) > 18).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    m = (lab == 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])).astype(np.uint8)
    ff = m.copy(); cv2.floodFill(ff, np.zeros((H + 2, W + 2), np.uint8), (0, 0), 1)
    return (m | (1 - ff)).astype(bool)                                          # залить дыры

def iou(a, b): return (a & b).sum() / max(1, (a | b).sum())

def warp(m, sx, sy, dx, dy):
    M = np.float32([[sx, 0, (1 - sx) * W / 2 + dx], [0, sy, (1 - sy) * H / 2 + dy]])
    return cv2.warpAffine(m.astype(np.uint8), M, (W, H), flags=cv2.INTER_NEAREST) > 0

def lin(i): return int(round(i * (N_CLAY - 1) / (nR - 1)))

RM = {i: rm(i) for i in range(0, nR, 3)}
best = None
for sx in np.arange(0.96, 1.11, 0.02):
    for sy in np.arange(0.97, 1.08, 0.01):
        tot = sum(max(iou(warp(cm(lin(i)), sx, sy, dx, dy), RM[i]) for dx in (-4, -2, 0, 2, 4) for dy in (-4, -2, 0, 2, 4))
                  for i in range(0, nR, 30))
        if best is None or tot > best[0]: best = (tot, sx, sy)
_, sx, sy = best
rows = []
for i in range(0, nR, 3):
    j0 = lin(i); c0 = cm(j0)
    raw = iou(warp(c0, sx, sy, 0, 0), RM[i])
    bs = max((iou(warp(c0, sx, sy, dx, dy), RM[i]), dx, dy) for dx in range(-10, 11, 2) for dy in range(-10, 11, 2))
    bt = max((max(iou(warp(cm(min(N_CLAY - 1, max(0, j0 + dj))), sx, sy, dx, dy), RM[i])
                  for dx in (-4, -2, 0, 2, 4) for dy in (-4, -2, 0, 2, 4)), dj) for dj in range(-12, 13, 2))
    rows.append((i, round(raw, 3), round(bs[0], 3), bs[1] * 2, bs[2] * 2, bt[1], round(bt[0], 3)))
a = np.array([[r[1], r[2], r[6]] for r in rows])
print("sx,sy", round(sx, 3), round(sy, 3))
print("IoU raw mean/min", a[:, 0].mean().round(3), a[:, 0].min(), "+shift", a[:, 1].mean().round(3), "+time", a[:, 2].mean().round(3))
print("time offsets (frame,dj):", [(r[0], r[5]) for r in rows[::4]])
print("shift px@768 (frame,dx,dy):", [(r[0], r[3], r[4]) for r in rows[::4]])
json.dump(dict(sx=float(sx), sy=float(sy), rows=rows), open(out_json, "w"))
strip = []
for i in range(0, nR, 30):
    cc = warp(cm(lin(i)), sx, sy, 0, 0); r = RM[i]; o = np.zeros((H, W, 3), np.uint8)
    o[cc & r] = (200, 200, 200); o[cc & ~r] = (255, 60, 60); o[~cc & r] = (60, 160, 255); strip.append(o)
Image.fromarray(np.concatenate(strip, 1)).save(out_json.rsplit(".", 1)[0] + "_masks.png")

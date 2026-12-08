# gf_ripple_spawn.py — карта «где на болоте могут появляться круги» (08.12.2026).
#
# Вход:
#   gf_ripple_heights.bin/.json — высоты первого попадания луча сверху на сетке 25 см
#     (снимает Unreal: line_trace_single по участку болота; предмет = z + 10000)
#   T_GF_Duckweed.png — карта ряски 80×80 м (столбец = X, строка = Y)
# Выход: T_GF_RippleSpawn.png (RGBA8, столбец = X, строка = Y, область как у высот)
#   R — вес появления круга: открытая вода глубже ~6 см, не ближе ~0.6 м к берегу
#       и предметам, не на ряске
#   G — «глубина» 0…1 (0 — у мелководья, 1 — глубже 30 см): доля крупных кругов (рыба)
# Импорт в Unreal: sRGB выкл., TC_VectorDisplacementmap (без сжатия), без мипов, Clamp.
import json
import sys

import cv2
import numpy as np
from scipy.ndimage import distance_transform_edt, gaussian_filter

WATER_Z = -125.0
EXTENT = 4000.0          # карта ряски — ±40 м


def sm(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def build(heights_bin, heights_json, duckweed_png, out_png, out_size=(512, 256)):
    g = json.load(open(heights_json))
    nx, ny, st = g['nx'], g['ny'], g['step']
    z = np.fromfile(heights_bin, '<f4').reshape(ny, nx)      # строка = Y, столбец = X
    prop = z > 5000
    terr = np.where(prop, z - 10000.0, z)
    depth = WATER_Z - terr
    water = (depth > 6.0) & ~prop
    # расстояние до «не воды» (берег, камень, коряга), см
    dist = distance_transform_edt(water) * st
    w = sm((dist - 40.0) / 50.0)
    # ряска в тех же мировых точках
    dw = cv2.imread(duckweed_png, cv2.IMREAD_UNCHANGED).astype(np.float32) / 255.0
    if dw.ndim == 3:
        dw = dw[..., 0]
    xs = g['x0'] + (np.arange(nx) + 0.5) * st
    ys = g['y0'] + (np.arange(ny) + 0.5) * st
    X, Y = np.meshgrid(xs, ys)
    u = (X + EXTENT) / (2 * EXTENT) * dw.shape[1] - 0.5
    v = (Y + EXTENT) / (2 * EXTENT) * dw.shape[0] - 0.5
    dws = cv2.remap(dw, u.astype(np.float32), v.astype(np.float32), cv2.INTER_LINEAR)
    w *= 1.0 - sm((dws - 0.15) / 0.35)
    deep = sm((depth - 10.0) / 20.0) * water
    w = gaussian_filter(w, 1.0)
    deep = gaussian_filter(deep, 2.0)
    W, H = out_size
    R = cv2.resize(w.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    G = cv2.resize(deep.astype(np.float32), (W, H), interpolation=cv2.INTER_LINEAR)
    img = np.zeros((H, W, 4), np.uint8)
    img[..., 2] = np.round(np.clip(R, 0, 1) * 255)          # OpenCV пишет BGRA
    img[..., 1] = np.round(np.clip(G, 0, 1) * 255)
    img[..., 3] = 255
    cv2.imwrite(out_png, img)
    return dict(area_m2=float((w > 0.5).sum() * (st / 100) ** 2),
                water_m2=float(water.sum() * (st / 100) ** 2),
                deep_share=float((deep > 0.5).sum() / max(water.sum(), 1)),
                region=[g['x0'], g['x1'], g['y0'], g['y1']])


if __name__ == '__main__':
    print(json.dumps(build(*sys.argv[1:5]), ensure_ascii=False))

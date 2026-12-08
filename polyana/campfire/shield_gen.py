# shield_gen.py — щит барона (волк) по картам художника GPT Astra (Полянка), 08.12.2026.
# Контур берётся из альфы Face_BC (силуэт), лицо слегка выгнуто (как доски щита), толщина 2 см.
# Карта 1024×1024 целиком = 60 × 82 см (пропорция лицевого силуэта 0,735 — из START_HERE_RU.md).
# Слоты: Face (UV = развёртка карты как есть), Back (зеркально по U — изнанку смотрят сзади), Edge (торец: U = длина / 20 см,
# V 0..1 поперёк толщины; LeatherEdge 512×32, X Wrap / Y Clamp).
# OBJ в см, Z вверх; щит стоит вертикально в плоскости XZ, лицо смотрит в −Y, низ острия на z = 0, центр по X.
# Запуск: python shield_gen.py Face_BC.tga <папка>
import math
import os
import sys

import numpy as np
from PIL import Image
from scipy.ndimage import binary_fill_holes, gaussian_filter
from scipy.spatial import Delaunay
from matplotlib.path import Path
import cv2

W_CM, H_CM = 60.0, 82.0          # размер всей карты (квадрат) в сантиметрах
THICK = 2.0
BEND_R = 70.0                    # радиус выгиба лица по ширине, см
STEP = 2.0                       # шаг внутренней сетки, см


def contour_from_alpha(path, thr=0.5, simplify_px=1.5):
    a = np.array(Image.open(path).convert('RGBA'))[..., 3].astype(np.float32) / 255.0
    m = gaussian_filter(a, 1.0) > thr
    m = binary_fill_holes(m)
    cs, _ = cv2.findContours(m.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    c = max(cs, key=cv2.contourArea)
    c = cv2.approxPolyDP(c, simplify_px, True)[:, 0, :].astype(np.float64)
    n = a.shape[0]
    u = (c[:, 0] + 0.5) / n; v = (c[:, 1] + 0.5) / n
    return u, v


def uv_to_xz(u, v):
    return (u - 0.5) * W_CM, (1.0 - v) * H_CM


def bend(x):
    return BEND_R - np.sqrt(np.maximum(BEND_R ** 2 - x ** 2, 0.0))   # 0 в центре, растёт к краям (края — назад, +Y)


def build(face_tga, out_dir):
    u, v = contour_from_alpha(face_tga)
    # ориентация контура — против часовой (в осях x, z)
    x, z = uv_to_xz(u, v)
    if 0.5 * np.sum(x * np.roll(z, -1) - np.roll(x, -1) * z) < 0:
        u, v, x, z = u[::-1], v[::-1], x[::-1], z[::-1]
    # дополнительные точки контура не реже STEP/2
    pu, pv = [], []
    for i in range(len(u)):
        j = (i + 1) % len(u)
        d = math.hypot(x[j] - x[i], z[j] - z[i]); k = max(1, int(d / (STEP * 0.5)))
        for t in range(k):
            pu.append(u[i] + (u[j] - u[i]) * t / k); pv.append(v[i] + (v[j] - v[i]) * t / k)
    cu, cv_ = np.array(pu), np.array(pv)
    cx, cz = uv_to_xz(cu, cv_)
    poly = Path(np.stack([cx, cz], 1))
    gx, gz = np.meshgrid(np.arange(cx.min(), cx.max(), STEP), np.arange(cz.min(), cz.max(), STEP))
    gx, gz = gx.ravel(), gz.ravel()
    inside = poly.contains_points(np.stack([gx, gz], 1), radius=-STEP * 0.6)
    gx, gz = gx[inside], gz[inside]
    px = np.concatenate([cx, gx]); pz = np.concatenate([cz, gz])
    tri = Delaunay(np.stack([px, pz], 1)).simplices
    cen = np.stack([px[tri].mean(1), pz[tri].mean(1)], 1)
    tri = tri[poly.contains_points(cen)]
    nfront = len(px)
    # UV вершин
    U = px / W_CM + 0.5; Vv = 1.0 - pz / H_CM
    yb = bend(px)
    zmin = pz.min()
    V_front = np.stack([px, -THICK / 2 + yb, pz - zmin], 1)
    V_back = np.stack([px, THICK / 2 + yb, pz - zmin], 1)
    lines = ['# shield, cm, Z up, face -Y']
    for p in V_front: lines.append('v %.3f %.3f %.3f' % tuple(p))
    for p in V_back: lines.append('v %.3f %.3f %.3f' % tuple(p))
    vt = []
    # в OBJ v отсчитывается снизу (Unreal при импорте переворачивает): v_obj = 1 − v_картинки
    for a, b in zip(U, Vv): vt.append((a, 1.0 - b))           # лицо
    for a, b in zip(U, Vv): vt.append((1.0 - a, 1.0 - b))     # изнанка — зеркально
    nc = len(cx)
    seg = np.hypot(np.diff(np.r_[cx, cx[0]]), np.diff(np.r_[cz, cz[0]]))
    s = np.concatenate([[0.0], np.cumsum(seg)])
    for k in range(nc + 1):
        vt.append((s[k] / 20.0, 0.0)); vt.append((s[k] / 20.0, 1.0))
    for t in vt: lines.append('vt %.5f %.5f' % t)
    o = 1
    lines.append('o Shield')
    # лицо: смотрит в −Y. В осях (x, z) треугольники Delaunay — против часовой при взгляде с −Y → нормаль −Y
    lines.append('usemtl Face')
    fixed = []
    for t in tri:
        a, b, c = t
        n = np.cross(V_front[b] - V_front[a], V_front[c] - V_front[a])
        if np.linalg.norm(n) < 1e-4: continue          # вырожденные (три точки контура на одной прямой)
        if n[1] > 0: b, c = c, b                     # нормаль лица — в −Y (по настоящей 3D-нормали, с выгибом)
        fixed.append((a, b, c))
    for a, b, c in fixed:
        # (x, z) против часовой → в 3D нормаль x̂ × ẑ = −Y: порядок a, b, c
        lines.append('f %d/%d %d/%d %d/%d' % (a + o, a + o, b + o, b + o, c + o, c + o))
    lines.append('usemtl Back')
    for a, b, c in fixed:
        A, B, C = a + nfront + o, b + nfront + o, c + nfront + o
        lines.append('f %d/%d %d/%d %d/%d' % (A, A, C, C, B, B))   # изнанка — нормаль +Y
    lines.append('usemtl Edge')
    base = 2 * nfront + o
    for k in range(nc):
        k2 = (k + 1) % nc
        f0, f1 = k + o, k2 + o                       # лицо (контурные вершины — первые nc)
        b0, b1 = k + nfront + o, k2 + nfront + o
        t00, t01 = base + 2 * k, base + 2 * k + 1
        t10, t11 = base + 2 * (k + 1), base + 2 * (k + 1) + 1
        # контур против часовой (x, z): наружная нормаль торца — вправо от направления обхода
        lines.append('f %d/%d %d/%d %d/%d %d/%d' % (f0, t00, b0, t01, b1, t11, f1, t10))
    os.makedirs(out_dir, exist_ok=True)
    p = os.path.join(out_dir, 'SM_Shield_Wolf.obj')
    open(p, 'w').write('\n'.join(lines) + '\n')
    return p, len(px), len(tri)


if __name__ == '__main__':
    print(build(sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else '.'))

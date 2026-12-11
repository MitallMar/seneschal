"""Серия прогонов формы звезды с разной шириной лучей. Метрика — расхождение
профиля полуширины с промерами фото (мм при R = 75).

Меняется ОДИН фактор: множитель ширины лучей. Остальное заморожено.
"""
import sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

sys.path.insert(0, r'C:\Polyana\Blender\star')
import form

PHOTO = np.array([(26.3, 13.6), (30.0, 10.5), (33.8, 9.5), (37.5, 8.5), (41.3, 8.2),
                  (45.0, 7.3), (48.8, 6.5), (52.5, 5.4), (56.3, 5.4), (60.0, 5.2),
                  (63.8, 5.1)])
BASE = list(form.ARM)


def build(h=0.35):
    X = np.arange(-84, 84, h, dtype='f')
    Y = np.arange(-84, 84, h, dtype='f')
    Z = np.arange(-3, 17, h, dtype='f')
    F = np.empty((len(X), len(Y), len(Z)), 'f')
    Yb, Zb = Y[None, :, None], Z[None, None, :]
    for i in range(0, len(X), 12):
        F[i:i + 12] = form.star_field(X[i:i + 12][:, None, None], Yb, Zb)
    F = gaussian_filter(F, 0.22 / h)
    V, Fc, _, _ = marching_cubes(F, 0, allow_degenerate=False, gradient_direction='ascent')
    return V * h + [-84, -84, -3], Fc


def profile(V):
    x, y = V[:, 0], V[:, 1]
    a = np.mod(np.arctan2(y, x), 2 * np.pi / 5)
    af = np.where(a > np.pi / 5, 2 * np.pi / 5 - a, a)
    u = np.hypot(x, y) * np.cos(af)
    v = np.abs(np.hypot(x, y) * np.sin(af))
    out = []
    for uu, _ in PHOTO:
        sel = np.abs(u - uu) < 0.9
        out.append(np.percentile(v[sel], 99.5) if sel.sum() > 20 else np.nan)
    return np.array(out)


rows = []
for label, k in [('как есть', 1.0), ('уже на 10 %', 0.90), ('уже на 18 %', 0.82)]:
    tab = []
    for i, (u, z, r, f) in enumerate(BASE):
        tab.append((u, z, r if i < 3 else r * k, f))
    form.ARM = tab
    V, F = build()
    p = profile(V)
    d = p - PHOTO[:, 1]
    rows.append((label, k, p, float(np.sqrt(np.nanmean(d ** 2)))))
    print(label, len(V), round(rows[-1][3], 2), flush=True)

form.ARM = BASE
print()
print(f"{'вариант':>12} {'u, мм':>18} " + " ".join(f"{q[0]:5.0f}" for q in PHOTO))
print(f"{'фото':>12} {'полуширина':>18} " + " ".join(f"{q[1]:5.1f}" for q in PHOTO))
for label, k, p, rms in rows:
    print(f"{label:>12} {'':>18} " + " ".join(f"{x:5.1f}" for x in p) + f"   RMS {rms:.2f}")

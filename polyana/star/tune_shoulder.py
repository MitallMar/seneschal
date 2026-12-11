"""Серия по плечу луча: где начинается сужение. Метрика — RMS по промерам фото,
отдельно считаем вариант без точки 26 мм (её промер на фото может захватывать диск).
"""
import sys
import numpy as np
from scipy.ndimage import gaussian_filter
from skimage.measure import marching_cubes

sys.path.insert(0, r'C:\Polyana\Blender\star')
import form

PHOTO = np.array([(26.3, 13.6), (30.0, 10.5), (33.8, 9.5), (37.5, 8.5), (41.3, 8.2),
                  (45.0, 7.3), (48.8, 6.5), (52.5, 5.4), (56.3, 5.4), (60.0, 5.2),
                  (63.8, 5.1)])

TAIL = [(65.0, 6.05, 4.7, 0.56), (70.0, 6.25, 3.0, 0.64), (75.0, 6.40, 0.8, 0.85)]

CANDS = {
    'как есть': form.ARM,
    'плечо 26': [(0.0, 7.65, 9.0, 0.72), (10.0, 7.80, 12.0, 0.58), (18.0, 7.80, 13.5, 0.50),
                 (26.0, 7.10, 13.2, 0.44), (32.0, 6.70, 10.6, 0.50), (40.0, 6.20, 8.8, 0.52),
                 (48.0, 5.95, 7.2, 0.55), (56.0, 5.90, 5.8, 0.60)] + TAIL,
    'плечо 3 мм': [(0.0, 7.65, 9.0, 0.72), (10.0, 7.80, 12.0, 0.58), (18.0, 7.80, 13.5, 0.50),
                   (26.0, 7.10, 13.6, 0.44), (30.0, 6.90, 9.8, 0.52), (34.0, 6.60, 9.2, 0.53),
                   (42.0, 6.05, 7.9, 0.53), (50.0, 5.85, 6.6, 0.56), (58.0, 5.90, 5.2, 0.62)] + TAIL,
    'плечо шире': [(0.0, 7.65, 9.0, 0.72), (10.0, 7.80, 12.2, 0.58), (18.0, 7.80, 14.2, 0.50),
                   (27.0, 7.05, 13.8, 0.44), (34.0, 6.60, 10.4, 0.50), (42.0, 6.10, 8.6, 0.52),
                   (50.0, 5.90, 7.0, 0.55), (58.0, 5.90, 5.6, 0.60)] + TAIL,
}


def build(tab, h=0.35):
    form.ARM = tab
    X = np.arange(-84, 84, h, dtype='f')
    Y = np.arange(-84, 84, h, dtype='f')
    Z = np.arange(-3, 17, h, dtype='f')
    F = np.empty((len(X), len(Y), len(Z)), 'f')
    Yb, Zb = Y[None, :, None], Z[None, None, :]
    for i in range(0, len(X), 12):
        F[i:i + 12] = form.star_field(X[i:i + 12][:, None, None], Yb, Zb)
    F = gaussian_filter(F, 0.22 / h)
    V, Fc, _, _ = marching_cubes(F, 0, allow_degenerate=False, gradient_direction='ascent')
    return V * h + [-84, -84, -3]


def profile(V):
    x, y = V[:, 0], V[:, 1]
    a = np.mod(np.arctan2(y, x), 2 * np.pi / 5)
    af = np.where(a > np.pi / 5, 2 * np.pi / 5 - a, a)
    u = np.hypot(x, y) * np.cos(af)
    v = np.abs(np.hypot(x, y) * np.sin(af))
    return np.array([np.percentile(v[np.abs(u - uu) < 0.9], 99.5) for uu, _ in PHOTO])


SHOULDER_VARIANTS = {
    'плечо эллипс 13,4': (24.0, 13.4, 5.2, 5.2, 2.0),
    'плечо эллипс 14,2': (25.0, 14.2, 5.6, 5.4, 2.4),
}
out = {}
for name, sh in SHOULDER_VARIANTS.items():
    form.SHOULDER = sh
    V = build(form.ARM)
    p = profile(V)
    d = p - PHOTO[:, 1]
    out[name] = (p, float(np.sqrt(np.mean(d ** 2))), float(np.sqrt(np.mean(d[1:] ** 2))), len(V))
form.SHOULDER = None
for name, tab in CANDS.items():
    V = build(tab)
    p = profile(V)
    d = p - PHOTO[:, 1]
    out[name] = (p, float(np.sqrt(np.mean(d ** 2))), float(np.sqrt(np.mean(d[1:] ** 2))), len(V))
form.ARM = CANDS['как есть']

print(f"{'вариант':>12} " + " ".join(f"{q[0]:5.0f}" for q in PHOTO))
print(f"{'фото':>12} " + " ".join(f"{q[1]:5.1f}" for q in PHOTO))
for name, (p, rms, rms11, n) in out.items():
    print(f"{name:>12} " + " ".join(f"{x:5.1f}" for x in p) + f"  RMS {rms:.2f} (без 26 мм: {rms11:.2f})  {n} вершин")


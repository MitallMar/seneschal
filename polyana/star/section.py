"""Сечение луча плоскостью u = const: ширина, толщина, площадь.

Проверяет и форму, и сохранение объёма: сумма площадь×шаг по длине луча
должна совпадать у всех вариантов вытяжки.
"""
import sys
from pathlib import Path
import numpy as np

SEC = 2 * np.pi / 5


def folded(V):
    """u вдоль луча, v поперёк — в системе координат ближайшего луча."""
    x, y = V[:, 0], V[:, 1]
    th = np.arctan2(y, x)
    ph = np.round(th / SEC) * SEC
    d = th - ph
    r = np.hypot(x, y)
    return r * np.cos(d), r * np.sin(d)


def section(U, F, u0):
    """Точки пересечения поверхности с плоскостью u = u0 (в локальных координатах)."""
    a = U[:, 0][F] - u0
    cross = (a.min(1) < 0) & (a.max(1) > 0)
    idx = np.nonzero(cross)[0]
    if len(idx) == 0:
        return None
    f = F[idx]
    aa = a[idx]
    pts = []
    for i, j in ((0, 1), (1, 2), (2, 0)):
        ai, aj = aa[:, i], aa[:, j]
        m = (ai < 0) != (aj < 0)
        if not m.any():
            continue
        t = (ai[m] / (ai[m] - aj[m]))[:, None]
        pts.append(U[f[m, i]] + t * (U[f[m, j]] - U[f[m, i]]))
    if not pts:
        return None
    return np.concatenate(pts)


def profile(path, stations):
    d = np.load(path)
    V, F = d['V'], d['F']
    u, v = folded(V)
    U = np.stack([u, v, V[:, 2]], 1)
    rows = []
    for u0 in stations:
        P = section(U, F, u0)
        if P is None or len(P) < 6:
            rows.append((u0, np.nan, np.nan, np.nan))
            continue
        w = float(P[:, 1].max() - P[:, 1].min())
        h = float(P[:, 2].max() - P[:, 2].min())
        rows.append((u0, w, h, np.pi / 4 * w * h))
    return rows


if __name__ == '__main__':
    stations = [12, 16, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70]
    files = sys.argv[1:]
    res = {f: profile(f, stations) for f in files}
    labels = [Path(f).stem.replace('base_', 'A = ') for f in files]
    for k, title in ((1, 'ширина, мм'), (2, 'толщина, мм'), (3, 'площадь, мм²')):
        print(title)
        print(f"{'u':>4} " + " ".join(f"{lab:>9}" for lab in labels))
        for i, u0 in enumerate(stations):
            print(f"{u0:4.0f} " + " ".join(f"{res[f][i][k]:9.1f}" for f in files))
        print()
    print('объём участка луча (площадь × длина):')
    for f, lab in zip(files, labels):
        r = res[f]
        uu = np.array([q[0] for q in r if not np.isnan(q[3])])
        aa = np.array([q[3] for q in r if not np.isnan(q[3])])
        print(f"  {lab:>9}: {float(np.trapezoid(aa, uu)):9.0f} мм³")

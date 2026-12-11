"""Морская звезда Asterias rubens — форма из формулы. Миллиметры.

Собираем «поле расстояния»: в каждой точке число < 0 внутри, > 0 снаружи.
Форма = диск + пять одинаковых лучей; чтобы не считать пять раз, точку
складываем в один сектор 72° — звезда симметрична, результат тот же.
"""
import sys, time
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter
from scipy.sparse import coo_matrix
from skimage.measure import marching_cubes

H = float(sys.argv[1]) if len(sys.argv) > 1 else 0.35   # шаг сетки, мм
OUT = Path(r'C:\Polyana\Blender\star')
OUT.mkdir(parents=True, exist_ok=True)

N_ARM = 5
SEC = 2 * np.pi / N_ARM
HALF = SEC / 2

# --- профиль луча: u вдоль луча, z центр, r полуширина, flat сжатие по высоте
ARM = [
    (0.0,  7.65,  9.0, 0.72),
    (10.0, 7.80, 12.0, 0.58),
    (18.0, 7.80, 13.5, 0.50),
    (26.0, 7.10, 10.3, 0.55),
    (34.0, 6.55,  9.2, 0.53),
    (42.0, 6.05,  7.9, 0.53),
    (50.0, 5.85,  6.6, 0.56),
    (58.0, 5.90,  5.2, 0.62),
    (65.0, 6.05,  4.7, 0.56),
    (70.0, 6.25,  3.0, 0.64),
    (75.0, 6.40,  0.8, 0.85),
]
DISC = ((0.0, 0.0, 7.4), (16.0, 16.0, 6.8))   # центр, радиусы
# плечо луча: (центр u, полуширина, длина по u, высота, k склейки); None — выключено
SHOULDER = None
# растяжение эластичной зоны у основания: (амплитуда, начало, конец, мягкость перехода)
STRETCH = (float(__import__('os').environ.get('STAR_STRETCH', 0.0)), 10.0, 38.0, 12.0)


def sat(a):
    return np.clip(a, 0, 1)


def smooth(a):
    t = sat(a)
    return t * t * (3 - 2 * t)


def union(a, b, k):
    return np.minimum(a, b) - 0.25 / k * np.maximum(k - np.abs(a - b), 0) ** 2


def inter(a, b, k):
    return -union(-a, -b, k)


def ell(u, v, z, c, r):
    return (np.sqrt(((u - c[0]) / r[0]) ** 2 + ((v - c[1]) / r[1]) ** 2
                    + ((z - c[2]) / r[2]) ** 2) - 1) * min(r)


def arm_field(u, v, z):
    """Луч — цепочка эллиптических колбасок с сужением и подъёмом к кончику."""
    d = np.full(np.broadcast_shapes(u.shape, v.shape, z.shape), 200.0, 'f')
    for (u0, z0, r0, f0), (u1, z1, r1, f1) in zip(ARM, ARM[1:]):
        t = sat((u - u0) / (u1 - u0))
        uc = u0 + t * (u1 - u0)
        zc = z0 + t * (z1 - z0)
        rr = r0 + t * (r1 - r0)
        ff = f0 + t * (f1 - f0)
        dd = np.sqrt((u - uc) ** 2 + v * v + ((z - zc) / ff) ** 2) - rr
        d = union(d, dd, 1.7).astype('f')
    return d


def star_field(x, y, z):
    r = np.sqrt(x * x + y * y)
    th = np.mod(np.arctan2(y, x), SEC)
    th = np.where(th > HALF, SEC - th, th)
    u = r * np.cos(th)
    v = r * np.sin(th)
    d = union(arm_field(u, v, z), ell(u, v, z, DISC[0], DISC[1]), 3.4)
    if SHOULDER:
        cu, ry, rx, rz, ks = SHOULDER
        d = union(d, ell(u, v, z, (cu, 0.0, 6.7), (rx, ry, rz)), ks)
    d = inter(d, -z, 1.1)              # плоский низ: звезда лежит на грунте
    return d.astype('f')


if __name__ == '__main__':
    t0 = time.time()
    X = np.arange(-84, 84, H, dtype='f')
    Y = np.arange(-84, 84, H, dtype='f')
    Z = np.arange(-3, 17, H, dtype='f')
    field = np.empty((len(X), len(Y), len(Z)), 'f')
    Yb = Y[None, :, None]
    Zb = Z[None, None, :]
    for i in range(0, len(X), 12):
        field[i:i + 12] = star_field(X[i:i + 12][:, None, None], Yb, Zb)
    print('field', round(time.time() - t0, 1), flush=True)

    field = gaussian_filter(field, 0.22 / H)
    V, F, N, _ = marching_cubes(field, 0, allow_degenerate=False, gradient_direction='ascent')
    V *= H
    V += [-84, -84, -3]
    print('raw', len(V), flush=True)

    # --- растяжение эластичной зоны у основания луча ---
    # объём луча сохраняется: тянем вдоль оси, сечение сжимаем как 1/sqrt(s)
    if STRETCH[0] > 0:
        A_, U0, U1, W_ = STRETCH
        th = np.arctan2(V[:, 1], V[:, 0])
        ph = np.round(th / SEC) * SEC
        dd = th - ph
        rr0 = np.hypot(V[:, 0], V[:, 1])
        uu = rr0 * np.cos(dd)
        vv = rr0 * np.sin(dd)
        grid = np.arange(0, 95, 0.05)
        sm = 1 + A_ * smooth((grid - U0) / W_) * (1 - smooth((grid - U1) / W_))
        du = np.concatenate([[0.0], np.cumsum(sm[1:] - 1) * 0.05])
        u2 = uu + np.interp(uu, grid, du)
        q = 1.0 / np.sqrt(np.interp(uu, grid, sm))
        v2 = vv * q
        zk = np.array([a[0] for a in ARM])
        zz = np.array([a[1] for a in ARM])
        zc = np.interp(uu, zk, zz)
        z2 = zc + (V[:, 2] - zc) * q
        V[:, 0] = u2 * np.cos(ph) - v2 * np.sin(ph)
        V[:, 1] = u2 * np.sin(ph) + v2 * np.cos(ph)
        V[:, 2] = z2
        span = float(np.hypot(V[:, 0], V[:, 1]).max())
        V[:, :2] *= 75.5 / span
        print('stretch', round(span, 1), '-> 75.5', flush=True)

    def normals(V, F):
        t = V[F]
        n = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])
        if (n * t[:, 0]).sum() < 0:
            F[:] = F[:, ::-1]
            n *= -1
        ns = np.stack([np.bincount(F.ravel(), weights=a.repeat(3), minlength=len(V))
                       for a in n.T], axis=1).astype('f')
        return ns / np.maximum(np.linalg.norm(ns, axis=1, keepdims=True), 1e-8)

    A = coo_matrix((np.ones(F.size, 'f'), (F.ravel(), np.roll(F, 1, 1).ravel())),
                   shape=(len(V), len(V))).tocsr()
    degree = np.maximum(A.sum(axis=1).A, 1)
    for f in [.5, .53, -.42, .51, -.47]:
        V += f * ((A @ V) / degree - V)
    N = normals(V, F)
    V = V.astype('f')
    print('mesh', len(V), len(F), 'bbox', V.min(0).round(2), V.max(0).round(2),
          round(time.time() - t0, 1))
    np.savez(OUT / 'base.npz', V=V, F=F.astype('i'), N=N)
    print('saved', OUT / 'base.npz')







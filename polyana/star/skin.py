"""Кожа морской звезды: иглы, борозды, рот, асимметрия и окрас в вершинах.

Читает base.npz, пишет skin.npz (V, F, C).
"""
import time
from pathlib import Path
import numpy as np
from scipy.ndimage import map_coordinates
from scipy.spatial import cKDTree

ROOT = Path(r'C:\Polyana\Blender\star')
t0 = time.time()
d = np.load(ROOT / 'base.npz')
V = d['V'].astype('f')
F = d['F']
N = d['N'].astype('f')

R_TIP = 75.5
SEC = 2 * np.pi / 5


def sat(a):
    return np.clip(a, 0, 1)


def smooth(a):
    t = sat(a)
    return t * t * (3 - 2 * t)


def rgb(a, b, c):
    return (np.array((a, b, c), 'f') / 255) ** 2.2


def mix(a, b, f):
    """a и b — либо цвет, либо массив цветов; f — маска (N,)"""
    f = f[:, None] if np.ndim(f) == 1 else f
    return a * (1 - f) + b * f


rng = np.random.default_rng(704)
def noise(scale, coords=None, order=3):
    c = V if coords is None else coords
    if np.isscalar(scale):
        scale = (scale, scale, scale)
    s = np.asarray(scale, 'f')
    grid = rng.standard_normal(tuple(np.ceil([180, 180, 180] / s).astype(int) + 3), dtype='f')
    return map_coordinates(grid, ((c + 90) / s + 1).T, order=order, mode='wrap', prefilter=False) \
        * (1.73 if order == 1 else 2.85)


# ---------------- 1. асимметрия ----------------
x, y, z = V.T
th = np.arctan2(y, x)
r = np.hypot(x, y)

A0, A1 = np.radians(1.6), np.radians(4.2)     # закрутка лучей, растёт к кончику
warp = A0 + A1 * smooth((r - 8) / 62)
th2 = th + warp * np.sin(5 * th + 0.7)
r2 = r * (1 + 0.042 * np.cos(5 * th + 1.9) * smooth((r - 12) / 40))
V[:, 0] = r2 * np.cos(th2)
V[:, 1] = r2 * np.sin(th2)
V[:, 2] += 1.5 * smooth((r - 42) / 30) ** 2          # кончики подняты
V[:, 2] = np.maximum(V[:, 2], 0.0)
print('warp', round(time.time() - t0, 1), flush=True)

# ---------------- 2. координаты луча ----------------
x, y, z = V.T
nx, ny, nz = N.T
a = np.mod(np.arctan2(y, x), SEC)
side = np.where(a > SEC / 2, -1.0, 1.0)
af = np.where(a > SEC / 2, SEC - a, a)
r = np.hypot(x, y)
u = r * np.cos(af)
v = side * r * np.sin(af)

# реальная полуширина луча по сетке
bins = np.arange(0, 80.0, 1.0)
idx = np.clip(np.digitize(u, bins) - 1, 0, len(bins) - 1)
wr = np.zeros(len(bins), 'f')
for b in range(len(bins)):
    sel = idx == b
    if sel.sum() > 20:
        wr[b] = np.percentile(np.abs(v[sel]), 99.5)
wr = np.convolve(np.r_[wr[:1], wr, wr[-1:]], np.ones(5) / 5, 'same')[1:-1]
w = np.interp(u, bins, wr)

# ---------------- 3. иглы рядами ----------------
top = smooth((nz + 0.05) / 0.45)          # 1 сверху, 0 снизу
zone_tip = 1 - 0.45 * smooth((u - 58) / 14)

ROWS = [
    # смещение от края, шаг, r_u, r_v, высота, от u, до u
    (1.30, 2.10, 1.15, 1.00, 2.30, 3.0, 74.5),   # краевые иглы
    (3.10, 2.25, 1.05, 0.95, 1.85, 5.0, 71.0),   # второй краевой ряд
    (4.90, 2.45, 0.95, 0.90, 1.55, 8.0, 68.0),   # третий ряд к центру
]
row_h = np.zeros(len(V), 'f')
spine = np.zeros(len(V), 'f')
for off, pitch, ru, rv, amp, u0, u1 in ROWS:
    for s in (1.0, -1.0):
        vk = s * (w - off)
        ph = 0.0 if s > 0 else 0.5
        jig = 0.14 * np.sin(u * 0.53 + s * 1.7) + 0.06 * np.sin(u * 1.31 + s)
        dd = np.mod(u / pitch + ph + jig, 1.0)
        dd = np.minimum(dd, 1 - dd) * pitch
        dv = v - vk - 0.45 * np.sin(u * 0.23 + s * 2.1)
        q = np.sqrt((dd / ru) ** 2 + (dv / rv) ** 2)
        hgt = amp * (0.72 + 0.28 * np.sin(u * 0.37 + s)) * np.maximum(1 - q, 0) ** 1.25
        zone = smooth((u - u0) / 3.0) * smooth((u1 - u) / 3.0) * zone_tip
        hgt *= zone * (0.35 + 0.65 * top)
        row_h += hgt
        spine += hgt

# иглы по верху луча, четыре ряда
for frac, pitch, ru, rv, amp in [(0.0, 2.60, 0.95, 0.90, 1.35),
                                 (0.34, 2.75, 0.90, 0.88, 1.20),
                                 (0.62, 2.90, 0.85, 0.85, 1.05)]:
    for s in ((1.0, -1.0) if frac > 0 else (1.0,)):
        vk = s * frac * w
        jig = 0.16 * np.sin(u * 0.61 + s * 2.3) + 0.07 * np.sin(u * 1.7)
        dd = np.mod(u / pitch + (0.25 if s < 0 else 0) + jig, 1.0)
        dd = np.minimum(dd, 1 - dd) * pitch
        dv = v - vk - 0.5 * np.sin(u * 0.19 + s * 1.4)
        q = np.sqrt((dd / ru) ** 2 + (dv / rv) ** 2)
        hgt = amp * (0.70 + 0.30 * np.sin(u * 0.41 + s * 3.1)) * np.maximum(1 - q, 0) ** 1.25
        zone = smooth((u - 2) / 4.0) * smooth((70 - u) / 4.0) * zone_tip
        hgt *= zone * top
        row_h += hgt
        spine += hgt

# ---------------- 3б. случайные крупные иглы ----------------
cnt = 900
wgt = top * (0.30 + 0.70 * np.exp(-(u / 42.0) ** 2)) * smooth((74 - u) / 8)
cand = rng.choice(len(V), cnt, replace=False, p=wgt / wgt.sum())
cent = V[cand]
rad = rng.uniform(0.55, 1.30, cnt).astype('f')
amp2 = rng.uniform(0.80, 1.95, cnt).astype('f')
tree = cKDTree(cent)
dist, jj = tree.query(V, k=2, distance_upper_bound=3.2, workers=6)
jj = np.minimum(jj, cnt - 1)
q = dist / rad[jj]
hgt = (amp2[jj] * np.maximum(1 - q, 0) ** 1.3).max(axis=1) * top
row_h += hgt
spine += hgt
# ---------------- 4. зерно и бугорки ----------------
grain = 0.070 * noise(2.2) + 0.050 * noise(0.85) + 0.035 * noise(0.33)
grain *= top * (0.5 + 0.5 * smooth((30 - np.abs(v)) / 12))
# мелкие бугорки между иглами
tuber = 0.42 * np.maximum(noise(5.0) - 0.35, 0) ** 1.1 * top * (1 - smooth((u - 60) / 18))

# ---------------- 5. низ: борозда, ножки, рот ----------------
bot = smooth((-nz - 0.20) / 0.35)
groove = np.exp(-(v / 3.1) ** 2) * bot * smooth((u - 1) / 3) * smooth((70 - u) / 6)
feet = np.zeros(len(V), 'f')
for vk in (-2.5, -0.9, 0.9, 2.5):
    dd = np.mod(u / 1.55, 1.0)
    dd = np.minimum(dd, 1 - dd) * 1.55
    q = np.sqrt((dd / 0.5) ** 2 + ((v - vk) / 0.42) ** 2)
    feet += 0.42 * np.maximum(1 - q, 0) * groove
pent = 1 + 0.20 * np.cos(5 * np.arctan2(y, x) + 0.6)
_rn_mth = smooth((5.6 / pent - np.hypot(x, y)) / 2.4) * bot
mth = _rn_mth

h = row_h + tuber + grain - 1.75 * groove + feet - 2.35 * mth
h *= 1 - 0.85 * smooth((1.6 - z) / 1.2) * (1 - bot)      # не трогаем боковину у грунта
V += N * h[:, None]
V[:, 2] = np.maximum(V[:, 2], 0.0)
print('spines', round(time.time() - t0, 1), 'max spine', round(float(spine.max()), 2), flush=True)

# ---------------- 6. окрас ----------------
orange = rgb(188, 64, 28)
deep = rgb(136, 36, 24)
pale = rgb(224, 146, 92)
white = rgb(240, 226, 204)
cream = rgb(222, 192, 158)
dark = rgb(44, 20, 15)

tint = 0.5 + 0.11 * noise(11.0) + 0.07 * noise(4.5) + 0.04 * noise(1.6)
base = mix(deep, orange, sat(0.35 + 0.55 * smooth((np.hypot(x, y) - 6) / 26)))
base = mix(base, pale, sat(0.40 * (tint - 0.45)))
edge = smooth((np.abs(v) - 0.72 * w) / (0.22 * w + 1e-3))
base = mix(base, pale, 0.42 * edge)
base = mix(base, white, sat((spine - 1.15) / 1.15) ** 2.0 * 0.62)
base = mix(base, cream, bot * 0.85)
base = mix(base, pale, groove * 0.5)
base = mix(base, dark, mth * 0.78)
C = base * (1 + 0.05 * noise(1.1)[:, None])

np.savez(ROOT / 'skin.npz', V=V.astype('f'), F=F, C=C.astype('f'))
print('saved', ROOT / 'skin.npz', len(V), len(F),
      'bbox', V.min(0).round(1), V.max(0).round(1), round(time.time() - t0, 1))







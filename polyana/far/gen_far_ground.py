# gen_far_ground.py — дальняя земля «Великого леса» (этап 2): кольцо от края участка (±40 м) до 40 км,
# пологое возвышение под участком, спуск к пойме и реке в 1,5–2,5 км к югу, увалы, хребет на юго-востоке (12–22 км).
# Кривизна Земли (R 6360 км, как у Sky Atmosphere) — край земли сходится с горизонтом неба.
# Выход (координаты файла = координаты Unreal, см; X север, Y восток, Z вверх):
#   far_ground.obj, far_river.obj, far_mask.png (R луг/пойма, G вода, B лес), far_meta.json
# Запуск: python3 gen_far_ground.py <папка_выхода>
import json, math, sys, os
import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else '.'
R_EARTH = 6360000.0          # м
INNER = 39.0                 # м, внутренняя граница — квадрат чуть внутри Mesh Terrain (±40 м)
R_MAX = 40000.0              # м
N_ANG = 1080                 # 0,33°
STEP0, GROW, STEP_MAX = 2.0, 1.05, 250.0
RIVER_Z = -56.0              # м, уровень воды
SEED = 7

# сетка высот участка (от gf_trees.dump() в Unreal); по умолчанию — рядом со скриптом
GRID = os.environ.get('GF_TREES_DATA', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'gf_trees_data.json'))

rng = np.random.default_rng(SEED)


# ---------- шум: фрактальный value noise на хешированной решётке (детерминированно) ----------
def _hash(ix, iy, seed):
    h = (ix * 374761393 + iy * 668265263 + seed * 2147483647) & 0xFFFFFFFF
    h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF
    return ((h ^ (h >> 16)) & 0xFFFF) / 65535.0 * 2 - 1


def vnoise(x, y, wl, seed):
    fx, fy = np.asarray(x) / wl, np.asarray(y) / wl
    ix, iy = np.floor(fx).astype(np.int64), np.floor(fy).astype(np.int64)
    u, v = fx - ix, fy - iy
    u = u * u * u * (u * (u * 6 - 15) + 10); v = v * v * v * (v * (v * 6 - 15) + 10)
    a = _hash(ix, iy, seed); b = _hash(ix + 1, iy, seed); c = _hash(ix, iy + 1, seed); d = _hash(ix + 1, iy + 1, seed)
    return a * (1 - u) * (1 - v) + b * u * (1 - v) + c * (1 - u) * v + d * u * v


def fbm(x, y, wl, octaves, seed, gain=0.5, lac=2.03):
    s, a, w, norm = 0.0, 1.0, wl, 0.0
    for o in range(octaves):
        # поворот каждой октавы — без выравнивания по осям
        ang = 0.6 * o + seed
        xr = x * math.cos(ang) - y * math.sin(ang); yr = x * math.sin(ang) + y * math.cos(ang)
        s = s + a * vnoise(xr, yr, w, seed * 31 + o)
        norm += a; a *= gain; w /= lac
    return s / norm


def smooth(e0, e1, v):
    t = np.clip((v - e0) / (e1 - e0), 0, 1)
    return t * t * (3 - 2 * t)


# ---------- река ----------
def river_x(y):
    """Осевая реки: x (м, на юг отрицательный) от y."""
    return (-2500.0 + 700.0 * np.sin(2 * np.pi * y / 6500.0 + 0.9) + 250.0 * np.sin(2 * np.pi * y / 1900.0 + 2.3)
            + 90.0 * np.sin(2 * np.pi * y / 700.0 + 0.4))


def river_w(y):
    return 240.0 + 50.0 * np.sin(2 * np.pi * y / 5100.0 + 1.7)


_RY = np.arange(-60000.0, 60000.0, 5.0)
_RX = None
_TREE = None


def river_dist(x, y):
    """Расстояние до осевой (м), знак: + к северу от реки."""
    global _RX, _TREE
    if _TREE is None:
        from scipy.spatial import cKDTree
        _RX = river_x(_RY); _TREE = cKDTree(np.stack([_RX, _RY], -1))
    x = np.asarray(x, float); y = np.asarray(y, float)
    d, _ = _TREE.query(np.stack([x.ravel(), y.ravel()], -1), workers=-1)
    d = d.reshape(x.shape)
    return np.where(x >= river_x(y), d, -d)


# ---------- пойма ----------
# 09.12 (v2): с нашей (северной) стороны пойма-луг шире — 380 м вместо 110: иначе с высоты начала ролика реку в 2 км
# закрывали верхушки леса на краю поймы (видна была на 1 направлении из 13, стало 9 при камере на 110 м)
FP_NORTH, FP_SOUTH = 380.0, 110.0


def floodplain(y, s):
    """Полуширина поймы от осевой реки (м); s — знаковое расстояние до осевой (+ к северу)."""
    hw = river_w(y) / 2
    return hw + np.where(s > 0, FP_NORTH + 80.0 * np.sin(2 * np.pi * y / 3300.0),
                         FP_SOUTH + 60.0 * np.sin(2 * np.pi * y / 3300.0))


# ---------- высоты ----------
def height_raw(x, y):
    """Высота (м) без кривизны и без подъёма участка. x, y — м."""
    r = np.hypot(x, y)
    s = river_dist(x, y)
    a = np.abs(s)
    hw = river_w(y) / 2
    fp = floodplain(y, s)                                            # пойма
    # долина: возвышение 0 → пойма −55 за ~1,4 км; к северу (участок) склон длиннее, к югу — короче
    slope_len = np.where(s > 0, 2400.0, 900.0)   # v2: к северу длиннее (пойма шире — иначе участок на крутом склоне)
    valley = -55.0 * (1 - smooth(fp, fp + slope_len, a))
    bed = np.where(a < hw, -2.0 * (1 - (a / hw) ** 2), 0.0)          # русло под водой
    bank = 0.6 * smooth(hw, hw + 30, a) * (1 - smooth(hw + 30, fp, a))
    # увалы: у участка почти плоско, дальше сильнее; в пойме гаснут
    amp_r = smooth(60.0, 600.0, r)
    amp_v = smooth(fp, fp + 400.0, a)
    roll = (2.0 * fbm(x, y, 220.0, 3, 1) + (9.0 * fbm(x, y, 900.0, 3, 2) + 16.0 * fbm(x, y, 3200.0, 3, 3)) * amp_r) * amp_v
    # хребет на юго-востоке: 2–3 гряды вдоль запад–восток, x −12…−22 км, восточная половина
    east = smooth(-6000.0, 6000.0, y) * (1 - smooth(30000.0, 38000.0, y))
    ridge = 0.0
    for xc, hgt, wid in ((-13000.0, 120.0, 1800.0), (-16500.0, 190.0, 2200.0), (-20500.0, 260.0, 2600.0)):
        prof = np.exp(-((x - xc - 600.0 * np.sin(y / 4100.0)) / wid) ** 2)
        rn = 1 - np.abs(fbm(x, y, 2600.0, 5, 4, gain=0.55))         # гребни (ridged)
        ridge = ridge + hgt * prof * (0.65 + 0.35 * rn)
    ridge = ridge * east
    # за рекой к югу — лёгкий подъём к хребту
    south_rise = 15.0 * smooth(0.0, 6000.0, -(x - river_x(y)))
    h = valley + bed + bank + roll + ridge + south_rise
    return h


def _lift_f(x, y):
    """Где действует подъём участка: у участка 1, к 2,5 км 0; в пойме и у её края 0 (вода остаётся на уровне)."""
    sd = river_dist(x, y); a = np.abs(sd)
    fp = floodplain(y, sd)
    return (1 - smooth(400.0, 2500.0, np.hypot(x, y))) * smooth(fp + 50.0, fp + 1100.0, a)


LIFT = -float(height_raw(np.array(0.0), np.array(0.0))) / float(_lift_f(np.array(0.0), np.array(0.0)))


def height(x, y):
    return height_raw(x, y) + LIFT * _lift_f(x, y)


def curvature(x, y):
    return -(x * x + y * y) / (2 * R_EARTH)


# ---------- стык с участком ----------
def edge_match():
    D = json.load(open(GRID))
    G = D['ground']; Z = np.array(G['z']) / 100.0; s = G['step'] / 100.0; x0 = G['x0'] / 100.0; n = G['n']

    def g(x, y):
        fx = (x - x0) / s; fy = (y - y0) / s
        i = int(np.clip(np.floor(fx), 0, n - 2)); j = int(np.clip(np.floor(fy), 0, n - 2)); u = fx - i; v = fy - j
        return Z[i, j] * (1 - u) * (1 - v) + Z[i + 1, j] * u * (1 - v) + Z[i, j + 1] * (1 - u) * v + Z[i + 1, j + 1] * u * v
    y0 = x0
    return g


def build():
    g = edge_match()
    th = np.linspace(0, 2 * np.pi, N_ANG, endpoint=False)
    c, sn = np.cos(th), np.sin(th)
    r0 = INNER / np.maximum(np.abs(c), np.abs(sn))                     # квадрат ±39 м
    # кольца: шаг 2 м, растёт ×1,05 до 250 м; форма — от квадрата к кругу за ~300 м
    d = [0.0]; st = STEP0
    while d[-1] < R_MAX:
        d.append(d[-1] + st); st = min(st * GROW, STEP_MAX)
    d = np.array(d)
    nr = len(d)
    # точки
    rr = r0[None, :] + d[:, None]
    circ = smooth(0.0, 300.0, d)[:, None]
    rr = rr * (1 - circ) + (np.maximum(rr, 0) * 0 + (INNER * 1.2 + d[:, None])) * circ
    X = rr * c[None, :]; Y = rr * sn[None, :]
    H = height(X, Y)
    # стык: у края участка — высота края (−0,3 м, под землю участка), к 60 м — поле
    edge = np.array([g(X[0, j] - 1.0 * np.sign(X[0, j]) * (abs(X[0, j]) >= INNER - 0.01),
                       Y[0, j] - 1.0 * np.sign(Y[0, j]) * (abs(Y[0, j]) >= INNER - 0.01)) for j in range(N_ANG)]) - 0.3
    wgt = 1 - smooth(0.0, 25.0, d)[:, None]
    H = H * (1 - wgt) + edge[None, :] * wgt
    Zc = H + curvature(X, Y)
    return X, Y, Zc, H, d


def write_obj(path, V, UV, F, name):
    with open(path, 'w') as f:
        f.write('# %s\no %s\nusemtl %s\n' % (name, name, name))
        for v in V:
            f.write('v %.1f %.1f %.1f\n' % (v[0], v[1], v[2]))
        for t in UV:
            f.write('vt %.5f %.5f\n' % (t[0], t[1]))
        for a, b, cc in F:
            f.write('f %d/%d %d/%d %d/%d\n' % (a + 1, a + 1, b + 1, b + 1, cc + 1, cc + 1))


def main():
    os.makedirs(OUT, exist_ok=True)
    X, Y, Z, H, d = build()
    nr, na = X.shape
    V = np.stack([X * 100, Y * 100, Z * 100], -1).reshape(-1, 3)
    UV = np.stack([X / 100.0, Y / 100.0], -1).reshape(-1, 2)          # 1 UV = 100 м
    idx = np.arange(nr * na).reshape(nr, na)
    F = []
    for i in range(nr - 1):
        for j in range(na):
            a, b = idx[i, j], idx[i, (j + 1) % na]
            c2, d2 = idx[i + 1, j], idx[i + 1, (j + 1) % na]
            # обход против часовой сверху (нормаль вверх) в координатах Unreal (левосторонних) — проверить после импорта
            F.append((a, c2, b)); F.append((b, c2, d2))
    write_obj(os.path.join(OUT, 'far_ground.obj'), V, UV, F, 'M_Far_Ground')
    # ---------- река: лента по осевой ----------
    ys = np.arange(-38000.0, 38000.0, 40.0)
    xs = river_x(ys); ws = river_w(ys)
    dxdy = np.gradient(xs, ys)
    nx, ny = 1 / np.sqrt(1 + dxdy ** 2), -dxdy / np.sqrt(1 + dxdy ** 2)   # нормаль к осевой (по x)
    RV, RUV, RF = [], [], []
    along = np.concatenate([[0], np.cumsum(np.hypot(np.diff(xs), np.diff(ys)))])
    K = 5
    for i in range(len(ys)):
        for k in range(K):
            u = k / (K - 1)
            off = (u - 0.5) * (ws[i] + 16.0)                              # +8 м заходит под берег
            px, py = xs[i] + nx[i] * off, ys[i] + ny[i] * off
            pz = RIVER_Z + curvature(px, py)
            RV.append((px * 100, py * 100, pz * 100)); RUV.append((u, along[i] / 100.0))
    for i in range(len(ys) - 1):
        for k in range(K - 1):
            a = i * K + k; b = a + 1; c2 = a + K; d2 = c2 + 1
            RF.append((a, c2, b)); RF.append((b, c2, d2))
    keep = np.hypot(np.array(RV)[:, 0], np.array(RV)[:, 1]) < R_MAX * 100 * 0.98
    write_obj(os.path.join(OUT, 'far_river.obj'), RV, RUV, RF, 'M_Far_River')
    # ---------- маска (мировые XY ±40 км) ----------
    from PIL import Image
    N = 4096; half = 40000.0
    g1 = (np.arange(N) + 0.5) / N * 2 * half - half
    MX, MY = np.meshgrid(g1, g1, indexing='ij')   # [i, j] = (x, y); картинка: строка = x? — см. meta
    s = river_dist(MX, MY); a = np.abs(s); hw = river_w(MY) / 2
    fp = floodplain(MY, s)
    meadow = 1 - smooth(fp - 40, fp + 120, a)
    water = 1 - smooth(hw - 5, hw + 5, a)
    hh = height(MX, MY)
    forest = (1 - meadow) * (1 - smooth(200.0, 320.0, hh))         # выше 200–320 м на хребте лес редеет
    img = np.stack([meadow, water, forest], -1)
    img = (np.clip(img, 0, 1) * 255).astype(np.uint8)
    # строка картинки = индекс y (сверху вниз от −Y к +Y)? — делаем так: строка = x (от +X сверху), столбец = y (от −Y слева)
    img = img[::-1, :, :]                                             # строка 0 = x = +40 км (север сверху)
    Image.fromarray(img, 'RGB').save(os.path.join(OUT, 'far_mask.png'))
    meta = dict(inner=INNER, r_max=R_MAX, n_ang=N_ANG, rings=int(nr), river_z=RIVER_Z, verts=int(len(V)), tris=len(F),
                river_tris=len(RF), mask=dict(size=N, half_m=half, layout='row 0 = +X (north), col 0 = -Y (west)'),
                h_at=dict(plot=float(height(np.array(0.0), np.array(0.0))), lift=LIFT,
                          river_at_y0_x=float(river_x(np.array(0.0)))))
    json.dump(meta, open(os.path.join(OUT, 'far_meta.json'), 'w'), indent=1)
    print(meta)


if __name__ == '__main__':
    main()

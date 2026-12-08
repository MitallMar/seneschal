# Полянка «Великий лес» — план-схема и рельеф v2 (08.12.2026).
# Оси: +X — север, +Y — восток (Blender и Unreal совпадают по проверке 08.12), метры, начало — центр поляны.
# Модуль без bpy: план (деревья, тропа, болото, стоянка) и функция высот heights(X, Y).
import json, math
import numpy as np

SEED = 11
EXTENT = 40.0                    # земля 80×80 м
WATER_Z = -1.25                  # уровень воды болота

# --- поляна (прогалина под пологом), неровный эллипс 30 (С–Ю) × 20 (З–В) ---
CLEARING = dict(cx=0.0, cy=0.0, ax=15.0, ay=10.0)
# --- сухое возвышение под стоянку ---
CAMP = dict(cx=-3.0, cy=-1.5, r=5.5, h=0.55)
# --- проход к воде 4–5 м, скользкий спуск, валун для лягушки ---
ACCESS = dict(x0=-1.5, x1=3.0, y_top=8.5, y_water=14.2)
BOULDER = dict(x=1.6, y=14.7, r=0.65, top=WATER_Z + 0.55)
# --- тропа на западе, за полосой деревьев ---
PATH = dict(y0=-23.0, amp=2.2, wave=17.0, width=1.0)
# --- подход от тропы к поляне (естественный, узкий) с северо-запада ---
APPROACH = [(-9.0, -21.5), (-10.5, -16.0), (-11.0, -11.0), (-9.5, -7.5)]
# --- поваленные стволы (меши потом; в рельефе — небольшая ложбина под ними) ---
LOGS = [((9.0, -9.5), (13.5, -3.0), 0.7), ((5.0, 12.0), (11.5, 19.0), 0.6)]
# --- валуны у края поляны (меши потом) ---
ROCKS = [(-13.2, 4.0, 0.9), (12.0, 6.5, 0.7), (-6.0, 9.8, 0.5), (7.5, -11.2, 0.8)]


def shore_y(x):
    """Линия берега болота (восток), извилистая."""
    return 14.2 + 1.6 * np.sin(x / 6.3 + 0.7) + 0.9 * np.sin(x / 2.7 + 2.1)


def path_y(x):
    return PATH['y0'] + PATH['amp'] * np.sin(x / PATH['wave'] * 2 * math.pi / 2.0 + 0.4)


def _poisson(rng, n_try, box, min_d, existing, reject):
    pts = []
    for _ in range(n_try):
        p = (rng.uniform(box[0], box[1]), rng.uniform(box[2], box[3]))
        if reject(p):
            continue
        if all((p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2 >= (min_d(p) + min_d(q)) ** 2 / 4 for q in existing + pts):
            pts.append(p)
    return pts


def in_clearing(x, y, pad=0.0):
    c = CLEARING
    # неровный край: радиус по углу
    a = math.atan2((y - c['cy']) / c['ay'], (x - c['cx']) / c['ax'])
    wob = 1.0 + 0.12 * math.sin(3 * a + 0.8) + 0.07 * math.sin(5 * a + 2.0)
    return ((x - c['cx']) / c['ax']) ** 2 + ((y - c['cy']) / c['ay']) ** 2 <= (wob + pad) ** 2


def make_trees():
    rng = np.random.default_rng(SEED)
    trees = []
    # исполины по краю поляны — «стены» прогалины (диаметр 1.1–1.6 м)
    edge = [(-14.5, -6.5), (-15.5, 3.0), (-8.0, 11.2), (6.5, 10.8), (14.0, 4.5), (15.0, -5.0),
            (8.5, -12.0), (-2.0, -12.6), (-12.0, -10.8), (16.5, 9.0)]
    for x, y in edge:
        trees.append(dict(x=x, y=y, kind='pine_giant', d=round(float(rng.uniform(1.15, 1.6)), 2)))
    # прочие сосны разного возраста вокруг (не на поляне, не на тропе, не в воде)
    def reject(p):
        x, y = p
        return (in_clearing(x, y, 0.15) or abs(y - path_y(x)) < 1.6 or y > shore_y(x) - 0.5
                or any(abs(x - a) < 1.2 and abs(y - b) < 1.2 for a, b in APPROACH))
    giants = _poisson(rng, 4000, (-EXTENT + 2, EXTENT - 2, -EXTENT + 2, shore_y(0) + 2), lambda p: 9.0,
                      [(t['x'], t['y']) for t in trees], reject)
    for x, y in giants:
        trees.append(dict(x=round(x, 2), y=round(y, 2), kind='pine_giant', d=round(float(rng.uniform(1.0, 1.5)), 2)))
    mids = _poisson(rng, 6000, (-EXTENT + 1, EXTENT - 1, -EXTENT + 1, EXTENT - 1), lambda p: 4.5,
                    [(t['x'], t['y']) for t in trees], reject)
    for x, y in mids:
        near_swamp = y > shore_y(x) - 9
        swampy = near_swamp and rng.random() < 0.75
        kind = rng.choice(['alder', 'willow', 'birch', 'alder']) if swampy else rng.choice(['pine_mid', 'pine_mid', 'pine_young', 'spruce'])
        trees.append(dict(x=round(x, 2), y=round(y, 2), kind=str(kind), d=round(float(rng.uniform(0.25, 0.7)), 2)))
    # сухостой и затопленные стволы в болоте
    for x, y in _poisson(rng, 800, (-EXTENT + 2, EXTENT - 2, 18, EXTENT - 2), lambda p: 6.0, [], lambda p: p[1] < shore_y(p[0]) + 2):
        trees.append(dict(x=round(x, 2), y=round(y, 2), kind='snag', d=round(float(rng.uniform(0.3, 0.6)), 2)))
    return trees


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def vnoise(X, Y, cell, amp, seed):
    r = np.random.default_rng(seed)
    gx = int((X.max() - X.min()) / cell) + 4
    gy = int((Y.max() - Y.min()) / cell) + 4
    G = r.uniform(-1, 1, (gy, gx))
    u = (X - X.min()) / cell + 1
    v = (Y - Y.min()) / cell + 1
    i = np.floor(u).astype(int); j = np.floor(v).astype(int)
    fu = u - i; fv = v - j
    su = smooth(fu); sv = smooth(fv)
    a = G[j, i]; b = G[j, i + 1]; c = G[j + 1, i]; d = G[j + 1, i + 1]
    return amp * (a + (b - a) * su + (c - a) * sv + (a - b - c + d) * su * sv)


def seg_dist(X, Y, p, q):
    px, py = p; qx, qy = q
    dx, dy = qx - px, qy - py
    t = np.clip(((X - px) * dx + (Y - py) * dy) / (dx * dx + dy * dy), 0, 1)
    return np.hypot(X - (px + t * dx), Y - (py + t * dy))


def heights(X, Y, trees):
    """Высоты земли (м) на сетке X, Y."""
    Z = np.zeros_like(X)
    # общий уклон: запад (тропа, лес) чуть выше, к болоту на восток — ниже
    Z += -0.012 * Y
    # крупные волны и бугры леса
    Z += vnoise(X, Y, 14.0, 0.55, SEED) + vnoise(X, Y, 6.0, 0.22, SEED + 1)
    Z += vnoise(X, Y, 2.2, 0.07, SEED + 2) + vnoise(X, Y, 0.7, 0.02, SEED + 3)
    # сухое возвышение стоянки: плоская макушка, уступы на север и восток
    c = CAMP
    rr = np.hypot(X - c['cx'], (Y - c['cy']) * 1.15)
    ang = np.arctan2(Y - c['cy'], X - c['cx'])
    rim = c['r'] * (1 + 0.16 * np.sin(2 * ang + 1.3) + 0.09 * np.sin(5 * ang + 0.4) + 0.05 * np.sin(9 * ang))
    plateau = smooth((rim + 2.2 - rr) / 2.2)
    steep = (np.cos(ang - 0.6) > 0.2)  # северо-восточная сторона — уступ круче
    step = np.where(steep, smooth((rim + 1.0 - rr) / 1.0), plateau)
    camp_mask = np.maximum(plateau * 0.6, step)
    west_ramp = smooth((-(Y - c['cy']) - 1.5) / 7.0) * smooth(1 - np.abs(X - c['cx']) / 8.0)
    camp_mask = np.maximum(camp_mask, 0.85 * west_ramp * smooth(1 - (rr - rim) / 9.0))
    Z = Z * (1 - 0.8 * camp_mask) + c['h'] * camp_mask
    # мелкие земляные уступы по краю поляны (2 дуги)
    for (cx, cy, r, h, a0, a1) in ((-1.0, 0.5, 9.0, 0.26, 0.0, 0.9), (1.0, -1.0, 11.0, 0.2, 2.6, 3.5), (-3.0, -2.0, 8.0, 0.18, -1.6, -0.9)):
        rr2 = np.hypot(X - cx, Y - cy); a2 = np.arctan2(Y - cy, X - cx)
        rw = r * (1 + 0.07 * np.sin(4 * a2 + r) + 0.04 * np.sin(11 * a2))
        arc = smooth((np.cos(a2 - (a0 + a1) / 2) - math.cos((a1 - a0) / 2)) / 0.12)
        Z -= h * (1 + 0.4 * vnoise(X, Y, 2.0, 1.0, SEED + 13)) * smooth((rr2 - rw) / 0.6) * arc * smooth((rw + 6 - rr2) / 3)
    # переход к влажной низине и болото
    sy = shore_y(X)
    low = smooth((Y - (sy - 7.0)) / 7.0)
    Z = Z * (1 - 0.7 * low) + (WATER_Z + 0.25) * 0.7 * low
    under = smooth((Y - sy) / 1.5)
    Z = Z * (1 - under) + (WATER_Z - 0.35 + vnoise(X, Y, 3.0, 0.25, SEED + 7)) * under
    # кочки осоки у берега и в мелководье
    hum = np.clip(vnoise(X, Y, 0.9, 0.35, SEED + 8), 0, None) ** 1.5
    Z += hum * smooth(1 - np.abs(Y - sy - 1.0) / 3.0) * 0.9
    # проход к воде: естественная промоина, сужается к воде, края неровные; внизу — крутой скользкий участок
    a = ACCESS
    xc = (a['x0'] + a['x1']) / 2; half = (a['x1'] - a['x0']) / 2
    along = np.clip((Y - a['y_top']) / (a['y_water'] - a['y_top']), 0, 1)
    hw = half * (1.15 - 0.35 * along) + vnoise(X, Y, 1.3, 0.35, SEED + 11)
    xm = xc + 0.7 * np.sin(Y * 0.55 + 1.0)
    across = smooth(1 - (np.abs(X - xm) - hw + 1.2) / 2.4)
    prof = 0.42 * (1 - along) ** 1.3 + (WATER_Z + 0.05) * along ** 2.4 + 0.12 * (1 - along) * along
    prof += vnoise(X, Y, 0.6, 0.04, SEED + 12)
    zone = across * smooth((Y - a['y_top'] + 2.5) / 2.5) * smooth((a['y_water'] + 1.5 - Y) / 1.5)
    Z = Z * (1 - zone) + prof * zone
    # корневые бугры: у каждого дерева 4–7 корней разной длины и направления, затухающих к концу
    rng = np.random.default_rng(SEED + 20)
    for t in trees:
        if t['kind'] == 'snag':
            continue
        d = t['d']
        R = 1.2 + 2.4 * d
        dx = X - t['x']; dy = Y - t['y']
        box = (np.abs(dx) < R + 0.6) & (np.abs(dy) < R + 0.6)
        if not box.any():
            continue
        bx = dx[box]; by = dy[box]
        r = np.hypot(bx, by); th = np.arctan2(by, bx)
        add = 0.14 * d * smooth(1 - r / (0.9 + 1.1 * d))            # прикорневое повышение
        for _ in range(int(rng.integers(4, 8))):
            a0 = rng.uniform(0, 2 * math.pi)
            L = R * rng.uniform(0.35, 0.8)
            w = (0.10 + 0.18 * d) * rng.uniform(0.7, 1.3)
            curve = rng.uniform(-0.25, 0.25)
            ang = a0 + curve * r / max(L, 0.1)
            dist = np.abs(r * np.sin(th - ang))                       # расстояние до оси корня
            fwd = (np.cos(th - ang) > 0)
            h = (0.06 + 0.10 * d) * rng.uniform(0.6, 1.2)
            add = np.maximum(add, fwd * h * smooth(1 - dist / w) * smooth(1 - r / L) * smooth(r / (0.45 * d + 0.15)))
        Z[box] += add
    # ямки между деревьями (естественные углубления)
    Z -= np.clip(vnoise(X, Y, 3.5, 0.5, SEED + 9), 0.25, None) * 0.35 * (1 - smooth((Y - (sy - 4)) / 4))
    # тропа: лёгкая ложбина 4–6 см, ширина ~1 м
    dpath = np.abs(Y - path_y(X))
    Z -= 0.05 * smooth(1 - dpath / (PATH['width'] * 0.7))
    # ложбины под поваленными стволами
    for p, q, dia in LOGS:
        Z -= 0.12 * dia * smooth(1 - seg_dist(X, Y, p, q) / (dia * 0.9))
    # валун-площадка у воды (сам валун — меш; здесь — бугорок-основание)
    b = BOULDER
    Z = np.maximum(Z, (b['top'] - 0.35) * smooth(1 - np.hypot(X - b['x'], Y - b['y']) / (b['r'] * 1.4)) + Z * (1 - smooth(1 - np.hypot(X - b['x'], Y - b['y']) / (b['r'] * 1.4))))
    return Z


def axis(lo, hi, f_lo, f_hi, fine, coarse):
    """Координаты оси: шаг fine в [f_lo, f_hi], coarse снаружи."""
    left = np.arange(lo, f_lo, coarse)
    mid = np.arange(f_lo, f_hi, fine)
    right = np.arange(f_hi, hi + 1e-6, coarse)
    return np.unique(np.round(np.concatenate([left, mid, right, [hi]]), 4))


def grid(fine=0.06, coarse=0.25):
    xs = axis(-EXTENT, EXTENT, -20.0, 20.0, fine, coarse)
    ys = axis(-EXTENT, EXTENT, -16.0, 22.0, fine, coarse)
    return xs, ys


def plan_dict(trees):
    return dict(extent=EXTENT, water_z=WATER_Z, clearing=CLEARING, camp=CAMP, access=ACCESS, boulder=BOULDER,
                path=PATH, approach=APPROACH, logs=LOGS, rocks=ROCKS, trees=trees,
                axes='+X north, +Y east, metres, origin = clearing centre')

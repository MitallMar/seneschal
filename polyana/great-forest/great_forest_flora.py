# Полянка «Великий лес» — валуны (наш алгоритм по плану) и карты растений для PCG (08.12.2026).
# Запуск: blender -b --factory-startup --python great_forest_flora.py   (или любой python с numpy)
# Пишет в C:\Polyana\Export\Terrain:
#   gf_rocks.json  — валуны: x, y (м), z земли (м, минимум под подошвой), радиус, утопленность, наклоны, роль;
#   T_GF_Flora.png  — RGBA 8 бит: R = черника, G = орляк, B = кочедыжник, A = травы прогалины (клевер);
#   T_GF_Flora2.png — RGBA 8 бит: R = осока (кочки у уреза), G = рогоз (мелководье), B = болотная трава, A = злаки куртинами;
#                    значение = доля точек семплера PCG, которые останутся (0..1). Сетка как у T_GF_Masks.
#   GF_Flora_preview.png — превью.
# Высоты — только на полной сетке P.grid() (шум зависит от минимума сетки), как при сборке земли.
import sys, os, json, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import great_forest_plan as P
import gf_tent_zone as TZ                   # 09.12в: зоны вокруг палатки (вместо круга под шатёр)
import zlib, struct

N = int(os.environ.get('GF_MASK_N', '2048'))
OUT = os.environ.get('GF_OUT', r'C:\Polyana\Export\Terrain')
sm = P.smooth
SEED = P.SEED + 300


def write_png(path, rgba):                    # те же помощники, что в great_forest_masks.py
    h, w, c = rgba.shape
    raw = b''.join(b'\x00' + rgba[i].tobytes() for i in range(h))
    def chunk(t, d): return struct.pack('>I', len(d)) + t + d + struct.pack('>I', zlib.crc32(t + d) & 0xffffffff)
    png = b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', w, h, 8, 6 if c == 4 else 2, 0, 0, 0))
    png += chunk(b'IDAT', zlib.compress(raw, 6)) + chunk(b'IEND', b'')
    open(path, 'wb').write(png)


def seg_dist_poly(X, Y, pts):
    d = np.full(X.shape, 1e9)
    for p, q in zip(pts[:-1], pts[1:]):
        d = np.minimum(d, P.seg_dist(X, Y, p, q))
    return d


def clearing_mask(X, Y, pad=0.0):
    c = P.CLEARING
    u = (X - c['cx']) / c['ax']; v = (Y - c['cy']) / c['ay']
    a = np.arctan2(v, u)
    wob = 1.0 + 0.12 * np.sin(3 * a + 0.8) + 0.07 * np.sin(5 * a + 2.0) + pad
    return sm((wob - np.hypot(u, v)) / 0.25)


def heights_full(trees):
    xs, ys = P.grid(0.06, 0.25)
    X, Y = np.meshgrid(xs, ys)
    return xs, ys, P.heights(X, Y, trees)


def make_rocks(plan, xs, ys, Z):
    rng = np.random.default_rng(SEED)
    trees = [t for t in plan['trees'] if t['kind'] != 'snag']

    def zmin(x, y, r):                       # самая низкая земля под подошвой — чтобы край не висел
        i0, i1 = np.searchsorted(xs, [x - r, x + r]); j0, j1 = np.searchsorted(ys, [y - r, y + r])
        sub = Z[max(0, j0 - 1):j1 + 1, max(0, i0 - 1):i1 + 1]
        return float(sub.min()), float(sub.mean())

    def blocked(x, y, r, rocks, ignore=None):
        if abs(y - P.path_y(x)) < 1.4 + r: return True
        if y > P.shore_y(x) - 0.8 - r: return True
        c = P.CAMP
        if math.hypot(x - c['cx'], (y - c['cy']) * 1.15) < c['r'] + 2.5 + r: return True
        a = P.ACCESS
        if a['x0'] - 1.5 < x < a['x1'] + 1.5 and y > a['y_top'] - 2: return True
        if min(math.hypot(x - p[0], y - p[1]) for p in plan['approach']) < 1.3 + r: return True
        for p, q, dia in plan['logs']:
            if float(P.seg_dist(np.array(x), np.array(y), p, q)) < dia / 2 + r + 0.4: return True
        for t in trees:
            if math.hypot(x - t['x'], y - t['y']) < t['d'] / 2 + r + 0.35: return True
        for o in rocks:
            if o is ignore: continue
            if math.hypot(x - o['x'], y - o['y']) < o['r'] + r + 0.25: return True
        if abs(x) > P.EXTENT - 3 or abs(y) > P.EXTENT - 3: return True
        return False

    rocks = []
    b = P.BOULDER                            # камень лягушки: макушка на заданной высоте над водой
    rocks.append(dict(role='frog', x=b['x'], y=b['y'], r=b['r'], top_z=b['top'], sink=0.0, tilt=2.0))
    for x, y, r in plan['rocks']:            # валуны у края поляны из плана
        rocks.append(dict(role='edge', x=x, y=y, r=r))
    # новые валуны в лесу: старые, ушедшие в землю, чаще у корней и в сыром, иногда группой
    tries = 0
    target = 34
    while sum(1 for o in rocks if o['role'] in ('forest', 'satellite')) < target and tries < 20000:
        tries += 1
        x = rng.uniform(-P.EXTENT + 3, P.EXTENT - 3); y = rng.uniform(-P.EXTENT + 3, P.EXTENT - 3)
        if P.in_clearing(x, y, -0.15):       # в глубине прогалины не кладём, по краю можно
            continue
        dt = min(math.hypot(x - t['x'], y - t['y']) - t['d'] / 2 for t in trees)
        sy = float(P.shore_y(x))
        damp = 1.0 if y > sy - 10 else 0.0
        w = 0.35 + 0.45 * (1.0 if 0.6 < dt < 3.5 else 0.0) + 0.25 * damp
        if rng.random() > w:
            continue
        if any(math.hypot(x - o['x'], y - o['y']) < 5.5 for o in rocks if o['role'] != 'satellite'):
            continue
        r = float(np.clip(rng.lognormal(math.log(0.45), 0.45), 0.2, 1.1))
        if blocked(x, y, r, rocks):
            continue
        main = dict(role='forest', x=round(x, 2), y=round(y, 2), r=round(r, 2))
        rocks.append(main)
        if rng.random() < 0.4:               # спутники: 1–2 камня поменьше рядом
            for _ in range(int(rng.integers(1, 3))):
                for _k in range(12):
                    a = rng.uniform(0, 2 * math.pi); rs = r * rng.uniform(0.3, 0.6)
                    d = r + rs + rng.uniform(0.1, 0.8)
                    sx, sy2 = x + d * math.cos(a), y + d * math.sin(a)
                    if not blocked(sx, sy2, rs, rocks):
                        rocks.append(dict(role='satellite', x=round(sx, 2), y=round(sy2, 2), r=round(rs, 2)))
                        break
    for o in rocks:
        lo, mean = zmin(o['x'], o['y'], o['r'] * 0.8)
        o['ground_z'] = round(lo, 4); o['ground_mean'] = round(mean, 4)
        if o['role'] != 'frog':
            o['sink'] = round(float(rng.uniform(0.3, 0.5) if o['r'] > 0.5 else rng.uniform(0.2, 0.4)), 2)
            o['tilt'] = round(float(rng.uniform(0, 10)), 1)
        o['tilt_dir'] = round(float(rng.uniform(0, 360)), 1)
        o['yaw'] = round(float(rng.uniform(0, 360)), 1)
        o['squash'] = round(float(rng.uniform(0.75, 1.0)), 2)     # сплюснутость по высоте
        o['pick'] = int(rng.integers(0, 1000))                      # выбор меша в Unreal
    return rocks


def flora_maps(plan, rocks, X, Y, Z):
    nz = lambda cell, k: P.vnoise(X, Y, cell, 1.0, SEED + k)
    trees = [t for t in plan['trees'] if t['kind'] != 'snag']
    sy = P.shore_y(X)
    W = P.WATER_Z
    clr = clearing_mask(X, Y)
    forest = 1 - clearing_mask(X, Y, 0.05)
    edge = clearing_mask(X, Y, 0.35) * (1 - clearing_mask(X, Y, -0.1))      # кайма прогалины
    # --- исключения: стоянка, тропа, подход, проход к воде, вода, стволы, бревна, валуны ---
    c = P.CAMP
    rcp = np.hypot(X - c['cx'], Y - c['cy'])
    # 09.12в: палатка вместо шатра — голо только под палаткой, у входа и на тропе к огню; края неровные (gf_tent_zone)
    ZD = TZ.zones(X, Y, TZ.load(OUT))
    camp = ZD['keep']
    slope = sm((10.5 - rcp) / 2.5)                # склон и площадка стоянки (gf_camp_smooth); 09.12в: от самой палатки
    dpath = np.abs(Y - P.path_y(X))
    # 09.12г: старая тропа — узкая протоптанная середина с неровным краем (было голо 0,7 м + 0,6 м), по краям примятая трава;
    # звериная тропка подхода почти заросла — редкие проплешины, вокруг только низкое (см. trample ниже)
    dpn = dpath + 0.15 * nz(0.8, 60) + 0.05 * nz(0.25, 61)
    keep = camp * sm((dpn - 0.3) / 0.3)
    dap = seg_dist_poly(X, Y, plan['approach']) + 0.12 * nz(0.6, 62)
    keep *= 1 - 0.7 * sm((0.12 - dap) / 0.12) * sm((nz(0.5, 63) + 0.1) / 0.3)
    a = P.ACCESS
    xm = (a['x0'] + a['x1']) / 2 + 0.7 * np.sin(Y * 0.55 + 1.0)
    keep *= 1 - sm(1 - (np.abs(X - xm) - (a['x1'] - a['x0']) / 2) / 1.0) * sm((Y - a['y_top'] + 1.0) / 1.0)
    keep_w = keep.copy()                                                 # для прибрежных и водных: вода не исключается
    b = P.BOULDER                                                        # перед камнем лягушки — чистая вода
    keep_w *= sm((np.hypot(X - b['x'], Y - b['y']) - 2.2) / 1.0)
    keep *= sm((sy - 0.6 - Y) / 0.8)                                     # не в воде и не на урезе
    trunk = np.ones_like(X)
    for t in trees:
        R = t['d'] / 2 + 0.1
        dx = X - t['x']; dy = Y - t['y']
        box = (np.abs(dx) < R + 0.4) & (np.abs(dy) < R + 0.4)
        if box.any():
            trunk[box] = np.minimum(trunk[box], sm((np.hypot(dx[box], dy[box]) - R) / 0.3))
    for p, q, dia in plan['logs']:
        trunk = np.minimum(trunk, sm((P.seg_dist(X, Y, p, q) - dia / 2 - 0.1) / 0.3))
    for o in rocks:
        dx = X - o['x']; dy = Y - o['y']
        R = o['r'] * 0.85
        box = (np.abs(dx) < R + 0.5) & (np.abs(dy) < R + 0.5)
        if box.any():
            trunk[box] = np.minimum(trunk[box], sm((np.hypot(dx[box], dy[box]) - R) / 0.25))
    keep *= trunk
    keep_w *= trunk
    # вытоптанные места (кострище, реквизит, штандарт) и примятое у палатки, кольев, входа и тропы — в gf_tent_zone;
    # trample — множитель для высоких растений (0 — только низкий ковёр)
    trample = ZD['tall'] * sm((dpn - 0.8) / 0.4) * sm((dap - 0.45) / 0.35)   # 09.12г: у тропы и тропки подхода — только низкое
    # --- среда ---
    wet = sm((Y - (sy - 9.0)) / 5.0)                                     # сырость к болоту
    dry = 1 - wet
    near_tree = np.zeros_like(X)
    for t in trees:
        if t['kind'] not in ('pine_giant', 'pine_mid', 'pine_young', 'spruce'):
            continue
        R = 2.0 + 3.0 * t['d']
        dx = X - t['x']; dy = Y - t['y']
        box = (np.abs(dx) < R) & (np.abs(dy) < R)
        if box.any():
            near_tree[box] = np.maximum(near_tree[box], sm(1 - np.hypot(dx[box], dy[box]) / R))
    rock_ring = np.zeros_like(X)                                         # у валунов — черника и папоротник жмутся к камню
    for o in rocks:
        dx = X - o['x']; dy = Y - o['y']; R = o['r'] + 1.4
        box = (np.abs(dx) < R) & (np.abs(dy) < R)
        if box.any():
            rr = np.hypot(dx[box], dy[box])
            rock_ring[box] = np.maximum(rock_ring[box], sm((rr - o['r'] * 0.85) / 0.3) * sm((R - rr) / 0.8))
    # черника: сплошные куртины в сосняке, разрывы; меньше в сырой низине и на прогалине
    bil_clump = sm((nz(5.0, 1) + 0.45 * nz(1.6, 2) + 0.35) / 0.45)   # 08.12: куртины шире (было +0.15)
    bil = bil_clump * forest * (0.55 + 0.45 * dry) * (0.75 + 0.25 * near_tree)
    bil = np.maximum(bil, 0.6 * edge * sm((nz(2.0, 3) + 0.1) / 0.4))
    bil = np.maximum(bil, 0.5 * rock_ring * forest)
    bil = 0.85 * bil
    bil = np.maximum(bil, 0.55 * slope * sm((nz(1.8, 31) + 0.1) / 0.4))      # пятна черники на склоне стоянки
    # орляк: светлые сухие места — кайма прогалины и окна в лесу, крупными пятнами
    br_clump = sm((nz(8.0, 4) + 0.3 * nz(2.5, 5) - 0.15) / 0.35)
    gaps = 1 - near_tree
    br = br_clump * dry * (0.9 * edge + 0.5 * forest * gaps)
    br *= 1 - 0.6 * bil_clump * forest                                   # там, где ковёр черники, орляка меньше
    br = 0.32 * np.clip(br, 0, 1)
    br = np.maximum(br, 0.12 * slope * sm((nz(3.0, 32) - 0.1) / 0.35))      # редкий орляк на склоне
    # кочедыжник: сырая тень к болоту, у бревен и камней в сырости, группами
    lf_clump = sm((nz(3.5, 6) + 0.3 * nz(1.2, 7) + 0.05) / 0.4)
    logs_near = np.zeros_like(X)
    for p, q, dia in plan['logs']:
        logs_near = np.maximum(logs_near, sm(1 - (P.seg_dist(X, Y, p, q) - dia / 2) / 2.0))
    d_shore = sy - Y                                                     # >0 — суша, <0 — вода
    band = sm((d_shore - 0.4) / 0.8) * sm((11.0 - d_shore) / 4.0)        # сырой берег: от уреза на ~10 м вглубь
    lf_clump2 = sm((nz(2.6, 6) + 0.35 * nz(0.9, 7) + 0.35) / 0.5)        # заросли: куртины почти смыкаются
    lf = np.maximum.reduce([lf_clump2 * band, lf_clump * (0.6 * logs_near + 0.5 * rock_ring * wet),
                            0.35 * lf_clump * wet])
    lf = np.maximum(lf, 0.26 * forest * lf_clump)                  # 08.12: редко и на сухом в лесу; 09.12г: гуще (0,18 → 0,26)
    lf = 0.55 * np.clip(lf, 0, 1)
    # травы прогалины (клевер и мелочь): пятнами по прогалине, мимо стоянки
    herbs = clr * sm((nz(2.0, 8) + 0.2) / 0.5) * (0.6 + 0.4 * sm((nz(0.7, 9) + 0.3) / 0.4))
    herbs = np.maximum(herbs, 0.5 * forest * sm((nz(2.4, 10) + 0.45) / 0.5))   # 08.12: немного и под пологом; 09.12г: клевер куртинами 0,7–1,4 м — главный заполнитель издали
    herbs = 0.9 * herbs
    br *= trample
    lf *= trample
    bil *= ZD['mid']                                                     # 09.12в: у самых стенок черники нет
    bil *= sm((dpn - 0.45) / 0.3) * sm((dap - 0.3) / 0.3)                # 09.12г: не на самой тропе и тропке
    herbs = np.maximum(herbs, 0.5 * ZD['near'] * sm((nz(1.1, 47) + 0.1) / 0.4))   # клевер у палатки пятнами
    maps = [np.clip(m * keep, 0, 1) for m in (bil, br, lf, herbs)]
    # --- берег и мелководье (вторая текстура) ---
    W = P.WATER_Z
    depth = W - Z                                                        # >0 — под водой
    # осока: кочки у уреза и на мелководье, гуще на кочках чуть над водой
    hum = sm((Z - W + 0.08) / 0.08) * sm((W + 0.5 - Z) / 0.2)          # кочки, торчащие из воды, и край суши
    sedge_zone = np.maximum(sm((d_shore + 0.3) / 0.6) * sm((2.5 - d_shore) / 1.2),     # кайма уреза на суше
                            hum * sm((d_shore + 6.0) / 2.0))                         # кочки на мелководье до ~6 м
    sedge = sedge_zone * sm((nz(1.4, 20) + 0.5) / 0.6)
    sedge = 0.8 * np.clip(sedge, 0, 1)
    # рогоз: мелководье 5–45 см, плотные пятна-заросли
    rush_zone = sm((depth - 0.05) / 0.08) * sm((0.45 - depth) / 0.1)
    near = np.maximum(sm((d_shore + 9.0) / 4.0), 0.25)                 # гуще у берега, дальше — редкие острова
    rush = rush_zone * near * sm((nz(4.0, 21) + 0.3 * nz(1.3, 22) + 0.05 + 0.25 * sm((d_shore + 7) / 4)) / 0.35)
    rush = 0.35 * np.clip(rush, 0, 1)
    # болотная трава: сырая полоса от уреза на 0–7 м, вперемешку с папоротником
    sg = sm((d_shore + 0.5) / 0.8) * sm((7.0 - d_shore) / 2.5) * sm((0.1 - depth) / 0.1)
    sg = sg * sm((nz(2.0, 23) + 0.45) / 0.6) * (1 - 0.5 * lf_clump2 * band)
    sg = 0.7 * np.clip(sg, 0, 1)
    # 09.12: высокая трава по пояс (болотная трава Megascans, 0,5–1 м, масштаб до 1,6) — не только у уреза:
    # по сырой прогалине и вокруг стоянки куртинами, в просветах леса реже; гуще к болоту; не на примятом.
    meadow = np.maximum(clr, slope) * (0.6 + 0.4 * wet)
    meadow = np.maximum(meadow, 0.5 * forest * (1 - 0.6 * near_tree) * (0.4 + 0.6 * wet))
    tall_clump = sm((nz(2.2, 50) + 0.5 * nz(0.8, 51) + 0.45) / 0.45)     # 09.12б: куртины почти смыкаются
    sg = np.maximum(sg, 0.85 * meadow * tall_clump * trample)
    # злаки куртинами: кайма прогалины, обочины тропы, окна в лесу — понемногу
    dpath2 = np.abs(Y - P.path_y(X))
    gc = np.maximum.reduce([0.7 * edge, 0.6 * sm((1.8 - dpath2) / 0.6), 0.25 * forest * (1 - near_tree) * dry])
    gc = 0.3 * gc * sm((nz(1.8, 24) + 0.2) / 0.5)
    gc_floor = (0.35 + 0.3 * (1 - near_tree)) * forest + 0.5 * clr      # 08.12: трава по всему лесу и прогалине; 09.12г: кочки злаков 60–75 см гуще и в сыром
    gc = np.maximum(gc, gc_floor * sm((nz(1.5, 25) + 0.6) / 0.6))
    gc = np.maximum(gc, 0.45 * slope * sm((nz(1.2, 33) + 0.35) / 0.5))     # злаки куртинами по склону
    gc *= ZD['mid']
    sg *= trample
    maps2 = [np.clip(sedge * keep_w, 0, 1), np.clip(rush * keep_w, 0, 1),
             np.clip(sg * keep_w, 0, 1), np.clip(gc * keep, 0, 1)]
    # --- третья карта (08.12): нижний ковёр и мелочь подстилки ---
    # R ковёр низкой травы (пучки лужка T01-T08): прогалина пятнами, склон стоянки, просветы в лесу, под пологом редко
    carpet = np.maximum.reduce([0.85 * clr * sm((nz(2.5, 40) + 0.35) / 0.5),
                                0.6 * slope * sm((nz(1.6, 41) + 0.3) / 0.5),
                                (0.25 + 0.3 * (1 - near_tree)) * forest * sm((nz(1.8, 42) + 0.3) / 0.5)])   # 09.12г: лесной ковёр гуще (было 0,08 + 0,22)
    carpet = np.maximum(carpet, 0.6 * forest * sm((1.0 - dpn) / 0.4) * sm((nz(0.7, 64) + 0.3) / 0.4))   # 09.12г: примятая трава по краям тропы
    carpet = np.maximum(carpet, 0.7 * sm((0.8 - dap) / 0.3) * sm((nz(0.6, 65) + 0.4) / 0.4))            # 09.12г: тропка подхода заросла низкой травой
    carpet *= 1 - 0.7 * wet                                              # у болота — своя трава
    carpet = np.maximum(carpet, 0.8 * ZD['near'] * sm((nz(0.9, 46) + 0.55) / 0.45))   # 09.12в: низкая трава вплотную к палатке
    # G шишки: под кронами сосен, понемногу по всему лесу
    cones = (0.05 + 0.35 * near_tree) * forest * sm((nz(1.2, 43) + 0.3) / 0.5)
    # B опавшие ветки: по лесу, гуще у стволов, на прогалине редко
    branches = (0.12 + 0.3 * near_tree) * forest * sm((nz(2.2, 44) + 0.1) / 0.5) + 0.04 * clr
    # A грибы: редкие кучки у деревьев
    mush = 0.5 * near_tree * forest * sm((nz(1.0, 45) - 0.45) / 0.2)
    global MAPS3
    MAPS3 = [np.clip(carpet * keep, 0, 1), np.clip(cones * keep, 0, 1), np.clip(branches * keep, 0, 1), np.clip(mush * keep, 0, 1)]
    return maps, maps2, keep


def main():
    t0 = time.time()
    plan = json.load(open(os.path.join(OUT, 'great_forest_plan.json'), encoding='utf-8'))
    xs, ys, Zf = heights_full(plan['trees'])
    rocks = make_rocks(plan, xs, ys, Zf)
    json.dump(dict(rocks=rocks, note='м, оси плана (+X север, +Y восток); Unreal см = м*100'),
              open(os.path.join(OUT, 'gf_rocks.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    s = (np.arange(N) + 0.5) / N * 2 * P.EXTENT - P.EXTENT
    X, Y = np.meshgrid(s, s)
    Zu = P.heights(X, Y, plan['trees'])          # равномерная сетка от −40 м, как у масок
    maps, maps2, keep = flora_maps(plan, rocks, X, Y, Zu)
    img8 = (np.stack(maps, -1) * 255 + 0.5).astype(np.uint8)
    write_png(os.path.join(OUT, 'T_GF_Flora.png'), img8)
    write_png(os.path.join(OUT, 'T_GF_Flora2.png'), (np.stack(maps2, -1) * 255 + 0.5).astype(np.uint8))
    write_png(os.path.join(OUT, 'T_GF_Flora3.png'), (np.stack(MAPS3, -1) * 255 + 0.5).astype(np.uint8))
    print('FLORA3', json.dumps({n: round(float(m.mean()) * (2 * P.EXTENT) ** 2, 0) for n, m in zip(['carpet', 'cones', 'branches', 'mushrooms'], MAPS3)}))
    k = max(1, N // 1024)
    pv = np.broadcast_to(np.array([0.40, 0.30, 0.20]), (img8[::k, ::k].shape[0], img8[::k, ::k].shape[1], 3)).copy()
    water = (Zu[::k, ::k] < P.WATER_Z)[..., None]
    pv = np.where(water, np.array([0.10, 0.14, 0.22]), pv)
    cols = [(0.15, 0.25, 0.55), (0.55, 0.65, 0.20), (0.10, 0.55, 0.30), (0.85, 0.85, 0.40),
            (0.75, 0.60, 0.15), (0.90, 0.40, 0.10), (0.50, 0.85, 0.60), (0.95, 0.95, 0.75)]
    scale = [1 / 0.75, 1 / 0.22, 1 / 0.55, 1 / 0.5, 1 / 0.8, 1 / 0.35, 1 / 0.7, 1 / 0.3]
    for ch, m in enumerate(maps + maps2):
        w = np.clip(m[::k, ::k] * scale[ch], 0, 1)[..., None]
        pv = pv * (1 - w) + np.array(cols[ch]) * w
    for o in rocks:
        j = int((o['x'] + P.EXTENT) / (2 * P.EXTENT) * pv.shape[1]); i = int((o['y'] + P.EXTENT) / (2 * P.EXTENT) * pv.shape[0])
        rr = max(1, int(o['r'] / (2 * P.EXTENT) * pv.shape[0]))
        pv[max(0, i - rr):i + rr + 1, max(0, j - rr):j + rr + 1] = (0.6, 0.6, 0.6) if o['role'] != 'frog' else (1, 0.2, 0.8)
    write_png(os.path.join(OUT, 'GF_Flora_preview.png'), (np.clip(pv, 0, 1) * 255).astype(np.uint8))
    area = (2 * P.EXTENT) ** 2
    stats = {n: round(float(m.mean()) * area, 0) for n, m in
             zip(['bilberry', 'bracken', 'ladyfern', 'herbs', 'sedge', 'bulrush', 'swampgrass', 'grassclumps'], maps + maps2)}
    print('FLORA_DONE', round(time.time() - t0, 1), 's rocks', len(rocks),
          json.dumps({r: sum(1 for o in rocks if o['role'] == r) for r in ('frog', 'edge', 'forest', 'satellite')}),
          'sum(map)*area (×плотность семплера = число растений)', json.dumps(stats))


main()

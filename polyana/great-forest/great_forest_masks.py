# Полянка «Великий лес» — маски каналов покрытия земли (08.12.2026).
# Запуск: blender -b --factory-startup --python great_forest_masks.py   (или любой python с numpy)
# Читает план (great_forest_plan.py + json деревьев), пишет PNG RGBA 8 бит:
#   R = Grass, G = Mud, B = Moss, A = Path.  Сетка: столбец j -> X (север), строка i -> Y (восток), от -40 до +40 м.
import sys, os, json, math, zlib, struct, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import great_forest_plan as P
import gf_tent_zone as TZ                   # 09.12в: протоптанное у палатки и костра (как в картах растений)

N = int(os.environ.get('GF_MASK_N', '2048'))
OUT = os.environ.get('GF_OUT', r'C:\Polyana\Export\Terrain')
PLAN_JSON = os.path.join(OUT, 'great_forest_plan.json')
sm = P.smooth

def write_png(path, rgba):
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
    r = np.hypot(u, v)
    return sm((wob - r) / 0.25)          # мягкий край ~2–3 м

def main():
    t0 = time.time()
    plan = json.load(open(PLAN_JSON, encoding='utf-8'))
    trees = plan['trees']
    s = (np.arange(N) + 0.5) / N * 2 * P.EXTENT - P.EXTENT
    X, Y = np.meshgrid(s, s)             # X по столбцам, Y по строкам
    Z = P.heights(X, Y, trees)
    S = P.SEED + 100
    nz = lambda cell, k: P.vnoise(X, Y, cell, 1.0, S + k)   # шум -1..1
    sy = P.shore_y(X)
    W = P.WATER_Z

    # --- грязь: дно и урез воды, мокрая низина, скользкий спуск к воде ---
    under = sm((Y - sy + 0.3) / 0.6)
    wet = sm((W + 0.45 - Z) / 0.35) * sm((Y - (sy - 6.0)) / 2.0)
    a = P.ACCESS
    xc = (a['x0'] + a['x1']) / 2; half = (a['x1'] - a['x0']) / 2
    along = np.clip((Y - a['y_top']) / (a['y_water'] - a['y_top']), 0, 1)
    xm = xc + 0.7 * np.sin(Y * 0.55 + 1.0)
    edge = np.abs(X - xm) - half * (0.75 + 0.4 * along) + 0.6 * nz(1.0, 15)   # кверху уже, края неровные
    across = sm(0.5 - edge / 0.9)
    descent = across * sm((along + 0.1 * nz(0.9, 16) - 0.05) / 0.5)
    shore = sm(1 - (sy - Y) / (2.6 + 1.4 * nz(2.0, 12))) * (0.65 + 0.35 * nz(0.7, 13))   # урез: полоса 1–2,5 м
    mud = np.maximum.reduce([under, shore, wet * (0.75 + 0.25 * nz(1.5, 1)), descent * (0.9 + 0.1 * nz(0.8, 2))])
    mud = np.clip(mud, 0, 1)

    # --- тропа: старая, местами заросшая; подход к поляне — едва заметная звериная тропка ---
    dpath = np.abs(Y - P.path_y(X))
    hw = 0.45 + 0.2 * nz(4.0, 3)
    path = sm((hw - dpath) / 0.3)
    worn = sm((nz(6.0, 4) + 0.55) / 0.5)            # участки, где тропа почти заросла
    path *= 0.35 + 0.65 * worn
    path *= 0.85 + 0.15 * nz(0.5, 5)
    dappr = seg_dist_poly(X, Y, plan['approach'])
    path = np.maximum(path, 0.15 * sm((0.25 - dappr) / 0.3) * (0.6 + 0.4 * nz(1.2, 6)))   # 09.12г: тропка подхода почти заросла (0,3 → 0,15)
    path = np.clip(path, 0, 1) * (1 - under)

    # --- мох: подножия деревьев, сырая полоса к болоту, пятна в лесу, у валуна; меньше на сухой стоянке ---
    moss_tree = np.zeros_like(X)
    for t in trees:
        if t['kind'] == 'snag':
            continue
        d = t['d']; R = 0.9 + 1.6 * d
        dx = X - t['x']; dy = Y - t['y']
        box = (np.abs(dx) < R + 0.5) & (np.abs(dy) < R + 0.5)
        if not box.any():
            continue
        r = np.hypot(dx[box], dy[box])
        moss_tree[box] = np.maximum(moss_tree[box], 0.85 * sm((R - r) / (0.6 * R)))
    moss_tree *= 0.7 + 0.3 * nz(0.9, 7)
    damp = sm((Y - (sy - 10.0)) / 4.0) * (1 - under) * sm((nz(2.2, 17) + 0.45) / 0.6)
    forest = 1 - clearing_mask(X, Y, 0.05)
    patches = sm((nz(4.5, 8) + 0.35 * nz(1.1, 14) + 0.2) / 0.3) * (0.55 + 0.45 * forest)   # 09.12г: пятна мха шире (+0,05 → +0,2)
    b = P.BOULDER
    near_b = sm(1 - np.hypot(X - b['x'], Y - b['y']) / (b['r'] * 2.2))
    logs = np.zeros_like(X)
    for p, q, dia in plan['logs']:
        logs = np.maximum(logs, sm(1 - P.seg_dist(X, Y, p, q) / (dia * 1.3)))
    c = P.CAMP
    camp = sm((c['r'] + 0.5 - np.hypot(X - c['cx'], (Y - c['cy']) * 1.15)) / 2.0)
    rocks_f = os.path.join(OUT, 'gf_rocks.json')            # валуны из great_forest_flora.py — мох вокруг
    near_r = np.zeros_like(X)
    if os.path.exists(rocks_f):
        for o in json.load(open(rocks_f, encoding='utf-8'))['rocks']:
            dx = X - o['x']; dy = Y - o['y']; R = o['r'] + 1.2
            box = (np.abs(dx) < R) & (np.abs(dy) < R)
            if box.any():
                near_r[box] = np.maximum(near_r[box], sm(1 - (np.hypot(dx[box], dy[box]) - o['r'] * 0.8) / 1.0))
        near_r *= 0.75 + 0.25 * nz(0.6, 18)
    moss = np.maximum.reduce([moss_tree, damp * 0.8, patches * 0.85, near_b * 0.9, logs * 0.8, near_r * 0.85])
    # 09.12г: моховой ковёр по всему лесу (основа 0,3–0,6 с пятнами), чтобы между растениями не было голых бурых полос
    moss = np.maximum(moss, forest * np.clip(0.45 + 0.2 * nz(2.0, 19) + 0.1 * nz(0.6, 20), 0, 1))
    # 09.12в: мох по всей стоянке (стоянка на одну ночь), меньше только на протоптанном и примятом
    ZD = TZ.zones(X, Y, TZ.load(OUT))
    moss *= (1 - 0.9 * ZD['bare']) * (1 - 0.35 * ZD['pressed'])
    moss = np.clip(moss * (1 - mud) ** 2 * (1 - path), 0, 1)

    # --- трава: где светлее — в прогалине, пятнами; немного по обочине тропы ---
    clr = clearing_mask(X, Y)
    gpatch = sm((nz(2.5, 9) + 0.25) / 0.5) * (0.8 + 0.2 * nz(0.6, 10))
    edge_path = sm((1.6 - dpath) / 0.6) * sm((dpath - 0.4) / 0.4) * 0.45 * sm((nz(3.0, 11) + 0.2) / 0.4)
    grass = np.maximum(clr * gpatch * (0.85 - 0.25 * camp), edge_path)
    grass = np.clip(grass * (1 - mud) * (1 - path) * (1 - 0.5 * moss_tree), 0, 1)
    grass *= 1 - ZD['bare']                                        # 09.12в: на протоптанном — голая земля
    mud = np.maximum(mud, 0.25 * ZD['bare'])                       # утоптанная земля чуть темнее подстилки

    img = np.stack([grass, mud, moss, path], -1)
    img8 = (np.clip(img, 0, 1) * 255 + 0.5).astype(np.uint8)
    write_png(os.path.join(OUT, 'T_GF_Masks.png'), img8)
    # превью: подстилка бурая, трава зелёная, мох тёмно-зелёный, грязь чёрно-бурая, тропа светлая; вода синяя
    k = max(1, N // 1024)
    sub = img[::k, ::k]
    base = np.array([0.42, 0.30, 0.20])
    cols = [np.array([0.45, 0.62, 0.25]), np.array([0.12, 0.09, 0.06]), np.array([0.20, 0.35, 0.12]), np.array([0.70, 0.60, 0.45])]
    pv = np.broadcast_to(base, sub.shape[:2] + (3,)).copy()
    for ch in range(4):
        w = sub[..., ch:ch + 1]
        pv = pv * (1 - w) + cols[ch] * w
    water = (Z[::k, ::k] < W)[..., None]
    pv = np.where(water, pv * 0.4 + np.array([0.1, 0.15, 0.25]) * 0.6, pv)
    for t in trees:
        j = int((t['x'] + P.EXTENT) / (2 * P.EXTENT) * pv.shape[1]); i = int((t['y'] + P.EXTENT) / (2 * P.EXTENT) * pv.shape[0])
        rr = max(1, int(t['d'] / 2 / (2 * P.EXTENT) * pv.shape[0]))
        pv[max(0, i - rr):i + rr + 1, max(0, j - rr):j + rr + 1] = (0.9, 0.1, 0.1)
    write_png(os.path.join(OUT, 'GF_Masks_preview.png'), (np.clip(pv, 0, 1) * 255).astype(np.uint8))
    stats = {n: [round(float(v.mean()), 3), round(float((v > 0.5).mean()), 3)] for n, v in zip(['grass', 'mud', 'moss', 'path'], [grass, mud, moss, path])}
    print('MASKS_DONE', N, round(time.time() - t0, 1), 's', json.dumps(stats))

main()

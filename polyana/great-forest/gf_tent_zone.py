# gf_tent_zone.py — зоны стоянки вокруг палатки для карт растений и маски грунта (09.12.2026).
# Общий для great_forest_flora.py и great_forest_masks.py: оба считают на одной сетке (N×N от −40 до +40 м),
# поэтому шум с одними зёрнами даёт одинаковые края в обеих картах.
# Данные — C:\Polyana\Export\Terrain\gf_clear_spots.json: блок "tent" (палатка) и "spots" (вытоптанные места).
# Метры плана = см Unreal / 100 (+X север, +Y восток). Поворот палатки — yaw актора в Unreal.
#
# Замысел (решения пользователя 09.12, вечер): стоянка на одну ночь в глухом лесу, тут годами никого нет —
#   * под палаткой ничего, на полотно растения не заходят;
#   * у стенок 0–45 см только низкое (ковёр, клевер, мох), черника и злаки — с ~25 см, трава по пояс и папоротник —
#     с ~45 см, к ~1 м как в лесу вокруг; края неровные (шум), без ровных линий;
#   * у входа — примятая трава с проплешинами там, где ступают; тропа к костру — примятая трава у входа,
#     ближе к огню всё больше голой земли;
#   * колья и оттяжки — низкое вокруг; штандарт и реквизит — пятна из "spots" (голо + кольцо примятого).
import os, json, math
import numpy as np
import great_forest_plan as P

sm = P.smooth
ZSEED = P.SEED + 700


def _local(X, Y, t):
    """Координаты палатки: lx поперёк, ly к входу (вход в +ly)."""
    a = math.radians(t['yaw'])
    dx = X - t['x']; dy = Y - t['y']
    lx = dx * math.cos(a) + dy * math.sin(a)
    ly = -dx * math.sin(a) + dy * math.cos(a)
    return lx, ly


def _world(t, lx, ly):
    a = math.radians(t['yaw'])
    return (t['x'] + lx * math.cos(a) - ly * math.sin(a), t['y'] + lx * math.sin(a) + ly * math.cos(a))


def load(out_dir):
    p = os.path.join(out_dir, 'gf_clear_spots.json')
    return json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}


def zones(X, Y, data):
    """Возвращает словарь полей 0..1 на сетке X, Y:
       keep  — множитель для всех растений (0 — на палатке, у кольев, на голой земле);
       tall  — множитель для высоких (трава по пояс, папоротники): 0 у стенок, на примятом, на тропе;
       mid   — множитель для средних (черника, злаки): 0 у самых стенок;
       near  — близость к палатке (1 у стенок, 0 дальше ~1,2 м) — где добавить низкий ковёр;
       bare  — протоптанная земля (для маски грунта: без мха и травы);
       pressed — примятое (для маски грунта: мха меньше)."""
    nz = lambda cell, k: P.vnoise(X, Y, cell, 1.0, ZSEED + k)
    one = np.ones_like(X)
    keep = one.copy(); tall = one.copy(); mid = one.copy()
    near = np.zeros_like(X); bare = np.zeros_like(X); pressed = np.zeros_like(X)
    t = data.get('tent')
    if t:
        hw, hd = t['half_w'], t['half_d']
        lx, ly = _local(X, Y, t)
        dwall = np.hypot(np.maximum(np.abs(lx) - hw, 0), np.maximum(np.abs(ly) - hd, 0))   # 0 внутри
        wob = 0.16 * nz(0.7, 1) + 0.07 * nz(0.2, 2)                                          # неровный край, ±20 см
        dn = np.maximum(dwall + wob, 0)
        # на палатку не заходить: жёсткий отступ без шума
        keep *= sm((dwall - t.get('min_gap', 0.08)) / 0.05)
        tall *= sm((dn - t.get('low_band', 0.45)) / 0.4)          # трава по пояс с ~45 см, полная к ~1 м
        mid *= sm((dn - 0.22) / 0.25)                              # черника, злаки — с ~25 см
        near = sm((1.2 - dn) / 0.4) * sm((dwall - 0.06) / 0.05)
        # колья и оттяжки: вокруг низкое, у самого кола пусто (видно кол)
        for sx in (-1, 1):
            for sy in (-1, 1):
                c = _world(t, sx * hw, sy * hd); pg = _world(t, sx * t['peg'][0], sy * t['peg'][1])
                d_line = P.seg_dist(X, Y, c, pg) + 0.06 * nz(0.3, 3)
                tall *= sm((d_line - 0.25) / 0.2)
                mid *= sm((d_line - 0.12) / 0.12)
                keep *= sm((np.hypot(X - pg[0], Y - pg[1]) - 0.07) / 0.05)
        # у входа: примятое пятно (неровный овал) и проплешины там, куда ступают
        door = t.get('door', {})
        ay0, ra, rb = hd + door.get('ahead', 0.5), door.get('across', 0.8), door.get('along', 0.7)
        e = np.hypot(lx / ra, (ly - ay0) / rb) + 0.18 * nz(0.45, 4) + 0.08 * nz(0.15, 5)
        apron = sm((1.0 - e) / 0.25) * (ly > hd - 0.05)
        tall *= 1 - apron
        mid *= 1 - 0.85 * apron
        pressed = np.maximum(pressed, apron)
        step = np.hypot(lx / 0.45, (ly - hd - 0.3) / 0.38) + 0.25 * nz(0.25, 6)            # «порог» у щели входа
        bare_door = sm((1.0 - step) / 0.2) * sm((nz(0.3, 7) + 0.1) / 0.3) * (ly > hd + 0.02)
        bare = np.maximum(bare, bare_door * door.get('bare', 0.8))
        # тропа к костру: кривая через точку сбоку, у входа — примятая трава, к огню — всё больше голой земли
        pth = t.get('path')
        if pth:
            pts = [_world(t, 0.0, hd + 0.3)] + [tuple(p) for p in pth]
            dmin = np.full(X.shape, 1e9); tt = np.zeros_like(X)
            L = [math.dist(p, q) for p, q in zip(pts[:-1], pts[1:])]; Lsum = sum(L); acc = 0.0
            for (p, q), l in zip(zip(pts[:-1], pts[1:]), L):
                px, py = p; qx, qy = q
                u = np.clip(((X - px) * (qx - px) + (Y - py) * (qy - py)) / (l * l), 0, 1)
                d = np.hypot(X - px - u * (qx - px), Y - py - u * (qy - py))
                m = d < dmin
                dmin = np.where(m, d, dmin); tt = np.where(m, (acc + u * l) / Lsum, tt)
                acc += l
            dp = dmin + 0.12 * nz(0.6, 8) + 0.04 * nz(0.15, 9)
            tall *= sm((dp - 0.45) / 0.3)                         # примятый коридор
            mid *= sm((dp - 0.3) / 0.2)
            pressed = np.maximum(pressed, sm((0.5 - dp) / 0.25))
            bw = 0.06 + 0.36 * sm((tt - 0.15) / 0.55)            # ширина голого: у входа ~0, у огня ~0,4 м
            patchy = sm((nz(0.5, 10) + 1.1 * tt - 0.4) / 0.25)    # проплешины, к огню сливаются
            bp = sm((bw - dp) / 0.1) * patchy
            bare = np.maximum(bare, bp)
    # вытоптанные места у реквизита и кострища: голо + кольцо примятого, края неровные
    sp_wob = 0.2 * nz(0.6, 20) + 0.07 * nz(0.2, 21)                 # края пятен неровные, не круги
    for sp in data.get('spots', []):
        d = np.hypot(X - sp['x'], Y - sp['y'])
        dn = d + sp_wob * min(1.4, max(0.55, sp['r'] / 0.7))
        ring = sm((dn - sp['r']) / 0.25)
        keep *= ring
        bare = np.maximum(bare, 1 - ring)
        tp = sm((dn - sp['r'] - sp.get('trample_pad', 0.3)) / 0.3)
        tall *= tp
        pressed = np.maximum(pressed, 1 - tp)
    keep *= 1 - bare
    return dict(keep=keep, tall=tall, mid=mid, near=near, bare=bare, pressed=pressed)

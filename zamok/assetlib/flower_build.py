# flower_build.py — цветы и разнотравье ранней осени (задача 3а, 06.12.2026) для библиотеки растительности.
# ГЛАВНАЯ КОПИЯ — этот файл (C:\Seneshal\Assets\build). Запуск — через flora_build.py: шаги 'flowers', 'flower_patches'.
# Виды (vp_f_plants, по 3 варианта): луг — пижма, тысячелистник, ромашка непахучая, цикорий, конский щавель, иван-чай;
# у дорог и стен — чертополох, репейник; сухой луг на известняке — колючник бесстебельный, чабрец, скабиоза, колокольчик.
# Состояние — ранняя осень, половина отцвела: часть головок бурые, у иван-чая пух и багровые листья, у щавеля ржавые метёлки.
# Куртины (patches): vp_fl_meadow (луг), vp_fl_ruderal (обочины и стены), vp_fl_dry (сухой луг) — гнёзда по 3–12 растений.
import bpy, math
import numpy as np

Z = np.array([0.0, 0.0, 1.0])


def _tl():
    import tree_lib
    return tree_lib


def _hb():
    import herb_build
    return herb_build


# цвета (линейные). r_k — разброс по головке/листу (leafrand): низ шкалы — отцветшее, бурое; dry — сколько тянет к соломе с veg_dry
MATS = {
    'fl_stem': dict(stops=((0.0, (0.05, 0.07, 0.03)), (0.6, (0.09, 0.10, 0.04)), (1.0, (0.22, 0.19, 0.09))), vt_k=0.4, r_k=0.5, dry=0.5),
    'fl_leaf_red': dict(stops=((0.0, (0.06, 0.08, 0.03)), (0.35, (0.12, 0.07, 0.03)), (0.7, (0.28, 0.04, 0.03)), (1.0, (0.36, 0.10, 0.04))), vt_k=0.2, r_k=0.9, dry=0.0),
    'fl_leaf_wide': dict(stops=((0.0, (0.035, 0.055, 0.02)), (0.55, (0.065, 0.085, 0.03)), (0.8, (0.17, 0.10, 0.04)), (1.0, (0.24, 0.12, 0.05))), vt_k=0.3, r_k=0.6, dry=0.3),
    'fl_grey': dict(stops=((0.0, (0.05, 0.06, 0.035)), (1.0, (0.11, 0.12, 0.08))), vt_k=0.5, r_k=0.5, dry=0.2),
    'fl_yellow': dict(stops=((0.0, (0.11, 0.07, 0.025)), (0.35, (0.28, 0.17, 0.03)), (0.6, (0.60, 0.40, 0.03)), (1.0, (0.70, 0.50, 0.05))), vt_k=0.0, r_k=1.0, transl=0.2, dry=0.0),
    'fl_white': dict(stops=((0.0, (0.26, 0.22, 0.16)), (0.45, (0.58, 0.56, 0.48)), (1.0, (0.74, 0.73, 0.67))), vt_k=0.0, r_k=1.0, transl=0.35, dry=0.0),
    'fl_blue': dict(stops=((0.0, (0.30, 0.30, 0.38)), (0.5, (0.18, 0.26, 0.58)), (1.0, (0.28, 0.42, 0.82))), vt_k=0.0, r_k=1.0, transl=0.35, dry=0.0),
    'fl_rust': dict(stops=((0.0, (0.10, 0.045, 0.02)), (0.5, (0.28, 0.09, 0.03)), (1.0, (0.40, 0.17, 0.05))), vt_k=0.2, r_k=0.9, rough=0.75, dry=0.0),
    'fl_fluff': dict(stops=((0.0, (0.50, 0.48, 0.44)), (1.0, (0.80, 0.78, 0.74))), vt_k=0.3, r_k=0.6, transl=0.6, rough=0.8, dry=0.0),
    'fl_purple': dict(stops=((0.0, (0.15, 0.09, 0.08)), (0.4, (0.30, 0.10, 0.27)), (1.0, (0.42, 0.32, 0.62))), vt_k=0.0, r_k=1.0, transl=0.3, dry=0.0),
    'fl_brown': dict(stops=((0.0, (0.05, 0.035, 0.018)), (1.0, (0.13, 0.085, 0.04))), vt_k=0.3, r_k=0.7, rough=0.8, transl=0.05, dry=0.0),
    'fl_straw': dict(stops=((0.0, (0.32, 0.27, 0.18)), (1.0, (0.72, 0.64, 0.47))), vt_k=0.6, r_k=0.5, transl=0.3, rough=0.45, dry=0.0),
    'fl_bell': dict(stops=((0.0, (0.32, 0.28, 0.38)), (0.5, (0.20, 0.17, 0.48)), (1.0, (0.32, 0.28, 0.70))), vt_k=0.2, r_k=1.0, transl=0.4, dry=0.0),
}


def materials():
    tl = _tl(); hb = _hb()
    for nm, P in MATS.items():
        kw = {k: v for k, v in P.items() if k != 'dry'}
        m = tl.plantmat(nm, **kw)
        if P['dry'] <= 0: continue
        nt = m.node_tree
        cr = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeValToRGB')
        users = [l.to_socket for l in nt.links if l.from_node == cr]
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'INSTANCER'; at.attribute_name = 'veg_dry'
        mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; mk.inputs[1].default_value = P['dry']
        nt.links.new(at.outputs['Fac'], mk.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(mk.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*hb.DRY_COL, 1)
        for s in users: nt.links.new(mx.outputs[2], s)
    return list(MATS)


# ---------- кирпичики ----------
def _pt(P, t):
    k = t * (len(P) - 1); i = min(int(k), len(P) - 2); f = k - i
    return P[i] + (P[i + 1] - P[i]) * f, _tl()._n(P[i + 1] - P[i])


def _stalk(acc, rng, base, H, lean, mi, r0, bend=(0.0, 0.3), hd=None):
    tl = _tl()
    hd = tl._hor(rng.uniform(0, 2 * np.pi)) if hd is None else hd
    P = tl.ribbon(tl.Acc(), base, tl._n(Z + hd * rng.uniform(0, lean)), hd, H, 0.01, 7, rng.uniform(*bend), 0, 0, 0)
    tl.tube(acc, P, np.linspace(r0, r0 * 0.55, len(P)), 4, mi, rng.random())
    return P, hd


def _twig(acc, rng, p, d, L, mi, r0, up=0.6, n=4):
    tl = _tl(); hd = tl._n(d * np.array([1, 1, 0]) + 1e-6)
    P = tl.ribbon(tl.Acc(), p, tl._n(d), hd, L, 0.01, n, -up, 0, 0, 0)
    tl.tube(acc, P, np.linspace(r0, r0 * 0.6, len(P)), 3, mi, rng.random())
    return P


def _blob(acc, c, d, r, h, mi, rnd, k=6, prof=(0.3, 1.0, 0.9, 0.25)):
    tl = _tl(); d = tl._n(d); t = np.linspace(0, 1, len(prof))
    tl.tube(acc, c[None, :] + t[:, None] * h * d[None, :], np.array(prof) * r, k, mi, rnd)


def _leaf(acc, p, d, hd, L, W, mi, rnd, bend=0.6, tw=0.0, n=3, taper=0.85, tipw=0.12):
    # лист: bend > 0 — никнет к земле (лента изгибается вниз), < 0 — загибается вверх; hd не используется (для совместимости)
    _tl().ribbon(acc, p, _tl()._n(d), -Z, L, W, n, bend, tw, mi, rnd, taper=taper, tipw=tipw, pw=1.2)


def _rays(acc, rng, c, nrm, n, L, W, mi, rnd, droop=0.15):
    # венчик: n лепестков по кругу в плоскости, перпендикулярной nrm
    tl = _tl(); nrm = tl._n(nrm); a0 = tl._perp(nrm); b0 = np.cross(nrm, a0)
    for q in range(n):
        a = 2 * np.pi * q / n + rng.normal() * 0.1
        d = tl._n(np.cos(a) * a0 + np.sin(a) * b0 - nrm * droop)
        tl.ribbon(acc, c, d, nrm, L * rng.uniform(0.85, 1.1), W, 2, rng.uniform(-0.3, 0.2), 0, mi, rnd, taper=0.3, tipw=0.5)


def _stem_leaves(acc, rng, P, t0, t1, n, L, W, mi, up=0.5, bend=0.6, rnd=None, feather=0):
    tl = _tl(); az = rng.uniform(0, 2 * np.pi)
    for q in range(n):
        t = t0 + (t1 - t0) * (q + rng.random() * 0.6) / n
        p, d = _pt(P, t); az += 2.4 + rng.normal() * 0.3; hd = tl._hor(az)
        s = 1.0 - 0.5 * (t - t0) / max(t1 - t0, 1e-3)
        dd = tl._n(hd + Z * up); r_ = rng.random() if rnd is None else rnd
        _leaf(acc, p, dd, Z, L * s, W * s, mi, r_, bend=bend * rng.uniform(0.6, 1.3), tw=rng.uniform(-0.5, 0.5))
        for f in range(feather):   # перистые листья: доли по бокам
            ft = (f + 1) / (feather + 1); fp = p + dd * L * s * ft * 0.8
            side = tl._n(np.cross(dd, Z)) * (1 if f % 2 else -1)
            _leaf(acc, fp, tl._n(side + dd * 0.6), Z, L * s * 0.3, W * s * 0.5, mi, r_, bend=0.3, n=2)


# ---------- виды ----------
def tansy(seed, name, mats):
    # пижма: 3–7 стеблей 0.6–1.1 м, перистые листья, плоский щиток жёлтых «пуговок» (часть буреет)
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(3, 8))):
        r = 0.12 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
        P, hd = _stalk(acc, rng, np.array([r * math.cos(a), r * math.sin(a), -0.02]), rng.uniform(0.6, 1.1), 0.2, 0, 0.0035)
        _stem_leaves(acc, rng, P, 0.08, 0.75, int(rng.integers(5, 9)), 0.13, 0.03, 0, up=0.4, feather=4)
        top = P[-1]; R = rng.uniform(0.05, 0.08); fr = rng.uniform(0.3, 1.0)
        for q in range(int(rng.integers(20, 34))):
            u = math.sqrt(rng.random()); b = rng.uniform(0, 2 * np.pi)
            c = top + tl._hor(b) * R * u + Z * (0.015 - 0.015 * u * u)
            if q % 3 == 0: tl.tube(acc, np.array([top - Z * 0.03, c]), np.array([0.0008, 0.0006]), 3, 0, 0.5)
            _blob(acc, c, Z, 0.0055, 0.0045, 1, min(1.0, fr * rng.uniform(0.6, 1.4)), k=6, prof=(0.6, 1.0, 0.95, 0.5))
    return acc.build(name, mats)


def yarrow(seed, name, mats):
    # тысячелистник: 2–5 стеблей 0.3–0.6 м, узкие перистые листья, плоский щиток из мелких белых корзинок
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(2, 6))):
        r = 0.08 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
        P, hd = _stalk(acc, rng, np.array([r * math.cos(a), r * math.sin(a), -0.02]), rng.uniform(0.3, 0.6), 0.2, 0, 0.0022)
        _stem_leaves(acc, rng, P, 0.05, 0.6, int(rng.integers(3, 6)), 0.08, 0.012, 0, up=0.6, feather=3)
        top = P[-1]; R = rng.uniform(0.025, 0.045); fr = rng.uniform(0.15, 1.0)
        for q in range(int(rng.integers(22, 36))):
            u = math.sqrt(rng.random()); b = rng.uniform(0, 2 * np.pi)
            c = top + tl._hor(b) * R * u + Z * (0.012 - 0.012 * u * u)
            _blob(acc, c, Z, 0.0032, 0.003, 1, min(1.0, fr * rng.uniform(0.6, 1.4)), k=5, prof=(0.7, 1.0, 0.8))
    for _ in range(int(rng.integers(4, 8))):   # прикорневые листья
        a = rng.uniform(0, 2 * np.pi)
        _leaf(acc, np.array([0, 0, -0.01]), tl._n(tl._hor(a) + Z * 0.5), Z, rng.uniform(0.08, 0.14), 0.014, 0, rng.random(), bend=0.9)
    return acc.build(name, mats)


def chamomile(seed, name, mats):
    # ромашка непахучая: кустик 0.2–0.45 м, нитевидные листья, корзинки — жёлтый диск + белые лепестки; у части лепестков нет
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(1, 4))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.03, rng.normal() * 0.03, -0.02]), rng.uniform(0.15, 0.3), 0.3, 0, 0.002)
        _stem_leaves(acc, rng, P, 0.0, 0.8, 6, 0.04, 0.003, 0, up=0.5)
        for q in range(int(rng.integers(3, 7))):
            p, d = _pt(P, rng.uniform(0.45, 1.0))
            B = _twig(acc, rng, p, tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) + Z * 1.2), rng.uniform(0.06, 0.16), 0, 0.0014, up=0.8)
            c = B[-1]; n_ = tl._n(B[-1] - B[-2] + Z)
            fresh = rng.random()
            _blob(acc, c, n_, 0.0055 if fresh > 0.4 else 0.0045, 0.006, 2, fresh, k=6, prof=(0.5, 1.0, 0.9, 0.4))
            if fresh > 0.4:
                _rays(acc, rng, c + n_ * 0.002, n_, int(rng.integers(14, 19)), 0.013, 0.0038, 1, rng.uniform(0.5, 1.0), droop=0.35 * rng.random())
    return acc.build(name, mats)


def chicory(seed, name, mats):
    # цикорий: жёсткие ветвистые стебли 0.5–0.9 м почти без листьев, редкие голубые цветки вдоль стеблей
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(4, 7))):
        a = rng.uniform(0, 2 * np.pi)
        _leaf(acc, np.array([0, 0, -0.01]), tl._n(tl._hor(a) + Z * 0.3), Z, rng.uniform(0.1, 0.18), 0.025, 0, rng.random(), bend=0.8, tw=0.3)
    for _ in range(int(rng.integers(1, 4))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.03, rng.normal() * 0.03, -0.02]), rng.uniform(0.5, 0.9), 0.15, 0, 0.0028, bend=(0.0, 0.15))
        paths = [P]
        for q in range(int(rng.integers(2, 5))):
            p, d = _pt(P, rng.uniform(0.3, 0.75))
            paths.append(_twig(acc, rng, p, tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) + Z * 0.9), rng.uniform(0.15, 0.3), 0, 0.0016, up=0.2))
        for Q in paths:
            for q in range(int(rng.integers(2, 6))):
                c, d = _pt(Q, rng.uniform(0.3, 1.0))
                if rng.random() < 0.45:   # цветок
                    n_ = tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) + Z * rng.uniform(0.3, 1.2))
                    _rays(acc, rng, c, n_, int(rng.integers(12, 16)), 0.016, 0.005, 1, rng.uniform(0.35, 1.0), droop=0.05)
                else:                      # отцвёл — зелёно-бурая шишечка
                    _blob(acc, c, d, 0.003, 0.008, 0, rng.random(), k=4)
    return acc.build(name, mats)


def sorrel(seed, name, mats):
    # конский щавель: розетка широких листьев (с ржавыми краями), 1–3 стебля 0.6–1.1 м с ржаво-бурой метёлкой
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(4, 8))):
        a = rng.uniform(0, 2 * np.pi)
        _leaf(acc, np.array([0, 0, 0.0]), tl._n(tl._hor(a) + Z * rng.uniform(0.5, 1.0)), Z, rng.uniform(0.22, 0.36), rng.uniform(0.07, 0.11), 0,
              rng.random(), bend=rng.uniform(0.9, 1.5), tw=rng.uniform(-0.3, 0.3), n=4, taper=0.7, tipw=0.15)
    for _ in range(int(rng.integers(1, 4))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.03, rng.normal() * 0.03, -0.02]), rng.uniform(0.6, 1.1), 0.15, 1, 0.004)
        paths = [P[len(P) // 2:]]
        for q in range(int(rng.integers(5, 10))):
            p, d = _pt(P, rng.uniform(0.5, 0.92))
            paths.append(_twig(acc, rng, p, tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) + Z * 2.0), rng.uniform(0.08, 0.2), 1, 0.0012, up=0.3))
        for Q in paths:
            L = np.sum(np.linalg.norm(np.diff(Q, axis=0), axis=1)); m = max(3, int(L / 0.014))
            for q in range(m):
                c, d = _pt(Q, 0.15 + 0.85 * q / m)
                c = c + rng.normal(size=3) * 0.004
                _blob(acc, c, d, 0.0042, 0.008, 1, rng.random(), k=4, prof=(0.4, 1.0, 0.5))
    return acc.build(name, mats)


def fireweed(seed, name, mats):
    # иван-чай: 3–8 стеблей 0.8–1.4 м, ланцетные листья (багровые), наверху лопнувшие коробочки с белым пухом
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(3, 9))):
        r = 0.2 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
        P, hd = _stalk(acc, rng, np.array([r * math.cos(a), r * math.sin(a), -0.02]), rng.uniform(0.8, 1.4), 0.12, 0, 0.0035)
        red = rng.uniform(0.3, 1.0)
        _stem_leaves(acc, rng, P, 0.15, 0.78, int(rng.integers(14, 24)), 0.12, 0.016, 1, up=0.9, bend=0.5, rnd=None)
        for q in range(int(rng.integers(8, 15))):
            p, d = _pt(P, rng.uniform(0.78, 0.98)); hd2 = tl._hor(rng.uniform(0, 2 * np.pi))
            pod = tl.ribbon(acc, p, tl._n(Z + hd2 * 0.5), hd2, rng.uniform(0.04, 0.07), 0.0025, 3, rng.uniform(0.3, 1.2), 0, 0, rng.random(), taper=0.3)
            if rng.random() < 0.7:
                for w in range(int(rng.integers(2, 4))):
                    tl.ribbon(acc, pod[-1], tl._n(rng.normal(size=3) + Z * 0.6), hd2, rng.uniform(0.02, 0.04), 0.012, 2,
                              rng.uniform(-0.5, 0.5), rng.uniform(-2, 2), 2, rng.random(), taper=0.5, tipw=0.3)
    return acc.build(name, mats)


def thistle(seed, name, mats):
    # чертополох: 1–3 стебля 0.6–1.1 м, колючие листья, корзинки — бурая обёртка, сверху лиловая кисть или белый пух
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(1, 4))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.04, rng.normal() * 0.04, -0.02]), rng.uniform(0.6, 1.1), 0.15, 0, 0.005)
        _stem_leaves(acc, rng, P, 0.05, 0.7, int(rng.integers(6, 10)), 0.16, 0.035, 0, up=0.3, bend=0.4, feather=4)
        heads = [P[-1]]
        for q in range(int(rng.integers(2, 5))):
            p, d = _pt(P, rng.uniform(0.55, 0.9))
            heads.append(_twig(acc, rng, p, tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) + Z * 1.2), rng.uniform(0.08, 0.2), 0, 0.0025, up=0.5)[-1])
        for c in heads:
            _blob(acc, c, Z, 0.011, 0.022, 3, rng.random(), k=7, prof=(0.5, 1.0, 0.95, 0.7))
            top = c + Z * 0.02; s = rng.random()
            if s < 0.4:      # лиловая (выцветшая) кисть
                for q in range(12):
                    tl.ribbon(acc, top + rng.normal(size=3) * 0.003, tl._n(Z + rng.normal(size=3) * 0.35), hd, 0.014, 0.003, 1, 0, 0, 1, rng.uniform(0, 0.7), taper=0.2, tipw=0.6)
            elif s < 0.75:   # пух
                for q in range(14):
                    tl.ribbon(acc, top, tl._n(rng.normal(size=3) + Z * 0.8), hd, rng.uniform(0.02, 0.03), 0.008, 2, 0.3, rng.uniform(-2, 2), 2, rng.random(), taper=0.4, tipw=0.4)
    return acc.build(name, mats)


def burdock(seed, name, mats):
    # репейник: 3–5 огромных прикорневых листьев, 1–2 ветвистых стебля 0.8–1.4 м с бурыми колючими шариками
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(3, 6))):
        a = rng.uniform(0, 2 * np.pi)
        _leaf(acc, np.array([0, 0, 0.0]), tl._n(tl._hor(a) + Z * rng.uniform(0.5, 1.1)), Z, rng.uniform(0.32, 0.46), rng.uniform(0.2, 0.28), 0,
              rng.random(), bend=rng.uniform(1.0, 1.5), tw=rng.uniform(-0.2, 0.2), n=5, taper=0.55, tipw=0.2)
    for _ in range(int(rng.integers(1, 3))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.05, rng.normal() * 0.05, -0.02]), rng.uniform(0.8, 1.4), 0.1, 1, 0.008)
        _stem_leaves(acc, rng, P, 0.2, 0.6, 4, 0.18, 0.11, 0, up=0.3, bend=1.0)
        for q in range(int(rng.integers(5, 9))):
            p, d = _pt(P, rng.uniform(0.45, 0.95))
            B = _twig(acc, rng, p, tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) + Z * 0.6), rng.uniform(0.15, 0.35), 1, 0.003, up=0.4)
            for w in range(int(rng.integers(3, 7))):
                c = B[-1] + rng.normal(size=3) * 0.025
                _blob(acc, c, tl._n(rng.normal(size=3) + Z), 0.012, 0.022, 2, rng.random(), k=6, prof=(0.35, 1.0, 1.0, 0.35))
    return acc.build(name, mats)


def carline(seed, name, mats):
    # колючник бесстебельный: плоская колючая розетка у земли, в середине — серебристо-соломенная «звезда» 7–10 см
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(9, 15))):
        a = rng.uniform(0, 2 * np.pi)
        _leaf(acc, np.array([0, 0, 0.005]), tl._n(tl._hor(a) + Z * 0.12), Z, rng.uniform(0.09, 0.15), 0.028, 0, rng.random(), bend=0.1,
              tw=rng.uniform(-1.2, 1.2), n=4, taper=0.8)
    for h in range(1 if rng.random() < 0.75 else 2):
        c = np.array([rng.normal() * 0.02, rng.normal() * 0.02, 0.02])
        _blob(acc, c, Z, 0.022, 0.012, 2, rng.random(), k=8, prof=(1.0, 1.0, 0.8, 0.3))
        _rays(acc, rng, c + Z * 0.008, Z, int(rng.integers(18, 26)), 0.038, 0.0065, 1, rng.uniform(0.4, 1.0), droop=-0.15)
    return acc.build(name, mats)


def thyme(seed, name, mats):
    # чабрец: низкая подушка 15–30 см, мелкие серо-зелёные веточки, редкие выцветшие лиловые головки
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc(); R = rng.uniform(0.08, 0.15)
    for _ in range(int(rng.integers(40, 70))):
        r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.01])
        hd = tl._hor(a + rng.normal() * 0.6)
        P = tl.ribbon(acc, base, tl._n(hd + Z * rng.uniform(0.3, 1.2)), hd, rng.uniform(0.03, 0.06), 0.005, 2, rng.uniform(-0.2, 0.5), rng.uniform(-1, 1), 0, rng.random(), taper=0.4, tipw=0.5)
        if rng.random() < 0.3:
            _blob(acc, P[-1], Z, 0.004, 0.007, 1, rng.uniform(0.1, 0.8), k=5)
    return acc.build(name, mats)


def scabious(seed, name, mats):
    # скабиоза: 2–5 тонких стеблей 0.3–0.6 м; лиловые «подушечки» с краевыми лепестками или бурые шарики семян
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(4, 7))):
        a = rng.uniform(0, 2 * np.pi)
        _leaf(acc, np.array([0, 0, -0.01]), tl._n(tl._hor(a) + Z * 0.5), Z, rng.uniform(0.07, 0.12), 0.012, 0, rng.random(), bend=0.8, feather=0) if False else \
            _leaf(acc, np.array([0, 0, -0.01]), tl._n(tl._hor(a) + Z * 0.5), Z, rng.uniform(0.07, 0.12), 0.012, 0, rng.random(), bend=0.8)
    for _ in range(int(rng.integers(2, 6))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.03, rng.normal() * 0.03, -0.02]), rng.uniform(0.3, 0.6), 0.3, 0, 0.0015)
        c = P[-1]; d = _tl()._n(P[-1] - P[-2])
        if rng.random() < 0.45:
            _blob(acc, c, d, 0.011, 0.007, 1, rng.uniform(0.4, 1.0), k=7, prof=(0.8, 1.0, 0.7))
            _rays(acc, rng, c, d, 10, 0.008, 0.006, 1, rng.uniform(0.4, 1.0), droop=0.2)
        else:
            _blob(acc, c, d, 0.008, 0.014, 2, rng.random(), k=6, prof=(0.35, 1.0, 1.0, 0.35))
    return acc.build(name, mats)


def bellflower(seed, name, mats):
    # колокольчик: 2–4 тонких стебля 0.2–0.4 м, вверху поникшие сине-лиловые колокольчики (1–4)
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(2, 5))):
        P, hd = _stalk(acc, rng, np.array([rng.normal() * 0.02, rng.normal() * 0.02, -0.02]), rng.uniform(0.2, 0.4), 0.3, 0, 0.0011, bend=(0.2, 0.6))
        _stem_leaves(acc, rng, P, 0.05, 0.5, 4, 0.04, 0.004, 0, up=0.8)
        for q in range(int(rng.integers(1, 5))):
            c, d = _pt(P, 1.0 - q * 0.12)
            bd = tl._n(tl._hor(rng.uniform(0, 2 * np.pi)) * 0.8 - Z * rng.uniform(0.3, 1.0))
            tl.tube(acc, np.array([c, c + bd * 0.006, c + bd * 0.013, c + bd * 0.019]), np.array([0.0012, 0.0045, 0.0072, 0.0095]), 6, 1, rng.random())
    return acc.build(name, mats)


SPEC = {   # вид: (функция, материалы по mi, сиды)
    'tansy': (tansy, ('fl_stem', 'fl_yellow'), (201, 202, 203)),
    'yarrow': (yarrow, ('fl_stem', 'fl_white'), (211, 212, 213)),
    'chamomile': (chamomile, ('fl_stem', 'fl_white', 'fl_yellow'), (221, 222, 223)),
    'chicory': (chicory, ('fl_stem', 'fl_blue'), (231, 232, 233)),
    'sorrel': (sorrel, ('fl_leaf_wide', 'fl_rust'), (241, 242, 243)),
    'fireweed': (fireweed, ('fl_stem', 'fl_leaf_red', 'fl_fluff'), (251, 252, 253)),
    'thistle': (thistle, ('fl_stem', 'fl_purple', 'fl_fluff', 'fl_brown'), (261, 262, 263)),
    'burdock': (burdock, ('fl_leaf_wide', 'fl_stem', 'fl_brown'), (271, 272, 273)),
    'carline': (carline, ('fl_grey', 'fl_straw', 'fl_brown'), (281, 282, 283)),
    'thyme': (thyme, ('fl_grey', 'fl_purple'), (291, 292, 293)),
    'scabious': (scabious, ('fl_stem', 'fl_purple', 'fl_brown'), (301, 302, 303)),
    'bellflower': (bellflower, ('fl_stem', 'fl_bell'), (311, 312, 313)),
}


def make(kind, q, name=None):
    """построить один вариант вида (без коллекции) — для просмотра"""
    materials(); fn, mats, seeds = SPEC[kind]
    return fn(seeds[q], name or 'fl_%s_%d' % (kind, q), [bpy.data.materials[m] for m in mats])


def build():
    tl = _tl(); materials(); M = bpy.data.materials; out = {}
    c = tl._coll('vp_f_plants')
    for kind, (fn, mats, seeds) in SPEC.items():
        for q, sd in enumerate(seeds):
            nm = 'fl_%s_%d' % (kind, q)
            ob = fn(sd, nm, [M[m] for m in mats])
            if ob.name not in c.objects: c.objects.link(ob)
            out[nm] = len(ob.data.polygons)
    return out


# ---------- куртины ----------
# группа: [(вид, число куртин, растений (от, до), радиус куртины (от, до), масштаб)]; куртина — гнездо одного вида,
# с краю могут затесаться 1–2 растения соседнего вида (mix)
FP = dict(seed=17,
          vp_fl_meadow=[('tansy', 3, (5, 10), (0.5, 1.0), (1.0, 1.3)), ('yarrow', 3, (8, 16), (0.5, 1.0), (1.1, 1.4)),
                        ('chamomile', 3, (8, 18), (0.4, 0.9), (1.2, 1.5)), ('chicory', 2, (3, 7), (0.5, 1.0), (1.0, 1.25)),
                        ('sorrel', 2, (3, 7), (0.5, 1.1), (1.0, 1.3)), ('fireweed', 2, (4, 8), (0.6, 1.3), (1.0, 1.2))],
          vp_fl_ruderal=[('thistle', 3, (3, 8), (0.5, 1.1), (1.0, 1.35)), ('burdock', 3, (2, 4), (0.5, 1.1), (1.0, 1.3)),
                         ('tansy', 1, (4, 8), (0.5, 0.9), (1.0, 1.25)), ('sorrel', 1, (3, 6), (0.5, 1.0), (1.0, 1.2))],
          vp_fl_dry=[('carline', 2, (3, 8), (0.4, 1.0), (1.0, 1.4)), ('thyme', 3, (4, 10), (0.4, 0.9), (1.0, 1.5)),
                     ('scabious', 2, (5, 12), (0.4, 0.9), (1.0, 1.3)), ('bellflower', 2, (5, 12), (0.3, 0.8), (1.0, 1.3)),
                     ('yarrow', 1, (3, 7), (0.3, 0.7), (0.8, 1.0))],
          mix=0.25)   # 06.12: гуще и крупнее (×1.2–1.4) — в траве 0.6–1.3 м первые куртины тонули


def patches():
    from mathutils import Matrix, Euler
    tl = _tl(); hb = _hb(); rng = np.random.default_rng(FP['seed']); out = {}
    pl = bpy.data.collections['vp_f_plants']
    by = {}
    for o in pl.objects:
        by.setdefault(o.name.rsplit('_', 1)[0][3:], []).append(o)
    for cn in ('vp_fl_meadow', 'vp_fl_ruderal', 'vp_fl_dry'):
        c = tl._coll(cn)
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        kinds = [k for k, *_ in FP[cn]]; v = 0
        for kind, cnt, nr, rr, sc in FP[cn]:
            for _ in range(cnt):
                R = rng.uniform(*rr); parts = []
                for i in range(int(rng.integers(nr[0], nr[1] + 1))):
                    k2 = kind if rng.random() > FP['mix'] or i == 0 else kinds[rng.integers(len(kinds))]
                    ob = by[k2][rng.integers(len(by[k2]))]
                    u = R * math.sqrt(rng.random()) ** 1.2; a = rng.uniform(0, 2 * np.pi); s = rng.uniform(*sc)
                    rot = Euler((rng.normal(0, 0.05), rng.normal(0, 0.05), rng.uniform(0, 2 * np.pi)))
                    mx = Matrix.Translation((u * math.cos(a), u * math.sin(a), -0.02)) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s * rng.uniform(0.85, 1.15), 1))
                    parts.append((ob, mx))
                nm = '%s_%d' % (cn, v); v += 1
                me = hb._merge(nm, parts); o = bpy.data.objects.new(nm, me); c.objects.link(o)
        out[cn] = (len(c.objects), sum(len(o.data.polygons) for o in c.objects) // max(len(c.objects), 1))
    return out

# field_build.py — поле-пашня (задача 8, 06.12.2026) для библиотеки растительности.
# ГЛАВНАЯ КОПИЯ — этот файл (C:\Seneshal\Assets\build). Запуск — через flora_build.py: шаг 'field'.
# Решения пользователя (06.12 ~20:50): чересполосица — стерня с суслонами рядами, вспашка, озимые всходы, 1–2 полосы овса;
# суслоны — по всей стерне (копии), стебли — только у ближнего к камерам края поля.
#   vp_fd_shock  — суслоны ×4 (fd_shock_0…3): 10–14 снопов колосьями вверх, наклонены внутрь, сверху сноп-шапка колосьями вниз;
#                  fd_shock_3 — потемневший (постоял под дождём)
#   vp_fd_oat    — неубранный овёс, пятна 1.6 м ×4: стебли 0.75–1.0 м, метёлки с поникшими колосками
#   vp_fd_sprt   — озимые всходы, пятна 1.6 м ×3: щётка ростков 4–10 см
#   vp_fd_stub   — стерня после серпа, пятна 1.6 м ×3: неровные срезы 12–35 см, солома, редкие сорняки
#   vp_fd_clod   — комья пашни, пятна 1.6 м ×3
import bpy, math
import numpy as np

Z = np.array([0.0, 0.0, 1.0])


def _tl():
    import tree_lib
    return tree_lib


def _fb():
    import flower_build
    return flower_build


def _hb():
    import herb_build
    return herb_build


MATS = {
    'fd_straw': dict(stops=((0.0, (0.14, 0.11, 0.055)), (0.5, (0.30, 0.24, 0.12)), (1.0, (0.44, 0.36, 0.19))), vt_k=0.3, r_k=0.8, transl=0.25, rough=0.6),
    'fd_ear': dict(stops=((0.0, (0.20, 0.15, 0.07)), (0.6, (0.36, 0.28, 0.14)), (1.0, (0.48, 0.39, 0.21))), vt_k=0.0, r_k=1.0, transl=0.3, rough=0.6),
    'fd_straw_old': dict(stops=((0.0, (0.05, 0.04, 0.025)), (0.5, (0.11, 0.085, 0.05)), (1.0, (0.18, 0.14, 0.085))), vt_k=0.3, r_k=0.8, transl=0.1, rough=0.8, tint=(1.1, 1.0, 0.7)),
    'fd_ear_old': dict(stops=((0.0, (0.06, 0.045, 0.028)), (1.0, (0.15, 0.115, 0.07))), vt_k=0.0, r_k=1.0, transl=0.1, rough=0.8, tint=(1.1, 1.0, 0.7)),
    'fd_oat_stem': dict(stops=((0.0, (0.07, 0.065, 0.03)), (0.5, (0.17, 0.14, 0.07)), (1.0, (0.26, 0.21, 0.11))), vt_k=0.6, r_k=0.5, transl=0.15, tint=(1.1, 1.0, 0.7)),
    'fd_oat_leaf': dict(stops=((0.0, (0.04, 0.05, 0.02)), (0.5, (0.12, 0.11, 0.05)), (1.0, (0.22, 0.18, 0.09))), vt_k=0.0, r_k=1.0, transl=0.15, tint=(1.1, 1.0, 0.7)),
    'fd_oat_grain': dict(stops=((0.0, (0.12, 0.10, 0.05)), (0.5, (0.24, 0.20, 0.10)), (1.0, (0.33, 0.28, 0.15))), vt_k=0.0, r_k=1.0, transl=0.2, tint=(1.1, 1.0, 0.7)),
    'fd_sprout': dict(stops=((0.0, (0.02, 0.05, 0.012)), (0.7, (0.04, 0.09, 0.02)), (1.0, (0.10, 0.11, 0.04))), vt_k=0.4, r_k=0.6, transl=0.4),
    'fd_stubble': dict(stops=((0.0, (0.10, 0.08, 0.045)), (0.5, (0.26, 0.21, 0.11)), (1.0, (0.40, 0.33, 0.18))), vt_k=0.5, r_k=0.8, transl=0.2, rough=0.65),
    'fd_weed': dict(stops=((0.0, (0.03, 0.05, 0.02)), (1.0, (0.08, 0.10, 0.04))), vt_k=0.0, r_k=1.0, transl=0.3),
    'fd_soil': dict(stops=((0.0, (0.03, 0.02, 0.012)), (0.5, (0.06, 0.04, 0.024)), (1.0, (0.10, 0.068, 0.04))), vt_k=0.6, r_k=0.8, transl=0.0, rough=0.95),
}


def materials():
    tl = _tl()
    for nm, P in MATS.items(): tl.plantmat(nm, **P)
    return list(MATS)


# ---------- суслон ----------
def _sheaf(acc, rng, base, d, L, mi_s, mi_e, up=True):
    """сноп: оболочка (толще у комля, перевязь на 0.4, раздутые колосья), соломины по поверхности, колосья; up=False — колосьями вниз"""
    tl = _tl(); fb = _fb(); d = tl._n(d)
    t = np.linspace(0, 1, 10)
    R = np.interp(t, [0, 0.08, 0.38, 0.42, 0.55, 0.75, 0.92, 1.0], [0.10, 0.09, 0.056, 0.05, 0.07, 0.10, 0.09, 0.05]) * rng.uniform(0.85, 1.15)
    P = base[None, :] + (t * L)[:, None] * d[None, :]
    tl.tube(acc, P, R, 10, mi_s, rng.random())
    tl.tube(acc, P[[3, 4]] + (P[4] - P[3]) * np.array([[0.5], [-0.3]]), np.array([0.058, 0.058]), 10, mi_s, 0.2)   # перевязь
    sd = tl._perp(d)
    for _ in range(36):   # соломины по оболочке
        a = rng.uniform(0, 2 * np.pi); off = math.cos(a) * sd + math.sin(a) * np.cross(d, sd)
        t0 = rng.uniform(0.0, 0.35); t1 = rng.uniform(0.65, 0.95)
        p0 = base + d * L * t0 + off * np.interp(t0, t, R) * 1.03; p1 = base + d * L * t1 + off * np.interp(t1, t, R) * 1.03
        tl.ribbon(acc, p0, tl._n(p1 - p0), off, np.linalg.norm(p1 - p0), 0.004, 3, rng.uniform(-0.05, 0.05), 0, mi_s, rng.random(), taper=0.2, tipw=0.6)
    for _ in range(int(rng.integers(18, 28))):   # колосья
        a = rng.uniform(0, 2 * np.pi); off = math.cos(a) * sd + math.sin(a) * np.cross(d, sd); tt = rng.uniform(0.78, 1.0)
        c = base + d * L * tt + off * np.interp(tt, t, R) * rng.uniform(0.6, 1.2)
        ed = tl._n(d * (1 if up else -1) * rng.uniform(0.8, 1.4) + off * rng.uniform(0.1, 0.45) - Z * rng.uniform(0.0, 0.2))
        fb._blob(acc, c, ed, 0.009, rng.uniform(0.06, 0.09), mi_e, rng.random(), k=5, prof=(0.3, 0.9, 1.0, 0.8, 0.3))


def shock(seed, name, mats):
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    n = int(rng.integers(10, 15)); R0 = rng.uniform(0.28, 0.4); H = rng.uniform(1.05, 1.3)
    for i in range(n):
        a = 2 * np.pi * i / n + rng.normal() * 0.12; r = R0 * rng.uniform(0.85, 1.15)
        base = np.array([r * math.cos(a), r * math.sin(a), -0.03]); top = np.array([0.08 * math.cos(a), 0.08 * math.sin(a), H]) + rng.normal(0, 0.03, 3)
        _sheaf(acc, rng, base, top - base, np.linalg.norm(top - base), 0, 1)
    # шапка: сноп, развёрнутый и надетый на верх колосьями вниз — конус соломы 0.35–0.5 м, колосья свисают по краю
    tl_ = tl; top = np.array([0, 0, H + 0.1]); hr = rng.uniform(0.22, 0.28); hh = rng.uniform(0.5, 0.62)
    tt = np.linspace(0, 1, 8)
    tl_.tube(acc, top[None, :] - (tt * hh)[:, None] * Z[None, :], 0.02 + 0.92 * hr * tt ** 0.75 * (1 + 0.1 * np.sin(tt * 9)), 14, 0, rng.random())
    for _ in range(150):
        a = rng.uniform(0, 2 * np.pi); hd = tl_._hor(a)
        p0 = top + hd * 0.02; p1 = top - Z * hh * rng.uniform(0.8, 1.25) + hd * hr * rng.uniform(0.95, 1.2)
        tl_.ribbon(acc, p0, tl_._n(p1 - p0), hd, np.linalg.norm(p1 - p0), 0.006, 4, rng.uniform(-0.15, 0.1), 0, 0, rng.random(), taper=0.2, tipw=0.6)
        if rng.random() < 0.55:
            _fb()._blob(acc, p1, tl_._n(-Z + hd * rng.uniform(0.1, 0.5)), 0.008, rng.uniform(0.05, 0.08), 1, rng.random(), k=5, prof=(0.3, 0.9, 1.0, 0.8, 0.3))
    return acc.build(name, mats)


# ---------- стебли и комья (пятна 1.6 м) ----------
def oat_patch(seed, name, mats, R=0.8):
    tl = _tl(); fb = _fb(); rng = np.random.default_rng(seed); acc = tl.Acc(); wind = tl._hor(rng.uniform(0, 2 * np.pi))
    for _ in range(int(rng.integers(200, 260))):
        p = np.array([rng.uniform(-R, R), rng.uniform(-R, R), -0.02]); H = rng.uniform(0.75, 1.0)
        hd = tl._n(wind + tl._hor(rng.uniform(0, 2 * np.pi)) * 0.8)
        P = tl.ribbon(tl.Acc(), p, tl._n(Z + hd * rng.uniform(0.05, 0.2)), hd, H, 0.01, 5, rng.uniform(0.0, 0.35), 0, 0, 0)
        tl.tube(acc, P, np.linspace(0.0018, 0.0011, len(P)), 3, 0, rng.random())
        for q in range(2):
            pp, dd = fb._pt(P, rng.uniform(0.15, 0.5)); h2 = tl._hor(rng.uniform(0, 2 * np.pi))
            tl.ribbon(acc, pp, tl._n(h2 + Z * 0.8), -Z, rng.uniform(0.12, 0.22), 0.008, 3, rng.uniform(0.6, 1.4), 0.3, 1, rng.random(), taper=0.6, tipw=0.1)
        top = P[-1]; dtop = tl._n(P[-1] - P[-2])
        for b in range(int(rng.integers(5, 9))):   # метёлка: веточки в стороны и вниз, на концах колоски
            bd = tl._n(dtop * 0.4 + tl._hor(rng.uniform(0, 2 * np.pi)) - Z * rng.uniform(0.0, 0.4)); st = top - dtop * rng.uniform(0.0, 0.18)
            Bp = tl.ribbon(tl.Acc(), st, bd, -Z, rng.uniform(0.04, 0.09), 0.01, 2, rng.uniform(0.3, 0.9), 0, 0, 0)
            tl.tube(acc, Bp, np.array([0.0006, 0.0005, 0.0004]), 3, 0, rng.random())
            for g in range(int(rng.integers(1, 3))):
                fb._blob(acc, Bp[-1] + rng.normal(0, 0.006, 3), -Z + rng.normal(0, 0.3, 3), 0.004, 0.022, 2, rng.random(), k=4, prof=(0.3, 1.0, 0.8, 0.2))
    return acc.build(name, mats)


def sprout_patch(seed, name, mats, R=0.8):
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(1300, 1600))):
        p = np.array([rng.uniform(-R, R), rng.uniform(-R, R), -0.005])
        for q in range(int(rng.integers(1, 4))):
            hd = tl._hor(rng.uniform(0, 2 * np.pi))
            tl.ribbon(acc, p, tl._n(Z + hd * rng.uniform(0.1, 0.6)), -Z, rng.uniform(0.04, 0.10), rng.uniform(0.002, 0.0035), 2, rng.uniform(0.1, 0.9),
                      rng.uniform(-0.5, 0.5), 0, rng.random(), taper=0.6, tipw=0.15)
    return acc.build(name, mats)


def stub_patch(seed, name, mats, R=0.8):
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(220, 300))):   # срезы серпом: неровная высота, пучками
        c = np.array([rng.uniform(-R, R), rng.uniform(-R, R), -0.02])
        for q in range(int(rng.integers(1, 4))):
            p = c + np.array([rng.normal(0, 0.02), rng.normal(0, 0.02), 0]); H = rng.uniform(0.08, 0.25)
            d = tl._n(Z + tl._hor(rng.uniform(0, 2 * np.pi)) * rng.uniform(0.0, 0.5))
            tl.tube(acc, np.array([p, p + d * H]), np.array([0.0022, 0.002]), 3, 0, rng.random())
    for _ in range(int(rng.integers(50, 80))):   # солома на земле
        p = np.array([rng.uniform(-R, R), rng.uniform(-R, R), 0.01]); hd = tl._hor(rng.uniform(0, 2 * np.pi))
        tl.ribbon(acc, p, tl._n(hd + Z * rng.uniform(-0.05, 0.1)), Z, rng.uniform(0.12, 0.4), 0.004, 3, rng.uniform(-0.2, 0.2), rng.uniform(-1, 1), 0, rng.random(), taper=0.3, tipw=0.5)
    for _ in range(int(rng.integers(6, 14))):   # сорняки
        p = np.array([rng.uniform(-R, R), rng.uniform(-R, R), 0.0])
        for q in range(int(rng.integers(3, 7))):
            hd = tl._hor(rng.uniform(0, 2 * np.pi))
            tl.ribbon(acc, p, tl._n(hd + Z * rng.uniform(0.2, 0.8)), -Z, rng.uniform(0.04, 0.1), rng.uniform(0.01, 0.025), 3, rng.uniform(0.3, 1.0), 0, 1, rng.random(), taper=0.7)
    return acc.build(name, mats)


def _lump(acc, rng, c, r, mi):
    """ком земли: икосфера, сплющенная и помятая"""
    from mathutils import Vector
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=1, radius=1.0)
    V = np.array([v.co[:] for v in bm.verts]); F = np.array([[v.index for v in f.verts] for f in bm.faces]); bm.free()
    V = V * (1 + rng.normal(0, 0.18, (len(V), 1))) * np.array([r * rng.uniform(0.9, 1.5), r * rng.uniform(0.8, 1.2), r * rng.uniform(0.45, 0.8)])
    a = rng.uniform(0, 2 * np.pi); Rz = np.array([[math.cos(a), -math.sin(a), 0], [math.sin(a), math.cos(a), 0], [0, 0, 1]])
    V = V @ Rz.T + c
    acc.add(V, F, mi, np.zeros((len(F), 3, 2)), rng.random(), vt=np.clip((V[:, 2] - c[2]) / max(r, 1e-3) * 0.5 + 0.5, 0, 1))


def clod_patch(seed, name, mats, R=0.8):
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(260, 340))):
        r = rng.uniform(0.02, 0.06) * (1.7 if rng.random() < 0.12 else 1.0)
        _lump(acc, rng, np.array([rng.uniform(-R, R), rng.uniform(-R, R), -r * 0.45]), r, 0)
    for _ in range(int(rng.integers(15, 30))):   # запаханная солома торчит
        p = np.array([rng.uniform(-R, R), rng.uniform(-R, R), 0.0]); hd = tl._hor(rng.uniform(0, 2 * np.pi))
        tl.ribbon(acc, p, tl._n(hd + Z * rng.uniform(0.2, 1.0)), Z, rng.uniform(0.05, 0.15), 0.004, 2, 0.2, 0.5, 1, rng.random(), taper=0.3, tipw=0.5)
    return acc.build(name, mats)


SPEC = {   # группа: (функция, материалы, сиды)
    'vp_fd_shock': (shock, (('fd_straw', 'fd_ear'),) * 3 + (('fd_straw_old', 'fd_ear_old'),), (801, 802, 803, 804), 'fd_shock'),
    'vp_fd_oat': (oat_patch, (('fd_oat_stem', 'fd_oat_leaf', 'fd_oat_grain'),) * 4, (811, 812, 813, 814), 'fd_oat'),
    'vp_fd_sprt': (sprout_patch, (('fd_sprout',),) * 3, (821, 822, 823), 'fd_sprt'),
    'vp_fd_stub': (stub_patch, (('fd_stubble', 'fd_weed'),) * 3, (831, 832, 833), 'fd_stub'),
    'vp_fd_clod': (clod_patch, (('fd_soil', 'fd_stubble'),) * 3, (841, 842, 843), 'fd_clod'),
}


def build():
    tl = _tl(); materials(); M = bpy.data.materials; out = {}
    for cn, (fn, mats, seeds, pre) in SPEC.items():
        c = tl._coll(cn)
        for q, sd in enumerate(seeds):
            nm = '%s_%d' % (pre, q)
            ob = fn(sd, nm, [M[m] for m in mats[q]])
            if ob.name not in c.objects: c.objects.link(ob)
            out[nm] = len(ob.data.polygons)
    return out

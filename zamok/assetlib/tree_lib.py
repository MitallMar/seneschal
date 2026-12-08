# tree_lib.py - свои лиственные деревья, кусты и прибрежные травы скриптом
# породы: дуб, берёза, ольха, ива белая, ива-ветла (обрезанная), лещина, боярышник/тёрн, ивняк; камыш, рогоз, осока
import bpy, math, numpy as np


def _n(v):
    v = np.asarray(v, float); l = np.linalg.norm(v, axis=-1, keepdims=True); return v / np.maximum(l, 1e-9)


def _perp(d):
    a = np.array([0, 0, 1.0]) if abs(d[2]) < 0.9 else np.array([1.0, 0, 0])
    return _n(np.cross(d, a))


Z = np.array([0, 0, 1.0])


class Acc:
    # копилка геометрии: вершины, грани разных размеров, материал, UV, leafrand (грань), vt и rad (вершина)
    def __init__(s):
        s.V = []; s.vt = []; s.rad = []; s.F = {}; s.nv = 0

    def add(s, V, F, mi, UV, rnd, vt=None, rad=None):
        V = np.asarray(V, float).reshape(-1, 3); F = np.asarray(F, np.int64); k = F.shape[1]
        s.F.setdefault(k, []).append((F + s.nv, np.full(len(F), mi, np.int32), np.asarray(UV, np.float32).reshape(len(F), k, 2),
                                      np.broadcast_to(np.asarray(rnd, np.float32), (len(F),)).copy()))
        s.V.append(V); s.vt.append(np.zeros(len(V)) if vt is None else np.broadcast_to(vt, (len(V),)))
        s.rad.append(np.zeros(len(V)) if rad is None else np.broadcast_to(rad, (len(V),))); s.nv += len(V)

    def build(s, name, mats):
        V = np.concatenate(s.V); Fs, Ms, UVs, Rs, Ls = [], [], [], [], []
        for k, lst in sorted(s.F.items()):
            for F, M, UV, R in lst:
                Fs.append(F.ravel()); Ms.append(M); UVs.append(UV.reshape(-1, 2)); Rs.append(R); Ls.append(np.full(len(F), k))
        loops = np.concatenate(Fs).astype(np.int32); tot = np.concatenate(Ls)
        start = np.concatenate([[0], np.cumsum(tot)[:-1]]).astype(np.int32)
        me = bpy.data.meshes.new(name + '_new')
        me.vertices.add(len(V)); me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        me.loops.add(len(loops)); me.loops.foreach_set('vertex_index', loops)
        me.polygons.add(len(tot)); me.polygons.foreach_set('loop_start', start)
        try: me.polygons.foreach_set('loop_total', tot.astype(np.int32))
        except Exception: pass
        me.polygons.foreach_set('material_index', np.concatenate(Ms))
        me.update(calc_edges=True)
        uv = me.uv_layers.new(name='UVMap'); uv.data.foreach_set('uv', np.concatenate(UVs).astype(np.float32).ravel())
        a = me.attributes.new('leafrand', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.concatenate(Rs).astype(np.float32))
        a = me.attributes.new('vt', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate(s.vt).astype(np.float32))
        a = me.attributes.new('rad', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate(s.rad).astype(np.float32))
        for m in mats: me.materials.append(m)
        me.shade_smooth()
        ob = bpy.data.objects.get(name)
        if ob is None:
            ob = bpy.data.objects.new(name, me)
        else:
            old = ob.data; ob.data = me
            if old.users == 0: bpy.data.meshes.remove(old)
        me.name = name
        return ob


def tube(acc, P, R, k, mi, rnd, flare=None):
    P = np.asarray(P, float); R = np.asarray(R, float); n = len(P)
    T = np.empty_like(P); T[1:-1] = P[2:] - P[:-2]; T[0] = P[1] - P[0]; T[-1] = P[-1] - P[-2]; T = _n(T)
    N = np.empty_like(P); N[0] = _perp(T[0])
    for i in range(1, n):
        v = N[i - 1] - np.dot(N[i - 1], T[i]) * T[i]; N[i] = v / max(np.linalg.norm(v), 1e-9)
    B = np.cross(T, N)
    th = np.linspace(0, 2 * np.pi, k + 1)
    Rr = R[:, None] * (1.0 if flare is None else flare(th)[None, :] * np.ones((n, 1)))
    if flare is not None:
        Rr = R[:, None] + (Rr - R[:, None]) * np.exp(-np.linspace(0, 1, n) * 12)[:, None]
    V = P[:, None, :] + Rr[:, :, None] * (np.cos(th)[None, :, None] * N[:, None, :] + np.sin(th)[None, :, None] * B[:, None, :])
    i = np.arange(n - 1)[:, None]; j = np.arange(k)[None, :]
    a = i * (k + 1) + j; F = np.stack([a, a + 1, a + k + 2, a + k + 1], -1).reshape(-1, 4)
    L = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    U = np.broadcast_to((th / (2 * np.pi) * 2 * np.pi * max(R[0], 0.01))[None, :], (n, k + 1))
    Vv = np.broadcast_to(L[:, None], (n, k + 1))
    uv = np.stack([U, Vv], -1).reshape(-1, 2)
    acc.add(V.reshape(-1, 3), F, mi, uv[F], rnd, vt=np.repeat(L / max(L[-1], 1e-6), k + 1), rad=np.repeat(R, k + 1))


LEAF = np.array([(0, 0, 0), (0.28, 0.5, 0.12), (0.68, 0.45, 0.07), (1, 0, 0), (0.68, -0.45, 0.07), (0.28, -0.5, 0.12)], float)


def leaves(acc, B, A, Nn, L, W, mi, rnd):
    S = np.cross(A, Nn); m = len(B)
    V = (B[:, None, :] + L[:, None, None] * LEAF[None, :, 0, None] * A[:, None, :]
         + W[:, None, None] * LEAF[None, :, 1, None] * S[:, None, :] + W[:, None, None] * LEAF[None, :, 2, None] * Nn[:, None, :])
    F = np.arange(m)[:, None] * 6 + np.arange(6)[None, :]
    uv = np.tile(np.stack([LEAF[:, 1] + 0.5, LEAF[:, 0]], -1), (m, 1))
    acc.add(V.reshape(-1, 3), F, mi, uv[F], rnd, vt=np.tile(LEAF[:, 0], m))


def ribbon(acc, base, d0, hdir, L, W, n, bend, twist, mi, rnd, taper=0.75, tipw=0.06, pw=1.6):
    t = np.linspace(0, 1, n + 1); d0 = _n(d0); hdir = _n(hdir)
    side = np.cross(d0, hdir)
    side = _perp(d0) if np.linalg.norm(side) < 1e-4 else _n(side)
    e = _n(np.cross(side, d0))
    if np.dot(e, hdir) < 0: e = -e
    a = bend * t ** pw
    D = np.cos(a)[:, None] * d0 + np.sin(a)[:, None] * e
    P = base + np.vstack([np.zeros(3), np.cumsum(D[:-1] * (L / n), axis=0)])
    w = W * np.maximum(1 - taper * t ** 2, tipw); w[-1] = W * tipw
    tw = twist * t
    S = np.cos(tw)[:, None] * side + np.sin(tw)[:, None] * np.cross(D, side)
    V = np.stack([P - S * w[:, None] / 2, P + S * w[:, None] / 2], 1).reshape(-1, 3)
    i = np.arange(n)[:, None]
    F = np.concatenate([2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2], 1)
    uv = np.stack([np.tile([0.0, 1.0], n + 1), np.repeat(t, 2)], -1)
    acc.add(V, F, mi, uv[F], rnd, vt=np.repeat(t, 2))
    return P


# ---------------- породы ----------------
# H - высота, stems - стволов, lean - наклон, r - радиус ствола на метр высоты, flare - корневые лапы
# trunk/lv - уровни ветвления: n - число детей, start - откуда по родителю, ang - угол отхода, len - длина (доля),
# shape - форма кроны, seg - длина сегмента, crook - кривизна, up - тяга вверх, droop - провисание, rr - толщина ребёнка, end - сужение к концу
# leaf: n листьев, size, asp (ширина/длина), lv - уровни с листьями, up/droop - как держатся
SPECIES = {
    'oak': dict(H=(15.0, 19.0), stems=(1, 1), lean=(0.0, 0.08), r=0.03, flare=0.35, crown=0.62,
                trunk=dict(len=0.78, seg=0.9, crook=0.22, up=0.5, droop=0.0, end=0.4, k=12),
                lv=(dict(n=(8, 11), start=0.3, ang=(50, 84), len=0.58, shape='round', seg=0.7, crook=0.55, up=0.3, droop=0.0, rr=0.62, end=0.3, k=8),
                    dict(n=(4, 6), start=0.2, ang=(35, 65), len=0.5, seg=0.5, crook=0.5, up=0.15, droop=0.1, rr=0.55, end=0.3, k=6),
                    dict(n=(5, 7), start=0.25, ang=(30, 60), len=0.5, seg=0.35, crook=0.45, up=0.1, droop=0.15, rr=0.5, end=0.25, k=4)),
                leaf=dict(n=54000, size=0.22, asp=0.55, lv=(1, 2, 3), up=0.5, droop=0.2), bark='bark_oak', leaf_mat='leaf_oak'),
    'birch': dict(H=(15.0, 19.0), stems=(1, 2), lean=(0.0, 0.07), r=0.014, flare=0.25, crown=0.62,
                  trunk=dict(len=0.97, seg=0.8, crook=0.08, up=0.6, droop=0.0, end=0.1, k=10),
                  lv=(dict(n=(14, 20), start=0.32, ang=(30, 50), len=0.3, shape='ovoid', seg=0.5, crook=0.3, up=0.35, droop=0.1, rr=0.5, end=0.3, k=6),
                      dict(n=(5, 7), start=0.2, ang=(30, 55), len=0.55, seg=0.35, crook=0.3, up=0.0, droop=0.7, rr=0.5, end=0.3, k=4),
                      dict(n=(4, 6), start=0.2, ang=(20, 45), len=0.6, seg=0.25, crook=0.2, up=-0.2, droop=1.3, rr=0.5, end=0.3, k=3)),
                  leaf=dict(n=40000, size=0.15, asp=0.75, lv=(2, 3), up=0.2, droop=0.5), bark='bark_birch', leaf_mat='leaf_birch'),
    'alder': dict(H=(14.0, 18.0), stems=(1, 3), lean=(0.02, 0.12), r=0.02, flare=0.3, crown=0.55,
                  trunk=dict(len=0.96, seg=0.8, crook=0.12, up=0.6, droop=0.0, end=0.12, k=10),
                  lv=(dict(n=(14, 18), start=0.25, ang=(55, 80), len=0.33, shape='cone', seg=0.5, crook=0.35, up=0.15, droop=0.1, rr=0.5, end=0.3, k=6),
                      dict(n=(4, 6), start=0.2, ang=(35, 60), len=0.5, seg=0.4, crook=0.35, up=0.1, droop=0.15, rr=0.5, end=0.3, k=4),
                      dict(n=(3, 5), start=0.3, ang=(30, 55), len=0.5, seg=0.3, crook=0.3, up=0.05, droop=0.2, rr=0.5, end=0.25, k=3)),
                  leaf=dict(n=44000, size=0.19, asp=0.85, lv=(1, 2, 3), up=0.5, droop=0.2), bark='bark_alder', leaf_mat='leaf_alder'),
    'willow': dict(H=(10.0, 14.0), stems=(1, 3), lean=(0.1, 0.3), r=0.035, flare=0.35, crown=0.6, fan=0.35, fan_off=1.1,   # 06.12: fan, crook 0.3 -> 0.18
                   trunk=dict(len=0.45, seg=0.7, crook=0.18, up=0.4, droop=0.0, end=0.5, k=12),
                   lv=(dict(n=(5, 7), start=0.55, ang=(25, 50), len=0.6, shape='round', seg=0.6, crook=0.35, up=0.45, droop=0.0, rr=0.65, end=0.3, k=8),
                       dict(n=(5, 7), start=0.25, ang=(30, 55), len=0.5, seg=0.45, crook=0.3, up=0.2, droop=0.25, rr=0.5, end=0.3, k=5),
                       dict(n=(4, 6), start=0.3, ang=(25, 50), len=0.55, seg=0.3, crook=0.2, up=0.0, droop=0.9, rr=0.5, end=0.3, k=3)),
                   leaf=dict(n=48000, size=0.18, asp=0.22, lv=(1, 2, 3), up=0.2, droop=0.5), bark='bark_willow', leaf_mat='leaf_willow'),
    'pollard': dict(H=(4.5, 6.5), stems=(1, 1), lean=(0.05, 0.2), r=0.06, flare=0.3, crown=0.75,
                    trunk=dict(len=0.45, seg=0.4, crook=0.3, up=0.5, droop=0.0, end=0.9, k=14),
                    lv=(dict(n=(26, 38), start=0.92, ang=(8, 48), len=0.6, shape='flat', seg=0.5, crook=0.12, up=0.5, droop=0.0, rr=0.12, end=0.2, k=5),
                        dict(n=(2, 4), start=0.4, ang=(25, 45), len=0.3, seg=0.3, crook=0.2, up=0.2, droop=0.2, rr=0.5, end=0.3, k=3)),
                    leaf=dict(n=17000, size=0.17, asp=0.22, lv=(1, 2), up=0.3, droop=0.3), bark='bark_pollard', leaf_mat='leaf_willow'),   # 06.12 (5а): своя кора
    'hazel': dict(H=(3.5, 5.0), stems=(8, 13), lean=(0.08, 0.38), r=0.012, flare=0.0, crown=0.5,
                  trunk=dict(len=1.0, seg=0.5, crook=0.15, up=0.3, droop=0.15, end=0.25, k=6),
                  lv=(dict(n=(7, 10), start=0.15, ang=(30, 60), len=0.35, shape='flat', seg=0.35, crook=0.3, up=0.1, droop=0.2, rr=0.5, end=0.3, k=4),
                      dict(n=(3, 5), start=0.2, ang=(30, 55), len=0.5, seg=0.25, crook=0.3, up=0.0, droop=0.2, rr=0.5, end=0.3, k=3)),
                  leaf=dict(n=17000, size=0.15, asp=0.85, lv=(0, 1, 2), up=0.6, droop=0.1, **{'from': {0: 0.3, 1: 0.0}}), bark='bark_hazel', leaf_mat='leaf_hazel'),
    'thorn': dict(H=(2.5, 4.0), stems=(3, 6), lean=(0.15, 0.45), r=0.02, flare=0.15, crown=0.6,
                  trunk=dict(len=0.9, seg=0.4, crook=0.4, up=0.3, droop=0.0, end=0.3, k=6),
                  lv=(dict(n=(6, 9), start=0.3, ang=(40, 75), len=0.42, shape='round', seg=0.3, crook=0.55, up=0.15, droop=0.05, rr=0.55, end=0.3, k=4),
                      dict(n=(4, 6), start=0.2, ang=(40, 70), len=0.45, seg=0.2, crook=0.5, up=0.05, droop=0.1, rr=0.5, end=0.3, k=3)),
                  leaf=dict(n=17000, size=0.11, asp=0.7, lv=(0, 1, 2), up=0.4, droop=0.1, **{'from': {0: 0.3, 1: 0.0}}), bark='bark_thorn', leaf_mat='leaf_thorn'),
    # 06.12.2026 (задача 5а): ягодные — боярышник, шиповник, рябина; berry — гроздья ягод на концах ветвей уровня lv
    # (p - доля ветвей с гроздью, n - ягод в грозди, r - радиус ягоды, spread - разброс грозди, elong - вытянутость, hang - провисание)
    'hawthorn': dict(H=(3.5, 5.5), stems=(2, 4), lean=(0.1, 0.35), r=0.025, flare=0.15, crown=0.6,
                     trunk=dict(len=0.85, seg=0.4, crook=0.45, up=0.35, droop=0.0, end=0.3, k=6),
                     lv=(dict(n=(7, 10), start=0.25, ang=(45, 80), len=0.45, shape='round', seg=0.3, crook=0.55, up=0.15, droop=0.1, rr=0.55, end=0.3, k=4),
                         dict(n=(5, 7), start=0.2, ang=(40, 70), len=0.45, seg=0.2, crook=0.5, up=0.05, droop=0.15, rr=0.5, end=0.3, k=3)),
                     leaf=dict(n=22000, size=0.075, asp=0.8, lv=(1, 2), up=0.4, droop=0.1, **{'from': {1: 0.2}}), bark='bark_thorn', leaf_mat='leaf_haw',
                     berry=dict(mat='berry_haw', lv=(1, 2), per=3, along=0.5, out=0.08, p=0.8, n=(6, 15), r=(0.0055, 0.007), spread=0.025, elong=1.15, hang=0.3)),
    'rose': dict(H=(1.4, 2.4), stems=(14, 22), lean=(0.15, 0.55), r=0.01, flare=0.0, crown=0.5,
                 trunk=dict(len=1.0, seg=0.3, crook=0.2, up=0.25, droop=0.55, end=0.3, k=5),
                 lv=(dict(n=(4, 7), start=0.3, ang=(30, 60), len=0.35, shape='flat', seg=0.2, crook=0.3, up=0.1, droop=0.3, rr=0.5, end=0.3, k=3),
                     dict(n=(2, 4), start=0.3, ang=(30, 60), len=0.4, seg=0.15, crook=0.3, up=0.05, droop=0.3, rr=0.5, end=0.3, k=3)),
                 leaf=dict(n=24000, size=0.045, asp=0.6, lv=(0, 1, 2), up=0.3, droop=0.2, **{'from': {0: 0.3}}), bark='bark_rose', leaf_mat='leaf_rose',
                 berry=dict(mat='berry_rose', lv=(0, 1, 2), per=2, along=0.4, out=0.05, p=0.7, n=(1, 4), r=(0.008, 0.011), spread=0.03, elong=1.5, hang=0.5)),
    'rowan': dict(H=(6.0, 9.0), stems=(1, 2), lean=(0.03, 0.12), r=0.018, flare=0.2, crown=0.55,
                  trunk=dict(len=0.9, seg=0.7, crook=0.15, up=0.55, droop=0.0, end=0.15, k=10),
                  lv=(dict(n=(9, 13), start=0.35, ang=(30, 55), len=0.4, shape='ovoid', seg=0.5, crook=0.3, up=0.35, droop=0.05, rr=0.5, end=0.3, k=6),
                      dict(n=(4, 6), start=0.2, ang=(30, 55), len=0.5, seg=0.3, crook=0.3, up=0.1, droop=0.2, rr=0.5, end=0.3, k=4)),
                  leaf=dict(n=42000, size=0.075, asp=0.3, lv=(1, 2), up=0.3, droop=0.3), bark='bark_rowan', leaf_mat='leaf_rowan',
                  berry=dict(mat='berry_rowan', lv=(1, 2), per=2, along=0.4, out=0.1, p=0.75, n=(25, 45), r=(0.0055, 0.0065), spread=0.035, elong=1.0, hang=0.8)),
    'osier': dict(H=(3.0, 4.5), stems=(12, 20), lean=(0.08, 0.4), r=0.008, flare=0.0, crown=0.6,
                  trunk=dict(len=1.0, seg=0.5, crook=0.08, up=0.4, droop=0.15, end=0.2, k=5),
                  lv=(dict(n=(3, 6), start=0.4, ang=(15, 35), len=0.3, shape='flat', seg=0.3, crook=0.15, up=0.3, droop=0.1, rr=0.5, end=0.3, k=3),),
                  leaf=dict(n=14000, size=0.15, asp=0.2, lv=(0, 1), up=0.4, droop=0.2, **{'from': {0: 0.12}}), bark='bark_osier', leaf_mat='leaf_willow'),
}

SHAPE = {'flat': lambda t: 1.0 + 0 * t, 'dome': lambda t: 1 - 0.5 * t ** 1.5, 'round': lambda t: 0.6 + 0.4 * np.sin(np.pi * (0.2 + 0.8 * t)),
         'ovoid': lambda t: 0.4 + 0.6 * np.sin(np.pi * (0.1 + 0.8 * t)), 'cone': lambda t: 1 - 0.8 * t}


def _grow(rng, p0, d0, L, r0, r1, c):
    n = max(2, int(math.ceil(L / c['seg']))); st = L / n
    P = [np.asarray(p0, float)]; D = [np.asarray(d0, float)]; d = np.asarray(d0, float)
    for i in range(n):
        t = (i + 0.5) / n
        d = _n(d + c['crook'] * rng.normal(size=3) * 0.35 + np.array([0, 0, c['up'] * 0.25 - c['droop'] * t * 0.35]))
        P.append(P[-1] + d * st); D.append(d)
    tt = np.linspace(0, 1, n + 1)
    return np.array(P), np.array(D), r0 + (r1 - r0) * tt ** 0.9


def _at(P, D, R, t):
    s = t * (len(P) - 1); i = min(int(s), len(P) - 2); f = s - i
    return P[i] * (1 - f) + P[i + 1] * f, _n(D[i] * (1 - f) + D[i + 1] * f), R[i] * (1 - f) + R[i + 1] * f


def skeleton(sp, seed):
    S = SPECIES[sp]; rng = np.random.default_rng(seed)
    H = rng.uniform(*S['H']); br = []   # (P, D, R, level, grp)
    ns = int(rng.integers(S['stems'][0], S['stems'][1] + 1))
    lv = (S['trunk'],) + tuple(S['lv'])
    stack = []
    # 06.12.2026 (задача 4, «кора ивы скручивается»): у ивы 2-3 толстых ствола выходили из одной точки в 5-20 см друг
    # от друга в случайные стороны и перекрещивались - вблизи ствол выглядел витым жгутом. fan - стволы расходятся веером
    # (азимуты через 360/ns, разброс fan рад), fan_off - отступ от центра не меньше радиуса ствола x fan_off.
    # Порядок вызовов rng прежний: у остальных пород деревья не меняются.
    fan = S.get('fan', 0.0); az0f = None
    for s in range(ns):
        az = rng.uniform(0, 2 * np.pi); le = rng.uniform(*S['lean']) * (1.0 if ns == 1 else 1.0 + 0.3 * s)
        if fan and ns > 1:
            if az0f is None: az0f = az
            az = az0f + s * 2 * np.pi / ns + (az - np.pi) / np.pi * fan
        d0 = _n([math.cos(az) * math.sin(le), math.sin(az) * math.sin(le), math.cos(le)])
        off = 0.0 if ns == 1 else rng.uniform(0.05, 0.12 + 0.03 * ns)
        r0 = S['r'] * H * (1.0 if ns == 1 else rng.uniform(0.6, 0.9) / math.sqrt(ns) * 1.4)
        if fan and ns > 1: off = max(off, r0 * S.get('fan_off', 1.2))
        p0 = np.array([math.cos(az) * off, math.sin(az) * off, -0.1])
        L = S['trunk']['len'] * H * (1.0 if s == 0 else rng.uniform(0.7, 0.95))
        stack.append((p0, d0, L, r0, 0, rng.random()))
    while stack:
        p0, d0, L, r0, l, grp = stack.pop()
        c = lv[l]
        P, D, R = _grow(rng, p0, d0, L, r0, r0 * c['end'], c)
        br.append((P, D, R, l, grp))
        if l + 1 >= len(lv): continue
        cc = lv[l + 1]; nch = int(rng.integers(cc['n'][0], cc['n'][1] + 1))
        if l == 0 and ns > 1: nch = max(2, int(round(nch / math.sqrt(ns) * 1.2)))
        if l > 0: nch = max(1, int(round(nch * min(1.3, (L / (H * 0.25)) ** 0.5 + 0.3))))
        ts = np.sort(rng.uniform(cc['start'], 0.98, nch)); az0 = rng.uniform(0, 2 * np.pi)
        for q, t in enumerate(ts):
            pp, dd, rp = _at(P, D, R, t)
            az = az0 + q * 2.39996 + rng.normal() * 0.3
            u = _perp(dd); v = np.cross(dd, u); w = math.cos(az) * u + math.sin(az) * v
            ang = math.radians(rng.uniform(*cc['ang']))
            cd = _n(math.cos(ang) * dd + math.sin(ang) * w)
            if l == 0:
                tt = (t - cc['start']) / max(1 - cc['start'], 1e-3)
                cl = cc['len'] * H * SHAPE[cc.get('shape', 'flat')](tt) * rng.uniform(0.8, 1.15)
            else:
                cl = cc['len'] * L * (1 - 0.45 * t) * rng.uniform(0.75, 1.2)
            g = rng.random() if l == 0 else float(np.clip(grp + 0.12 * rng.normal(), 0, 1))
            stack.append((pp - dd * rp * 0.5, cd, cl, max(rp * cc['rr'], 0.004), l + 1, g))
    top = max(b[0][:, 2].max() for b in br); k = H / max(top, 0.1)
    br = [(P * k, D, R * k, l, g) for P, D, R, l, g in br]
    return H, br


def make(sp, seed, name, mats):
    S = SPECIES[sp]; rng = np.random.default_rng(seed + 1000)
    H, br = skeleton(sp, seed)
    acc = Acc(); lv = (S['trunk'],) + tuple(S['lv'])
    for P, D, R, l, g in br:
        fl = None
        if l == 0 and S['flare'] > 0:
            ph = rng.uniform(0, 6.3); nl = int(rng.integers(4, 7)); fa = S['flare']
            fl = lambda th, ph=ph, nl=nl, fa=fa: 1 + fa * (0.6 + 0.4 * np.cos(nl * th + ph)) ** 3 * 2.2
        tube(acc, P, R, lv[l]['k'], 0, g, flare=fl)
    # листья
    Lf = S['leaf']; lmax = max(Lf['lv']); el = []
    for P, D, R, l, g in br:
        if l not in Lf['lv']: continue
        t0 = Lf.get('from', {}).get(l, 0.0 if l == lmax else (0.5 if l == lmax - 1 else 0.65))
        seg = np.linalg.norm(np.diff(P, axis=0), axis=1).sum() * (1 - t0)
        el.append((P, D, R, g, t0, seg))
    w = np.array([e[5] for e in el]); cnt = rng.multinomial(Lf['n'], w / w.sum())
    C = np.array([0, 0, H * S['crown']])
    Bs, As, Ns, Gs = [], [], [], []
    for (P, D, R, g, t0, _), m in zip(el, cnt):
        if m == 0: continue
        t = rng.uniform(t0, 1.0, m); s = t * (len(P) - 1); i = np.minimum(s.astype(int), len(P) - 2); f = (s - i)[:, None]
        pp = P[i] * (1 - f) + P[i + 1] * f; dd = _n(D[i] * (1 - f) + D[i + 1] * f)
        rn = _n(rng.normal(size=(m, 3))); wv = _n(rn - (rn * dd).sum(1, keepdims=True) * dd)
        Bs.append(pp + wv * Lf['size'] * rng.uniform(0.25, 1.5, (m, 1)) ** 1.3)
        A = _n(dd * 0.4 + wv * 0.75 + rng.normal(size=(m, 3)) * 0.35 + Z * (Lf['up'] - Lf['droop']) * 0.5)
        o = _n(pp - C)
        N0 = _n(Z * (0.6 + Lf['up']) + o * 0.6 + rng.normal(size=(m, 3)) * 0.55)
        Nn = _n(N0 - (N0 * A).sum(1, keepdims=True) * A)
        As.append(A); Ns.append(Nn); Gs.append(np.clip(0.68 * g + 0.32 * rng.random(m), 0, 1))
    B = np.concatenate(Bs); A = np.concatenate(As); Nn = np.concatenate(Ns); G = np.concatenate(Gs)
    Ls = Lf['size'] * rng.uniform(0.75, 1.25, len(B)); Ws = Ls * Lf['asp'] * rng.uniform(0.85, 1.15, len(B))
    leaves(acc, B, A, Nn, Ls, Ws, 1, G)
    Bq = S.get('berry')
    if Bq:   # 06.12 (5а): гроздья ягод — по concs ветвей уровней lv: per гроздей на ветку в последней доле along, плотные
        C0 = np.array([0, 0, H * S['crown']])
        for P, D, R, l, g in br:
            if l not in Bq['lv']: continue
            for q0 in range(Bq.get('per', 1)):
                if rng.random() > Bq['p']: continue
                tt = 1.0 - rng.random() * Bq.get('along', 0.0); kk = tt * (len(P) - 1); i0 = min(int(kk), len(P) - 2)
                base = P[i0] + (P[i0 + 1] - P[i0]) * (kk - i0)
                out = _n(base - C0); base = base + out * Bq.get('out', 0.0)
                d0 = _n(P[i0 + 1] - P[i0])
                for q in range(int(rng.integers(Bq['n'][0], Bq['n'][1] + 1))):
                    c = base + rng.normal(size=3) * Bq['spread'] - Z * Bq['spread'] * Bq['hang']
                    r = rng.uniform(*Bq['r']); dd = _n(d0 * 0.3 - Z * Bq['hang'] + rng.normal(size=3) * 0.4)
                    L = 2 * r * Bq['elong']; t = np.linspace(0, 1, 4)
                    tube(acc, c[None, :] + dd[None, :] * (t[:, None] - 0.5) * L, np.maximum(r * np.sin(np.pi * t) ** 0.5, 0.0003), 5, 2, rng.random())
    ob = acc.build(name, mats)
    ob['species'] = sp; ob['H'] = round(H, 2)
    return ob


# ---------------- прибрежные травы ----------------
def _hor(a): return np.array([math.cos(a), math.sin(a), 0.0])


def reed_clump(seed, name, mats, kind='norm'):
    # тростник (камыш в обиходе): стебли 1.6-2.7 м, узкие листья, метёлка наверху
    # 06.12.2026 (задача 4, «разнообразнее»): метёлки крупнее и гуще; kind: norm - куртина, young - низкая у уреза,
    # old - с сухими прошлогодними стеблями (часть сломана и свисает)
    K = dict(norm=dict(n=(30, 46), h=(1.6, 2.7), R=(0.55, 0.8), plume=0.85, dry=0.0),
             young=dict(n=(18, 30), h=(1.0, 1.7), R=(0.4, 0.6), plume=0.35, dry=0.0),
             old=dict(n=(30, 44), h=(1.7, 2.6), R=(0.6, 0.9), plume=0.7, dry=0.35))[kind]
    rng = np.random.default_rng(seed); acc = Acc(); wa = rng.uniform(0, 2 * np.pi); wind = _hor(wa)
    n = int(rng.integers(*K['n'])); R = rng.uniform(*K['R'])
    for s in range(n):
        r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.15])
        h = rng.uniform(*K['h']) * (1 - 0.25 * r / R); g = rng.random()
        dry = rng.random() < K['dry']
        if dry: g = rng.uniform(0.9, 1.0)
        d0 = _n(Z + wind * rng.uniform(0.0, 0.12) + rng.normal(size=3) * 0.05)
        if dry and rng.random() < 0.6:
            hb = h * rng.uniform(0.35, 0.7)
            P1 = ribbon(Acc(), base, d0, wind, hb, 0.01, 5, rng.uniform(0.05, 0.2), 0, 0, 0)
            hd = _n(_hor(rng.uniform(0, 2 * np.pi)) + wind * 0.5)
            P2 = ribbon(Acc(), P1[-1], _n(hd * 0.9 - Z * rng.uniform(0.2, 0.9)), _n(hd - Z), h - hb, 0.01, 5, rng.uniform(0.2, 0.6), 0, 0, 0)
            P = np.vstack([P1, P2[1:]])
        else:
            P = ribbon(Acc(), base, d0, wind, h, 0.01, 8, rng.uniform(0.05, 0.3), 0, 0, 0)
        tube(acc, P, np.linspace(0.0055, 0.003, len(P)), 3, 0, g)
        nl = int(rng.integers(0, 4)) if dry else int(rng.integers(5, 9)); az = rng.uniform(0, 2 * np.pi)
        for q in range(nl):
            t = 0.12 + 0.68 * (q + rng.random() * 0.5) / max(nl, 1); k = t * (len(P) - 1); i = min(int(k), len(P) - 2)
            p = P[i] + (P[i + 1] - P[i]) * (k - i); az += np.pi + rng.normal() * 0.4; hd = _n(_hor(az) + wind * 0.4)
            ribbon(acc, p, _n(Z * 0.8 + hd * 0.6), hd, rng.uniform(0.25, 0.45), rng.uniform(0.018, 0.026), 4, rng.uniform(0.9, 1.7), rng.uniform(-0.6, 0.6), 0, g)
        if (not dry or rng.random() < 0.5) and rng.random() < K['plume']:
            top = P[-1]
            for q in range(int(rng.integers(9, 15))):
                d = _n(Z * 0.45 + wind * 0.8 + rng.normal(size=3) * 0.3)
                ribbon(acc, top - Z * rng.uniform(0, 0.32), d, wind, rng.uniform(0.18, 0.36), rng.uniform(0.025, 0.04), 3, rng.uniform(0.6, 1.4), rng.uniform(-1, 1), 1, g, taper=0.4)
    return acc.build(name, mats)


def cattail_clump(seed, name, mats, kind='norm'):
    # рогоз: длинные плоские листья, стебли с бурым початком
    # 06.12.2026 (задача 4): kind dense - густой, много початков; autumn - листья желтеют, часть надломлена
    K = dict(norm=dict(nl=(14, 23), ns=(2, 6), dry=0.0), dense=dict(nl=(24, 36), ns=(5, 10), dry=0.1),
             autumn=dict(nl=(16, 26), ns=(2, 5), dry=0.45))[kind]
    rng = np.random.default_rng(seed); acc = Acc(); R = rng.uniform(0.3, 0.5); H = rng.uniform(1.4, 2.1)
    for s in range(int(rng.integers(*K['nl']))):
        r = R * 0.7 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.15])
        az = rng.uniform(0, 2 * np.pi); hd = _hor(az); g = rng.random(); bend = rng.uniform(0.3, 1.3)
        if rng.random() < K['dry']: g = rng.uniform(0.85, 1.0); bend = rng.uniform(1.4, 2.6)
        ribbon(acc, base, _n(Z + hd * rng.uniform(0.05, 0.25)), hd, H * rng.uniform(0.7, 1.1), rng.uniform(0.022, 0.032), 7,
               bend, rng.uniform(-0.8, 0.8), 0, g, taper=0.5)
    for s in range(int(rng.integers(*K['ns']))):
        r = R * 0.5 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.15])
        h = H * rng.uniform(0.85, 1.12); g = rng.random()
        P = ribbon(Acc(), base, _n(Z + rng.normal(size=3) * 0.04), _hor(a), h, 0.01, 8, rng.uniform(0, 0.12), 0, 0, 0)
        tube(acc, P, np.full(len(P), 0.0055), 4, 0, g)
        top = P[-1]; d = _n(P[-1] - P[-2]); L1 = rng.uniform(0.15, 0.22); rr = rng.uniform(0.014, 0.02)
        q = np.linspace(0, 1, 7); prof = rr * np.sqrt(np.clip(np.sin(np.pi * (0.06 + 0.88 * q)), 0, 1)) ** 0.5
        Ps = top - d * (L1 + 0.14) + d[None, :] * (q[:, None] * L1)
        tube(acc, Ps, prof, 8, 1, g)
        tube(acc, np.stack([top - d * 0.14, top]), np.array([0.004, 0.0015]), 4, 1, g)
    return acc.build(name, mats)


def sedge_clump(seed, name, mats, kind='norm'):
    # осока: плотная кочка узких дугой листьев 0.4-0.9 м
    # 06.12.2026 (задача 4): kind tussock - кочка (бурый ветошь понизу, листья свисают дугой), tall - осока острая 0.8-1.25 м
    # с бурыми колосками на стеблях
    rng = np.random.default_rng(seed); acc = Acc()
    if kind == 'norm':
        R = rng.uniform(0.15, 0.3)
        for s in range(int(rng.integers(45, 75))):
            r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.05])
            az = a + rng.normal() * 0.6; hd = _hor(az)
            ribbon(acc, base, _n(Z + hd * rng.uniform(0.1, 0.7)), hd, rng.uniform(0.4, 0.9), rng.uniform(0.009, 0.014), 5,
                   rng.uniform(0.6, 1.8), rng.uniform(-0.6, 0.6), 0, rng.random(), taper=0.6)
    elif kind == 'tussock':
        R = rng.uniform(0.2, 0.34); top = rng.uniform(0.12, 0.22)
        for s in range(int(rng.integers(60, 90))):   # ветошь: короткие бурые листья от бугра наружу и вниз
            r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); hd = _hor(a + rng.normal() * 0.4)
            base = np.array([r * math.cos(a), r * math.sin(a), top * (1 - (r / R) ** 2) - 0.03])
            ribbon(acc, base, _n(Z * 0.5 + hd), hd, rng.uniform(0.15, 0.35), rng.uniform(0.008, 0.013), 4,
                   rng.uniform(1.2, 2.3), rng.uniform(-0.6, 0.6), 0, rng.uniform(0.88, 1.0), taper=0.6)
        for s in range(int(rng.integers(70, 110))):  # живые листья: из макушки бугра, дугой наружу
            r = R * 0.75 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); hd = _hor(a + rng.normal() * 0.5)
            base = np.array([r * math.cos(a), r * math.sin(a), top * (1 - (r / R) ** 2)])
            ribbon(acc, base, _n(Z + hd * rng.uniform(0.15, 0.6)), hd, rng.uniform(0.5, 0.95), rng.uniform(0.009, 0.013), 6,
                   rng.uniform(1.2, 2.4), rng.uniform(-0.6, 0.6), 0, rng.random() * 0.85, taper=0.6)
    else:   # tall
        R = rng.uniform(0.2, 0.35)
        for s in range(int(rng.integers(55, 85))):
            r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.05])
            az = a + rng.normal() * 0.6; hd = _hor(az)
            ribbon(acc, base, _n(Z + hd * rng.uniform(0.05, 0.35)), hd, rng.uniform(0.8, 1.25), rng.uniform(0.008, 0.012), 6,
                   rng.uniform(0.3, 1.1), rng.uniform(-0.6, 0.6), 0, rng.random(), taper=0.6)
        for s in range(int(rng.integers(8, 15))):    # стебли с колосками
            r = R * 0.6 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.05])
            h = rng.uniform(0.9, 1.3); g = rng.uniform(0.3, 0.8)
            P = ribbon(Acc(), base, _n(Z + rng.normal(size=3) * 0.06), _hor(a), h, 0.01, 6, rng.uniform(0.05, 0.35), 0, 0, 0)
            tube(acc, P, np.linspace(0.0025, 0.0015, len(P)), 3, 0, g)
            for q in range(int(rng.integers(2, 5))):
                t = 0.78 + 0.2 * q / 4; k = t * (len(P) - 1); i = min(int(k), len(P) - 2)
                p = P[i] + (P[i + 1] - P[i]) * (k - i); d = _n(P[i + 1] - P[i] + rng.normal(size=3) * 0.25)
                L1 = rng.uniform(0.025, 0.06)
                tube(acc, np.stack([p, p + d * L1 * 0.5, p + d * L1]), np.array([0.004, 0.006, 0.002]), 5, 0, rng.uniform(0.95, 1.0))
    return acc.build(name, mats)


# ---------------- материалы ----------------
def _nt(m):
    m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    return nt, nt.nodes.new, nt.links.new


def _ramp(nt, stops):
    cr = nt.nodes.new('ShaderNodeValToRGB'); e = cr.color_ramp.elements
    while len(e) > 1: e.remove(e[-1])
    e[0].position = stops[0][0]; e[0].color = (*stops[0][1], 1)
    for p, c in stops[1:]:
        x = e.new(p); x.color = (*c, 1)
    return cr


def plantmat(name, stops, vt_k=0.0, r_k=1.0, obj_k=0.25, transl=0.3, rough=0.55, tint=(1.35, 1.45, 0.7)):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, N, L = _nt(m)
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); tr = N('ShaderNodeBsdfTranslucent'); mx = N('ShaderNodeMixShader')
    ar = N('ShaderNodeAttribute'); ar.attribute_name = 'leafrand'; av = N('ShaderNodeAttribute'); av.attribute_name = 'vt'
    oi = N('ShaderNodeObjectInfo')
    m1 = N('ShaderNodeMath'); m1.operation = 'MULTIPLY'; m1.inputs[1].default_value = r_k; L(ar.outputs['Fac'], m1.inputs[0])
    m2 = N('ShaderNodeMath'); m2.operation = 'MULTIPLY_ADD'; m2.inputs[1].default_value = vt_k; L(av.outputs['Fac'], m2.inputs[0]); L(m1.outputs[0], m2.inputs[2])
    m3 = N('ShaderNodeMath'); m3.operation = 'SUBTRACT'; m3.inputs[1].default_value = 0.5; L(oi.outputs['Random'], m3.inputs[0])
    m4 = N('ShaderNodeMath'); m4.operation = 'MULTIPLY_ADD'; m4.inputs[1].default_value = obj_k; m4.use_clamp = True
    L(m3.outputs[0], m4.inputs[0]); L(m2.outputs[0], m4.inputs[2])
    cr = _ramp(nt, stops); L(m4.outputs[0], cr.inputs[0])
    L(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = rough; bs.inputs['Specular IOR Level'].default_value = 0.35
    mc = N('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.blend_type = 'MULTIPLY'; mc.inputs[0].default_value = 1.0
    L(cr.outputs[0], mc.inputs[6]); mc.inputs[7].default_value = (*tint, 1); L(mc.outputs[2], tr.inputs['Color'])
    mx.inputs[0].default_value = transl; L(bs.outputs[0], mx.inputs[1]); L(tr.outputs[0], mx.inputs[2]); L(mx.outputs[0], out.inputs['Surface'])
    return m


def barkmat(name, light, dark, su=6.0, sv=1.2, depth=0.5, birch=False, twig=None):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    nt, N, L = _nt(m)
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled')
    tc = N('ShaderNodeTexCoord'); mp = N('ShaderNodeMapping'); mp.inputs['Scale'].default_value = (su, sv, 1.0); L(tc.outputs['UV'], mp.inputs['Vector'])
    vo = N('ShaderNodeTexVoronoi'); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 1.0; L(mp.outputs[0], vo.inputs['Vector'])
    no = N('ShaderNodeTexNoise'); no.inputs['Scale'].default_value = 2.5; no.inputs['Detail'].default_value = 8.0; L(mp.outputs[0], no.inputs['Vector'])
    fr = N('ShaderNodeMapRange'); fr.inputs[1].default_value = 0.0; fr.inputs[2].default_value = 0.16; L(vo.outputs['Distance'], fr.inputs[0])
    mu = N('ShaderNodeMath'); mu.operation = 'MULTIPLY'; L(fr.outputs[0], mu.inputs[0]); L(no.outputs['Fac'], mu.inputs[1])
    mu2 = N('ShaderNodeMath'); mu2.operation = 'MULTIPLY_ADD'; mu2.inputs[1].default_value = 1.6; mu2.inputs[2].default_value = -0.15; mu2.use_clamp = True
    L(mu.outputs[0], mu2.inputs[0])
    mc = N('ShaderNodeMix'); mc.data_type = 'RGBA'; L(mu2.outputs[0], mc.inputs[0]); mc.inputs[6].default_value = (*dark, 1); mc.inputs[7].default_value = (*light, 1)
    col = mc.outputs[2]; hgt = mu2.outputs[0]
    if birch:
        mp2 = N('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (2.2, 20.0, 1.0); L(tc.outputs['UV'], mp2.inputs['Vector'])
        v2 = N('ShaderNodeTexVoronoi'); v2.inputs['Scale'].default_value = 1.0; v2.inputs['Randomness'].default_value = 0.9; L(mp2.outputs[0], v2.inputs['Vector'])
        lr = N('ShaderNodeMapRange'); lr.inputs[1].default_value = 0.22; lr.inputs[2].default_value = 0.12; L(v2.outputs['Distance'], lr.inputs[0])
        wb = N('ShaderNodeMix'); wb.data_type = 'RGBA'; L(lr.outputs[0], wb.inputs[0]); wb.inputs[6].default_value = (0.56, 0.54, 0.49, 1); wb.inputs[7].default_value = (0.06, 0.05, 0.045, 1)
        oz = N('ShaderNodeSeparateXYZ'); L(tc.outputs['Object'], oz.inputs[0])
        bz = N('ShaderNodeMapRange'); bz.inputs[1].default_value = 2.4; bz.inputs[2].default_value = 0.4; L(oz.outputs['Z'], bz.inputs[0])
        bb = N('ShaderNodeMath'); bb.operation = 'MULTIPLY_ADD'; bb.inputs[1].default_value = 1.2; bb.use_clamp = True; L(bz.outputs[0], bb.inputs[0]); L(no.outputs['Fac'], bb.inputs[2])
        b2 = N('ShaderNodeMath'); b2.operation = 'SUBTRACT'; b2.use_clamp = True; L(bb.outputs[0], b2.inputs[0]); b2.inputs[1].default_value = 0.75
        b3 = N('ShaderNodeMath'); b3.operation = 'MULTIPLY'; b3.use_clamp = True; b3.inputs[1].default_value = 3.0; L(b2.outputs[0], b3.inputs[0])
        bm = N('ShaderNodeMix'); bm.data_type = 'RGBA'; L(b3.outputs[0], bm.inputs[0]); L(wb.outputs[2], bm.inputs[6]); L(mc.outputs[2], bm.inputs[7])
        col = bm.outputs[2]
        hm = N('ShaderNodeMath'); hm.operation = 'MULTIPLY'; L(b3.outputs[0], hm.inputs[0]); L(mu2.outputs[0], hm.inputs[1]); hgt = hm.outputs[0]
    if twig:
        ra = N('ShaderNodeAttribute'); ra.attribute_name = 'rad'
        tw = N('ShaderNodeMapRange'); tw.inputs[1].default_value = 0.035; tw.inputs[2].default_value = 0.012; L(ra.outputs['Fac'], tw.inputs[0])
        tm = N('ShaderNodeMix'); tm.data_type = 'RGBA'; L(tw.outputs[0], tm.inputs[0]); L(col, tm.inputs[6]); tm.inputs[7].default_value = (*twig, 1)
        col = tm.outputs[2]
    L(col, bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.88
    bu = N('ShaderNodeBump'); bu.inputs['Strength'].default_value = depth; bu.inputs['Distance'].default_value = 0.02; L(hgt, bu.inputs['Height'])
    L(bu.outputs[0], bs.inputs['Normal']); L(bs.outputs[0], out.inputs['Surface'])
    return m


LEAF_STOPS = {
    'leaf_oak': ((0.0, (0.035, 0.06, 0.018)), (0.55, (0.06, 0.085, 0.025)), (0.72, (0.12, 0.12, 0.03)), (0.86, (0.3, 0.22, 0.05)), (1.0, (0.25, 0.11, 0.03))),
    'leaf_birch': ((0.0, (0.06, 0.09, 0.022)), (0.48, (0.09, 0.11, 0.025)), (0.64, (0.22, 0.19, 0.035)), (0.78, (0.45, 0.33, 0.04)), (1.0, (0.52, 0.34, 0.035))),
    'leaf_alder': ((0.0, (0.03, 0.055, 0.018)), (0.85, (0.05, 0.075, 0.022)), (1.0, (0.1, 0.1, 0.03))),
    'leaf_willow': ((0.0, (0.07, 0.09, 0.045)), (0.7, (0.1, 0.115, 0.055)), (0.87, (0.22, 0.2, 0.06)), (1.0, (0.34, 0.27, 0.05))),
    'leaf_hazel': ((0.0, (0.05, 0.08, 0.02)), (0.5, (0.09, 0.11, 0.025)), (0.72, (0.3, 0.26, 0.05)), (1.0, (0.4, 0.3, 0.06))),
    # 06.12 (5а): ягодные; осенняя окраска — только у верхнего края шкалы (отдельные ветки, «немного»)
    'leaf_haw': ((0.0, (0.035, 0.06, 0.02)), (0.8, (0.065, 0.085, 0.025)), (0.88, (0.3, 0.2, 0.04)), (1.0, (0.35, 0.07, 0.03))),
    'leaf_rose': ((0.0, (0.04, 0.065, 0.022)), (0.82, (0.07, 0.09, 0.03)), (0.9, (0.33, 0.22, 0.04)), (1.0, (0.38, 0.1, 0.035))),
    'leaf_rowan': ((0.0, (0.04, 0.07, 0.022)), (0.86, (0.075, 0.1, 0.03)), (0.92, (0.38, 0.24, 0.04)), (1.0, (0.45, 0.1, 0.03))),
    'leaf_thorn': ((0.0, (0.035, 0.06, 0.02)), (0.72, (0.07, 0.08, 0.025)), (0.87, (0.25, 0.09, 0.03)), (1.0, (0.3, 0.06, 0.03))),
}
BARK = {
    'bark_oak': dict(light=(0.16, 0.14, 0.12), dark=(0.035, 0.03, 0.025), su=7.0, sv=1.0, depth=0.8),
    'bark_birch': dict(light=(0.12, 0.11, 0.1), dark=(0.03, 0.028, 0.025), su=8.0, sv=1.6, depth=0.6, birch=True, twig=(0.11, 0.055, 0.035)),
    'bark_alder': dict(light=(0.1, 0.095, 0.085), dark=(0.035, 0.032, 0.028), su=5.0, sv=2.0, depth=0.4),
    # 06.12 (задача 4): ива вблизи - кора светлее, серее, глубокие продольные борозды (было light 0.2/0.18/0.15, dark 0.05/0.045/0.035, su 6, sv 0.8, depth 0.9)
    'bark_willow': dict(light=(0.30, 0.28, 0.23), dark=(0.055, 0.05, 0.04), su=12.0, sv=2.0, depth=1.4, twig=(0.2, 0.13, 0.04)),
    'bark_hazel': dict(light=(0.2, 0.15, 0.11), dark=(0.09, 0.07, 0.05), su=3.0, sv=3.0, depth=0.15),
    'bark_thorn': dict(light=(0.12, 0.1, 0.085), dark=(0.04, 0.035, 0.03), su=6.0, sv=1.5, depth=0.5),
    'bark_osier': dict(light=(0.26, 0.17, 0.08), dark=(0.13, 0.08, 0.04), su=2.0, sv=4.0, depth=0.1),
    'bark_pollard': dict(light=(0.2, 0.18, 0.15), dark=(0.05, 0.045, 0.035), su=6.0, sv=0.8, depth=0.9, twig=(0.2, 0.13, 0.04)),   # 06.12: прежняя ивовая
    'bark_rose': dict(light=(0.17, 0.12, 0.08), dark=(0.07, 0.05, 0.035), su=3.0, sv=3.0, depth=0.1, twig=(0.12, 0.09, 0.04)),
    'bark_rowan': dict(light=(0.22, 0.21, 0.19), dark=(0.09, 0.085, 0.075), su=5.0, sv=2.0, depth=0.25),
}
HERB = {
    # 06.12 (задача 4): тростник светлее и серо-зеленее (было 0.07/0.09/0.035 - 0.12/0.13/0.05 - 0.32/0.27/0.13 - 0.42/0.34/0.18)
    'reed_mat': dict(stops=((0.0, (0.09, 0.11, 0.045)), (0.55, (0.15, 0.16, 0.07)), (0.8, (0.36, 0.31, 0.15)), (1.0, (0.48, 0.39, 0.21))), vt_k=0.45, r_k=0.6),
    # 06.12 (задача 4): метёлки в сентябре бурые с лиловым, светлеют к ноябрю (было 0.16/0.11/0.1 - 0.28/0.22/0.18 - 0.42/0.37/0.28)
    'reed_plume': dict(stops=((0.0, (0.13, 0.085, 0.075)), (0.6, (0.21, 0.145, 0.115)), (1.0, (0.33, 0.27, 0.2))), vt_k=0.3, r_k=0.7, transl=0.4),
    'cattail_leaf': dict(stops=((0.0, (0.06, 0.09, 0.03)), (0.6, (0.1, 0.12, 0.04)), (0.85, (0.3, 0.27, 0.1)), (1.0, (0.36, 0.3, 0.14))), vt_k=0.5, r_k=0.55),
    'cattail_spike': dict(stops=((0.0, (0.07, 0.035, 0.018)), (1.0, (0.12, 0.06, 0.03))), vt_k=0.0, r_k=1.0, transl=0.0, rough=0.85),
    'berry_haw': dict(stops=((0.0, (0.3, 0.02, 0.015)), (1.0, (0.5, 0.04, 0.025))), vt_k=0.0, r_k=1.0, obj_k=0.1, transl=0.1, rough=0.28),
    'berry_rose': dict(stops=((0.0, (0.45, 0.06, 0.015)), (1.0, (0.62, 0.15, 0.03))), vt_k=0.0, r_k=1.0, obj_k=0.1, transl=0.1, rough=0.22),
    'berry_rowan': dict(stops=((0.0, (0.6, 0.06, 0.012)), (1.0, (0.78, 0.14, 0.02))), vt_k=0.0, r_k=1.0, obj_k=0.1, transl=0.12, rough=0.3),
    'sedge_mat': dict(stops=((0.0, (0.07, 0.09, 0.035)), (0.55, (0.11, 0.12, 0.05)), (0.8, (0.28, 0.25, 0.1)), (1.0, (0.36, 0.3, 0.13))), vt_k=0.5, r_k=0.55),
}


def materials():
    for k, st in LEAF_STOPS.items(): plantmat(k, st)
    for k, v in BARK.items(): barkmat(k, **v)
    for k, v in HERB.items(): plantmat(k, **v)


SET = {   # коллекция прототипов: (порода, сиды)
    'vp_tr_dry': (('oak', (1, 2, 3)), ('birch', (4, 5, 6))),
    'vp_tr_wet': (('alder', (7, 8, 9)), ('willow', (10, 11, 12)), ('pollard', (13, 14))),
    'vp_sh_dry': (('hazel', (15, 16)), ('thorn', (17, 18))),
    'vp_sh_wet': (('osier', (19, 20, 21)),),
    'vp_sh_berry': (('hawthorn', (22, 23)), ('rose', (24, 25, 26))),   # 06.12 (5а)
    'vp_tr_rowan': (('rowan', (27, 28)),),
}
# 06.12 (5а): новые породы - ещё и в общие наборы рассева (в замке - TREE_G / SHRUB_G)
ALL = {'vp_trees_all': ('rowan',), 'vp_shrubs_all': ('hawthorn', 'rose')}


def _coll(name):
    _flora_guard()
    root = bpy.data.collections['veg_protos']
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    if c.name not in root.children: root.children.link(c)
    return c


def build(which=None):
    _flora_guard()
    materials(); M = bpy.data.materials; out = {}
    for cn, lst in SET.items():
        c = _coll(cn)
        for sp, seeds in lst:
            for q, sd in enumerate(seeds):
                nm = '%s_%d' % (sp, q)
                if which and nm not in which: continue
                mats = [M[SPECIES[sp]['bark']], M[SPECIES[sp]['leaf_mat']]] + ([M[SPECIES[sp]['berry']['mat']]] if SPECIES[sp].get('berry') else [])
                ob = make(sp, sd, nm, mats)
                if ob.name not in c.objects: c.objects.link(ob)
                for an, sps in ALL.items():
                    ca = bpy.data.collections.get(an)
                    if ca is not None and sp in sps and ob.name not in ca.objects: ca.objects.link(ob)
                out[nm] = (len(ob.data.polygons), ob['H'])
    return out


def build_herbs():
    _flora_guard()
    M = bpy.data.materials; materials(); out = {}
    # 06.12.2026 (задача 4): у каждой группы новые варианты (kind) - тростник низкий и с сухими стеблями, рогоз густой и осенний,
    # осока кочкой и высокая с колосками
    for cn, fn, mats, seeds in (('vp_reed', reed_clump, ('reed_mat', 'reed_plume'),
                                 ((31, 'norm'), (32, 'norm'), (33, 'norm'), (34, 'norm'), (35, 'young'), (36, 'young'), (37, 'old'), (38, 'old'))),
                                ('vp_cattail', cattail_clump, ('cattail_leaf', 'cattail_spike'),
                                 ((41, 'norm'), (42, 'norm'), (43, 'norm'), (44, 'dense'), (45, 'autumn'))),
                                ('vp_sedge', sedge_clump, ('sedge_mat',),
                                 ((51, 'norm'), (52, 'norm'), (53, 'norm'), (54, 'tussock'), (55, 'tussock'), (56, 'tall'), (57, 'tall')))):
        c = _coll(cn)
        for q, (sd, kind) in enumerate(seeds):
            nm = cn[3:] + '_%d' % q
            ob = fn(sd, nm, [M[m] for m in mats], kind)
            if ob.name not in c.objects: c.objects.link(ob)
            out[nm] = len(ob.data.polygons)
    return out


def preview(names, y=3200.0, gap=None):
    # показать прототипы рядом (для проверки); unpreview() убирает
    c = bpy.data.collections.get('_preview') or bpy.data.collections.new('_preview')
    if c.name not in bpy.context.scene.collection.children: bpy.context.scene.collection.children.link(c)
    x = 3000.0
    for nm in names:
        o = bpy.data.objects[nm]; w = max(o.dimensions.x, o.dimensions.y, 2.0)
        x += w * 0.6; o.location = (x, y, 0); x += w * 0.6 + (gap or 1.0)
        if o.name not in c.objects: c.objects.link(o)
    return x


def unpreview():
    c = bpy.data.collections.get('_preview')
    if not c: return
    for o in list(c.objects): c.objects.unlink(o); o.location = (0, 0, 0)


# --- растительность вынесена в библиотеку (06.12.2026) ---
FLORA_FILE = r'C:\Seneshal\Assets\seneshal_flora.blend'
FLORA_MSG = ("Образцы растительности (veg_protos, vp_*) вынесены в " + FLORA_FILE +
             " и подключены в замок ссылкой. Строить и править образцы - в файле растительности, "
             "порядок - C:\\Seneshal\\Assets\\build\\FLORA.md")


def _flora_linked():
    vp = bpy.data.collections.get('veg_protos')
    return vp is not None and vp.library is not None


def _flora_guard():
    if _flora_linked():
        raise RuntimeError(FLORA_MSG)


def _flora_check(col, names, exact=False):
    have = {o.name for o in col.objects}
    want = {nm for nm in names if bpy.data.objects.get(nm) is not None}
    if (exact and have != want) or (not exact and not want <= have):
        raise RuntimeError(FLORA_MSG + " | набор %s в библиотеке не совпадает с нужным: не хватает %s, лишние %s"
                           % (col.name, sorted(want - have), sorted(have - want) if exact else []))

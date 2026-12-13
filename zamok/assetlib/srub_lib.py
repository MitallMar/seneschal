"""srub_lib.py — генератор сруба для подградья (06.12.2026; v3 — 07.12.2026: кровли тёс/дранка/солома,
трубы и дымник, ставни, козырёк, пакля в пазах, брошенное состояние, перекос).

Дом собирается из отдельных брёвен: венцы «в обло» с остатком, самцы на фронтонах,
слеги, кровля из колотого тёса в два слоя, охлупень, причелины, окна, дверь, цоколь.

    sl = bpy.data.texts['srub_lib.py'].as_module()
    sl.materials()                          # пересобрать материалы srub_*
    sl.house('posad_S1_house', loc, rot_z, seed=1, W=5.5, D=7.5)

Координаты дома: x — вдоль улицы (ширина W), y — вглубь (D), фасад-фронтон на y = +D/2,
начало координат — середина основания на уровне земли.
"""
import bpy, bmesh, math, random
import numpy as np
from mathutils import Vector, Matrix

COLL = 'posad'
MATS = ['srub_wood', 'srub_end', 'srub_roof', 'window_dark', 'srub_stone', 'srub_door',
        'srub_thatch', 'srub_caulk', 'srub_membrane', 'srub_iron', 'srub_clay', 'srub_boulder', 'srub_mortar']
W_WOOD, W_END, W_ROOF, W_DARK, W_STONE, W_DOOR, W_THATCH, W_CAULK, W_MEMB, W_IRON, W_CLAY, W_BOULDER, W_MORTAR = range(13)

P = dict(
    d=0.27, d_var=0.07, taper=0.11,      # диаметр бревна, разброс, сбег (доля)
    pk=0.82,                               # шаг венцов = pk * d
    over=0.30, over_var=0.07,              # остаток за углом
    seg=0.12, ring=24,
    flats=(1, 3), flat_d=(0.05, 0.11), roof_gap=0.05,                     # шаг вдоль бревна, точек по окружности
    bow=0.06, sag=0.015, wob=0.055, knots=(4, 9),
    pitch=42.0, eave=0.55, gable_over=0.55, rp=0.10,
    board_w=(0.15, 0.34), board_t=0.042,
    plinth=0.42,                           # высота цоколя над самой высокой точкой земли
)


# ---------------------------------------------------------------- сборщик меша
class Acc:
    def __init__(s):
        s.V, s.UV, s.R = [], [], []
        s.F, s.M, s.S = [], [], []
        s.n = 0

    def add(s, V, F, M, UV, rnd, smooth):
        V = np.asarray(V, float)
        s.V.append(V)
        s.UV.append(np.asarray(UV, float))
        s.R.append(np.full(len(V), rnd))
        if isinstance(F, np.ndarray):
            F = [tuple(int(i) for i in f) for f in (F + s.n)]
        else:
            F = [tuple(i + s.n for i in f) for f in F]
        s.F += F
        s.M += [M] * len(F) if isinstance(M, int) else list(M)
        s.S += [smooth] * len(F) if isinstance(smooth, bool) else list(smooth)
        s.n += len(V)

    def mesh(s, name, z_floor, deform=None):
        V = np.concatenate(s.V)
        if deform is not None:
            V = deform(V)
        UV = np.concatenate(s.UV)
        R = np.concatenate(s.R)
        me = bpy.data.meshes.get(name)
        if me:
            bpy.data.meshes.remove(me)
        me = bpy.data.meshes.new(name)
        me.vertices.add(len(V))
        me.vertices.foreach_set('co', V.astype(np.float32).ravel())
        sizes = np.array([len(f) for f in s.F], dtype=np.int32)
        vi = np.fromiter((i for f in s.F for i in f), dtype=np.int32, count=int(sizes.sum()))
        me.loops.add(len(vi))
        me.loops.foreach_set('vertex_index', vi)
        me.polygons.add(len(s.F))
        me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(sizes)[:-1]]).astype(np.int32))
        me.update(calc_edges=True)
        me.polygons.foreach_set('material_index', np.array(s.M, dtype=np.int32))
        try:
            me.polygons.foreach_set('use_smooth', np.array(s.S, dtype=bool))
        except Exception:
            a = me.attributes.get('sharp_face') or me.attributes.new('sharp_face', 'BOOLEAN', 'FACE')
            a.data.foreach_set('value', ~np.array(s.S, dtype=bool))
        uv = me.uv_layers.new(name='srubUV')
        uv.data.foreach_set('uv', UV[vi].astype(np.float32).ravel())
        # проекция в метрах для камня цоколя
        pu = me.uv_layers.new(name='projUV')
        Vl = V[vi]
        me.update()
        pn = np.zeros(len(s.F) * 3)
        me.polygons.foreach_get('normal', pn)
        pn = pn.reshape(-1, 3)
        pn_l = np.repeat(pn, sizes, axis=0)
        ax = np.argmax(np.abs(pn_l), axis=1)
        puv = np.where(ax[:, None] == 0, Vl[:, [1, 2]], np.where(ax[:, None] == 1, Vl[:, [0, 2]], Vl[:, [0, 1]]))
        pu.data.foreach_set('uv', puv.astype(np.float32).ravel())
        me.uv_layers.active = me.uv_layers['srubUV']
        a = me.attributes.new('lograndom', 'FLOAT', 'POINT')
        a.data.foreach_set('value', R.astype(np.float32))
        a = me.attributes.new('hgt', 'FLOAT', 'POINT')
        a.data.foreach_set('value', (V[:, 2] - z_floor).astype(np.float32))
        bm = bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        bm.to_mesh(me)
        bm.free()
        return me


def _frame(a):
    a = np.asarray(a, float)
    a = a / np.linalg.norm(a)
    up = np.array([0, 0, 1.0])
    if abs(a @ up) > 0.9:
        up = np.array([1.0, 0, 0])
    side = np.cross(a, up)
    side /= np.linalg.norm(side)
    up = np.cross(side, a)
    return a, side, up


# ---------------------------------------------------------------- бревно
def log(acc, c0, a, L, r0, r1, rng, mat=W_WOOD, cut0=None, cut1=None, bow=None, sag=None, rough=1.0):
    """Бревно от точки c0 по оси a длиной L, радиус r0 -> r1.
    cut = (наклон, угол, уклон_кровли_или_None) — рубленый торец; None — обычный рубленый."""
    a, side, up = _frame(a)
    c0 = np.asarray(c0, float)
    R = P['ring']
    ns = max(2, int(math.ceil(L / P['seg']))) + 1
    t = np.linspace(0, 1, ns)
    th = np.linspace(0, 2 * np.pi, R + 1)
    bw = rng.uniform(-1, 1) * P['bow'] if bow is None else bow
    sg = P['sag'] * rng.uniform(0.3, 1.0) if sag is None else sag
    cen = (c0[None, :] + np.outer(t * L, a) + np.outer(np.sin(np.pi * t) * bw, side)
           - np.outer(np.sin(np.pi * t) * sg, up))
    r = r0 + (r1 - r0) * t
    ph = [rng.uniform(0, 6.283) for _ in range(4)]
    f1, f2 = rng.uniform(1, 3), rng.uniform(0.4, 1.0)
    wob = P['wob'] * (0.55 * np.sin(3 * th[None, :] + ph[0] + t[:, None] * f1 * 3)
                      + 0.35 * np.sin(5 * th[None, :] + ph[1] + t[:, None] * L * f2)
                      + 0.45 * np.sin(2 * th[None, :] + ph[2] + t[:, None] * 2))
    rr = r[:, None] * (1 + wob)
    for _ in range(rng.randint(*P['knots'])):
        tk, ak = rng.uniform(0.04, 0.96), rng.uniform(0, 2 * np.pi)
        s_ = rng.uniform(0.035, 0.07) / max(L, 0.3)
        dth = np.angle(np.exp(1j * (th[None, :] - ak)))
        rr = rr + rng.uniform(0.006, 0.02) * np.exp(-((t[:, None] - tk) ** 2) / (2 * s_ ** 2) - dth ** 2 / (2 * 0.22 ** 2))
    if rough > 0:
        g = np.random.default_rng(rng.randint(0, 10**9))
        Lt = t[:, None] * L
        ro = np.zeros_like(rr)
        for (kth, wl, amp) in ((7, 0.45, 0.022), (4, 0.8, 0.018), (11, 0.28, 0.012), (2, 1.6, 0.02)):
            ro += amp * np.sin(kth * th[None, :] + g.uniform(0, 6.283) + 6.283 * Lt / (wl * g.uniform(0.8, 1.25)))
        ro += g.normal(0, 0.004, ro.shape)
        rr = rr * (1 + rough * ro)
        for _ in range(rng.randint(*P['flats'])):
            ak = rng.uniform(0, 2 * np.pi); tc = rng.uniform(0.1, 0.9)
            hw = rng.uniform(0.25, 0.8) / max(L, 0.3)
            dep = rng.uniform(*P['flat_d']) * rough
            env = np.clip(1 - np.abs(t - tc) / hw, 0, 1) ** 0.5
            c_ = np.cos(th - ak)[None, :]
            lim = r[:, None] * (1 - dep * env[:, None])
            m_ = (c_ > 0.05) & (rr * c_ > lim)
            rr = np.where(m_, lim / np.maximum(c_, 0.05), rr)
    rr[:, -1] = rr[:, 0]
    ct, st = np.cos(th), np.sin(th)
    V = cen[:, None, :] + rr[:, :, None] * (ct[None, :, None] * side[None, None, :] + st[None, :, None] * up[None, None, :])

    def _cut(cut, i, sgn):
        if cut is None:
            cut = (rng.uniform(0.0, 0.18), rng.uniform(0, 6.283), None)
        tilt, phi, slope = cut
        off = tilt * rr[i] * np.cos(th - phi)
        if slope is not None:
            off = off + (1 - st) * rr[i] / math.tan(slope)
        V[i] += sgn * off[:, None] * a[None, :]

    _cut(cut0, 0, -1)
    _cut(cut1, -1, 1)
    u0 = rng.uniform(0, 50)
    rm = float(rr.mean())
    UV = np.stack([np.repeat(t * L + u0, R + 1), np.tile(th * rm, ns)], 1)
    rnd = rng.random()
    i = np.arange(ns - 1)[:, None] * (R + 1)
    j = np.arange(R)[None, :]
    F = np.stack([i + j, i + j + 1, i + j + 1 + R + 1, i + j + R + 1], -1).reshape(-1, 4)
    acc.add(V.reshape(-1, 3), F, mat, UV, rnd, True)
    # торцы: кольцо -> внутреннее кольцо -> центр (рубленая выпуклость)
    for idx, sgn in ((0, -1), (ns - 1, 1)):
        ring = V[idx, :R]
        cc = ring.mean(0)
        bulge = rng.uniform(0.004, 0.018)
        inner = cc + (ring - cc) * rng.uniform(0.45, 0.6) + sgn * a * bulge * 0.7
        inner += np.random.default_rng(rng.randint(0, 99999)).normal(0, 0.004, inner.shape)
        cen_p = cc + sgn * a * bulge
        pv = np.array([rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25)]) * rm
        Vc = np.concatenate([ring, inner, cen_p[None]])
        loc = Vc - cc
        UVc = np.stack([loc @ side, loc @ up], 1) - pv
        Fc = [(k, (k + 1) % R, R + (k + 1) % R, R + k) for k in range(R)] + [(R + k, R + (k + 1) % R, 2 * R) for k in range(R)]
        acc.add(Vc, Fc, W_END, UVc, rnd, True)
    return cen


# ---------------------------------------------------------------- доска (тёс, причелина, косяк)
def board(acc, c0, a, wdir, L, w, t, rng, mat=W_ROOF, nseg=6, rag=0.07, twist=0.02, out=None):
    a, _, _ = _frame(a)
    wdir = np.asarray(wdir, float)
    wdir = wdir - a * (wdir @ a)
    wdir /= np.linalg.norm(wdir)
    nrm = np.cross(a, wdir)
    if out is not None and float(np.dot(nrm, out)) < 0:
        nrm = -nrm
    c0 = np.asarray(c0, float)
    s = np.linspace(0, 1, nseg + 1)
    V = []
    UV = []
    tw = rng.uniform(-twist, twist)
    bw = rng.uniform(-0.018, 0.018)
    e0 = [rng.uniform(-rag, rag) for _ in range(2)]
    e1 = [rng.uniform(-rag, rag) for _ in range(2)]
    for k, sv in enumerate(s):
        for side_i, ws in enumerate((-0.5, 0.5)):
            for h in (0.0, 1.0):
                ext = 0.0
                if k == 0:
                    ext = -e0[side_i]
                if k == nseg:
                    ext = e1[side_i]
                p = c0 + a * (sv * L + ext) + wdir * (ws * w) + nrm * (h * t + tw * ws * math.sin(math.pi * sv) * 2 + bw * math.sin(math.pi * sv))
                V.append(p)
                UV.append((sv * L, ws * w + h * 0.01))
    V = np.array(V)
    idx = lambda k, si, h: k * 4 + si * 2 + h
    F = []
    for k in range(nseg):
        F.append((idx(k, 0, 1), idx(k, 1, 1), idx(k + 1, 1, 1), idx(k + 1, 0, 1)))  # верх
        F.append((idx(k, 0, 0), idx(k + 1, 0, 0), idx(k + 1, 1, 0), idx(k, 1, 0)))  # низ
        F.append((idx(k, 0, 0), idx(k, 0, 1), idx(k + 1, 0, 1), idx(k + 1, 0, 0)))
        F.append((idx(k, 1, 0), idx(k + 1, 1, 0), idx(k + 1, 1, 1), idx(k, 1, 1)))
    F.append((idx(0, 0, 0), idx(0, 1, 0), idx(0, 1, 1), idx(0, 0, 1)))
    F.append((idx(nseg, 0, 0), idx(nseg, 0, 1), idx(nseg, 1, 1), idx(nseg, 1, 0)))
    acc.add(V, F, mat, np.array(UV) + rng.uniform(0, 30), rng.random(), False)


def box(acc, c, size, rng, mat, rot=0.0):
    sx, sy, sz = size
    cx, cy, cz = c
    co, si = math.cos(rot), math.sin(rot)
    pts = []
    for z in (0, sz):
        for x, y in ((-sx / 2, -sy / 2), (sx / 2, -sy / 2), (sx / 2, sy / 2), (-sx / 2, sy / 2)):
            pts.append((cx + x * co - y * si, cy + x * si + y * co, cz + z))
    F = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    V = np.array(pts)
    acc.add(V, F, mat, V[:, :2], rng.random(), False)


# ---------------------------------------------------------------- мелкие детали
def tube(acc, pts, rad, rng, mat, ring=8, wob=0.25):
    """Тонкая неровная трубка по точкам (пакля и мох в пазах, жерди-перевязи)."""
    pts = np.asarray(pts, float)
    n = len(pts)
    th = np.linspace(0, 2 * np.pi, ring + 1)
    V, UV = [], []
    L = 0.0
    for i in range(n):
        a = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]
        a, side, up = _frame(a)
        if i:
            L += float(np.linalg.norm(pts[i] - pts[i - 1]))
        rr = rad * (1 + wob * (rng.random() - 0.5) * 2)
        for k, t in enumerate(th):
            q = pts[i] + rr * (math.cos(t) * side + math.sin(t) * up)
            V.append(q)
            UV.append((L, t * rad))
    F = []
    for i in range(n - 1):
        for k in range(ring):
            a0 = i * (ring + 1) + k
            F.append((a0, a0 + 1, a0 + ring + 2, a0 + ring + 1))
    acc.add(np.array(V), F, mat, np.array(UV), rng.random(), True)


def shutter(acc, hinge, along, out, ang, wl, hs, rng, z0, hang=False):
    """Ставня из колотых досок с двумя накладками. hinge — низ петлевой кромки на наружной грани;
    along — от петли к середине окна; out — наружу; ang — раскрытие, рад (0 — закрыта)."""
    along = np.asarray(along, float); out = np.asarray(out, float)
    u = along * math.cos(ang) + out * math.sin(ang)
    n = -along * math.sin(ang) + out * math.cos(ang)
    up = np.array([0, 0, 1.0])
    tilt = 0.0
    if hang:                       # висит на одной петле — перекошена
        tilt = rng.uniform(0.25, 0.45)
        up = up * math.cos(tilt) - u * math.sin(tilt)
        up /= np.linalg.norm(up)
    base = np.asarray(hinge, float) + np.array([0, 0, z0]) + n * 0.01
    nb = 3
    bw = wl / nb
    for i in range(nb):
        board(acc, base + u * (bw * (i + 0.5)), up, u, hs, bw - 0.006, 0.028, rng, mat=W_DOOR, nseg=3, rag=0.015, twist=0.006, out=n)
    for zz in (0.12, hs - 0.2):
        board(acc, base + up * zz + u * 0.02 + n * 0.028, u, up, wl - 0.05, 0.08, 0.022, rng, mat=W_DOOR, nseg=2, rag=0.01, twist=0.003, out=n)
        q = base + up * (zz + 0.02) + n * 0.05 + u * 0.12
        box(acc, (q[0], q[1], q[2]), (0.24 if abs(u[0]) > 0.5 else 0.012, 0.24 if abs(u[1]) > 0.5 else 0.012, 0.035), rng, W_IRON)


def stone_stack(acc, cx, cy, z0, z1, sx, sy, rng, mat, course=0.17):
    """Труба или столб из бутовых камней: ряды неровных брусков, сверху плита."""
    z = z0
    row = 0
    while z < z1:
        h = course * rng.uniform(0.8, 1.2)
        for (ax, L, off) in ((0, sx, -sy / 2), (0, sx, sy / 2), (1, sy, -sx / 2), (1, sy, sx / 2)):
            s = -L / 2 + (0.08 if row % 2 else 0.0)
            while s < L / 2 - 0.05:
                l = min(rng.uniform(0.16, 0.3), L / 2 - s)
                j = rng.uniform(-0.012, 0.012)
                if ax == 0:
                    c = (cx + s + l / 2, cy + off * 0.86 + j, z)
                    sz = (l - 0.012, 0.13 + rng.uniform(0, 0.03), h - 0.01)
                else:
                    c = (cx + off * 0.86 + j, cy + s + l / 2, z)
                    sz = (0.13 + rng.uniform(0, 0.03), l - 0.012, h - 0.01)
                box(acc, c, sz, rng, mat, rot=rng.uniform(-0.03, 0.03))
                s += l
        z += h
        row += 1
    box(acc, (cx, cy, z), (sx + 0.1, sy + 0.1, 0.07), rng, mat, rot=rng.uniform(-0.05, 0.05))


def boulder(acc, c, size, rng, mat, rot=0.0, flat_top=None, flat_bot=None, nlat=9, nlon=14, round_=None,
            cuts=0, e0=None, flat_xy=None, smooth=True):
    """Бутовый камень: сплюснутый неровный эллипсоид без острых углов.
    size — (длина, глубина, высота); flat_top/flat_bot — z, по которому камень мягко срезан (постель под бревно, опора).
    cuts — число плоских сколов (0 — округлый валун, 4–7 — сколотый бут с гранями);
    e0 — показатель суперэллипсоида (0,3–0,45 — почти брусок, 0,7 — округлый камень);
    flat_xy — доля, на которую бока срезаны плоскостью (для вставки камня в кладку)."""
    sx, sy, sz = size
    g = np.random.default_rng(rng.randint(0, 10**9))
    la = np.linspace(-np.pi / 2, np.pi / 2, nlat)
    lo = np.linspace(0, 2 * np.pi, nlon, endpoint=False)
    LA, LO = np.meshgrid(la, lo, indexing='ij')
    dirs = np.stack([np.cos(LA) * np.cos(LO), np.cos(LA) * np.sin(LO), np.sin(LA)], -1)
    rr = np.ones(LA.shape)
    for _ in range(6):
        v = g.normal(size=3); v /= np.linalg.norm(v)
        rr += g.uniform(0.05, 0.14) * (dirs @ v) ** 2 * g.choice((-1, 1))
    for _ in range(4):                      # сколы и бугры помельче
        v = g.normal(size=3); v /= np.linalg.norm(v)
        rr += g.uniform(0.03, 0.06) * np.clip(dirs @ v, 0, None) ** 6 * g.choice((-1, 1))
    rr += g.normal(0, 0.012, rr.shape)
    # скруглённый, но угловатый брусок: грани плоские, рёбра мягкие
    e = (g.uniform(0.55, 0.75) if e0 is None else e0) if round_ is None else round_ * g.uniform(0.92, 1.05)
    ex = np.sign(dirs[..., 0]) * np.abs(dirs[..., 0]) ** e
    ey = np.sign(dirs[..., 1]) * np.abs(dirs[..., 1]) ** e
    ez = np.sign(dirs[..., 2]) * np.abs(dirs[..., 2]) ** e
    P_ = np.stack([ex * sx / 2, ey * sy / 2, ez * sz / 2], -1) * rr[..., None]
    co, si = math.cos(rot), math.sin(rot)
    X = P_[..., 0] * co - P_[..., 1] * si
    Y = P_[..., 0] * si + P_[..., 1] * co
    Z = P_[..., 2]
    V = np.stack([X + c[0], Y + c[1], Z + c[2]], -1)
    # плоские сколы: срезаем всё, что вышло за случайную плоскость
    if cuts:
        Vf0 = V.reshape(-1, 3)
        for _ in range(cuts):
            nv = g.normal(size=3)
            nv[2] *= g.uniform(0.35, 0.8)          # сколы чаще сверху и снизу
            nv /= np.linalg.norm(nv)
            half = 0.5 * math.sqrt((sx * nv[0]) ** 2 + (sy * nv[1]) ** 2 + (sz * nv[2]) ** 2)
            dpl = half * g.uniform(0.70, 0.92)
            pr = Vf0 @ nv - (float(np.dot(np.array(c, float), nv)) + dpl)
            over = pr > 0
            if over.any():
                Vf0[over] -= pr[over, None] * nv[None, :]
        V = Vf0.reshape(V.shape)
    if flat_xy is not None:
        lim = flat_xy * min(abs(x) for x in (size[0], size[1])) if False else flat_xy
        Vf1 = V.reshape(-1, 3)
        for ax in (0, 1):
            for sgn in (1, -1):
                lim = sgn * (size[ax] / 2) * flat_xy
                over = (Vf1[:, ax] - lim) * sgn
                m = over > 0
                if m.any():
                    Vf1[m, ax] -= over[m] * sgn
        V = Vf1.reshape(V.shape)
    def softclip(z, lim, up):
        k = 0.02
        if up:
            return lim - k * np.log1p(np.exp((lim - z) / k)) if False else np.minimum(z, lim) - 0.0
        return np.maximum(z, lim)
    if flat_top is not None:
        over = V[..., 2] - flat_top
        V[..., 2] = np.where(over > 0, flat_top + over * 0.12, V[..., 2])
    if flat_bot is not None:
        und = flat_bot - V[..., 2]
        V[..., 2] = np.where(und > 0, flat_bot - und * 0.12, V[..., 2])
    # сетка: полосы по широте + полюса
    Vf = V.reshape(-1, 3)
    F = []
    idx = lambda i, j: i * nlon + (j % nlon)
    for i in range(nlat - 1):
        for j in range(nlon):
            F.append((idx(i, j), idx(i, j + 1), idx(i + 1, j + 1), idx(i + 1, j)))
    UV = np.stack([LO.ravel() * (sx + sy) / 4, LA.ravel() * sz / 2], 1)
    acc.add(Vf, F, mat, UV, rng.random(), smooth)
    # фактическая длина вдоль своей оси — по ней и шагаем в кладке
    dv_ = np.array([math.cos(rot), math.sin(rot), 0.0])
    pr_ = Vf @ dv_
    return float(pr_.max() - pr_.min())


def plinth_stones(acc, X0, X1, Y0, Y1, zb, zt_, th, rng, kind='rubble'):
    """Цоколь из камня по периметру. Виды:
    'rubble'   — бут: 2–3 ряда неровных скруглённых камней вперевязку, мелкие и крупные вперемешку;
    'boulders' — валуны: 1–2 ряда крупных окатанных камней, между ними тёмные щели;
    'low'      — плитняк: 3–4 тонких ряда плоских камней, цоколь пониже и ровнее;
    'piers'    — на столбиках: камни-опоры под углами и посередине стен, между ними — тёмное подполье
                 (бедный двор, старая изба, хозпостройка).
    За камнями ('rubble', 'boulders', 'low') — утопленная тёмная забутовка, чтобы не было просветов."""
    H = zt_ - zb
    if kind == 'piers':
        # опоры: столбик из 2–3 камней под каждым углом и через 2–2.8 м по стенам
        pts = [(X0, Y0), (X0, Y1), (X1, Y0), (X1, Y1)]
        for (a, b) in (((X0, Y0), (X1, Y0)), ((X0, Y1), (X1, Y1)), ((X0, Y0), (X0, Y1)), ((X1, Y0), (X1, Y1))):
            L = math.hypot(b[0] - a[0], b[1] - a[1])
            n = max(0, int(L / rng.uniform(2.0, 2.8)))
            for k in range(1, n + 1):
                t = k / (n + 1) + rng.uniform(-0.05, 0.05)
                pts.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
        for (cx, cy) in pts:
            z = zb
            nst = 2 if H < 0.45 else 3
            for k in range(nst):
                h = H / nst * rng.uniform(1.0, 1.2)
                top = zt_ + 0.005 if k == nst - 1 else None
                sz_ = th * rng.uniform(1.2, 1.6) * (1.0 - 0.12 * k)
                boulder(acc, (cx + rng.uniform(-0.04, 0.04), cy + rng.uniform(-0.04, 0.04), z + h / 2),
                        (sz_, sz_ * rng.uniform(0.8, 1.0), h), rng, W_BOULDER, rot=rng.uniform(0, 3.14), flat_top=top,
                        round_=0.85)
                z += h * 0.9
        # тёмное подполье за опорами (глубоко утоплено)
        ins = 0.18
        box(acc, (0, (Y0 + Y1) / 2, zb), (X1 - X0 - 2 * ins, Y1 - Y0 - 2 * ins, H - 0.02), rng, W_MORTAR)
        return
    if kind == 'boulders':
        nrow = 1 if H < 0.42 else 2
        lens = (0.35, 0.72); hk = (0.9, 1.3); rnd_ = 0.95; ins = 0.1; dk = (1.0, 1.25)
        cuts_, e0_ = 0, None
    elif kind == 'low':
        nrow = max(3, int(round(H / 0.12)))
        lens = (0.24, 0.55); hk = (0.95, 1.18); rnd_ = None; ins = 0.06; dk = (0.95, 1.15)
        cuts_, e0_ = 6, 0.30
    else:
        nrow = max(2, int(round(H / 0.24)))
        lens = None; hk = (0.98, 1.20); rnd_ = None; ins = 0.07; dk = (0.95, 1.15)
        cuts_, e0_ = 5, 0.36
    rh = H / nrow
    for (cx, cy, sx_, sy_) in ((0, Y0, X1 - X0 + th - 2 * ins, th - 2 * ins), (0, Y1, X1 - X0 + th - 2 * ins, th - 2 * ins),
                               (X0, 0, th - 2 * ins, Y1 - Y0 - th), (X1, 0, th - 2 * ins, Y1 - Y0 - th)):
        box(acc, (cx, cy, zb), (sx_, sy_, H - 0.01), rng, W_MORTAR)
    first_stone = len(acc.V)
    walls = [((X0 - th / 2, Y0), (X1 + th / 2, Y0), (0, -1)), ((X0 - th / 2, Y1), (X1 + th / 2, Y1), (0, 1)),
             ((X0, Y0 + th / 2), (X0, Y1 - th / 2), (-1, 0)), ((X1, Y0 + th / 2), (X1, Y1 - th / 2), (1, 0))]
    for wi, (a, b, o) in enumerate(walls):
        a = np.array(a, float); b = np.array(b, float)
        L = float(np.linalg.norm(b - a)); dv = (b - a) / L
        ang = math.atan2(dv[1], dv[0])
        for row in range(nrow):
            z0r = zb + row * rh
            s = -rng.uniform(0.0, 0.18) if row % 2 else 0.0
            if wi >= 2:
                s += 0.12
            while s < L - 0.05:
                if lens is None:
                    l = rng.choice((rng.uniform(0.16, 0.26), rng.uniform(0.28, 0.42), rng.uniform(0.4, 0.58)))
                else:
                    l = rng.uniform(*lens)
                l = min(l, L - s + 0.05)
                h = rh * rng.uniform(*hk)
                dep = th * rng.uniform(*dk)
                cpos = a + dv * (s + l / 2)
                face = np.array(o, float) * rng.uniform(-0.01, 0.03 if kind != 'boulders' else 0.07)
                cz = z0r + h / 2 + rng.uniform(-0.04, 0.03) * (0.4 if kind == 'low' else 1.0)
                top = zt_ + 0.005 if row == nrow - 1 else None
                ext = boulder(acc, (cpos[0] + face[0], cpos[1] + face[1], cz), (l * 1.06, dep, h), rng, W_BOULDER,
                              rot=ang + rng.uniform(-0.06, 0.06), flat_top=top, round_=rnd_,
                              cuts=cuts_, e0=e0_, smooth=not cuts_,
                              nlat=13 if cuts_ else 9, nlon=18 if cuts_ else 14)
                # подтёсок: мелкий сколочный камень в шов между крупными
                if cuts_ and rng.random() < 0.30 and l > 0.18:
                    l2 = l * rng.uniform(0.26, 0.46)
                    h2 = h * rng.uniform(0.35, 0.6)
                    boulder(acc, (cpos[0] + face[0] * 1.1 + dv[0] * (l / 2 + l2 * 0.3),
                                  cpos[1] + face[1] * 1.1 + dv[1] * (l / 2 + l2 * 0.3), z0r + h2 / 2 + rh * 0.12),
                            (l2, dep * 0.8, h2), rng, W_BOULDER,
                            rot=ang + rng.uniform(-0.4, 0.4), cuts=2, e0=0.45)
                if cuts_:
                    # 80 % камней впритык (шаг меньше длины), 20 % — с малым зазором
                    s += ext * rng.uniform(0.955, 1.005)
                else:
                    s += l * rng.uniform(0.85, 1.0)
    for (cx, cy) in ((X0, Y0), (X0, Y1), (X1, Y0), (X1, Y1)):
        for row in range(nrow):
            z0r = zb + row * rh
            top = zt_ + 0.005 if row == nrow - 1 else None
            boulder(acc, (cx, cy, z0r + rh * 0.55), (th * 1.25, th * 1.2, rh * (1.25 if kind != 'low' else 1.0)), rng, W_BOULDER,
                    rot=rng.uniform(0, 3.14), flat_top=top, round_=rnd_,
                    cuts=cuts_, e0=e0_, smooth=not cuts_,
                    nlat=13 if cuts_ else 9, nlon=18 if cuts_ else 14)

    if kind == 'rubble':
        # Подтёсываем бут относительно плоскости раствора, включая углы и мелочь.
        # Мягкое ограничение сохраняет сколы и не меняет шаг кладки.
        bed = th / 2 - ins
        for verts in acc.V[first_stone:]:
            verts[:, 2] = np.minimum(verts[:, 2], zt_ - 0.009)
            shoulder = np.clip((verts[:, 2] - (zt_ - 0.075)) / 0.075, 0, 1)
            relief = 0.045 - 0.025 * shoulder ** 2
            for axis, lo, hi in ((0, X0, X1), (1, Y0, Y1)):
                coord = verts[:, axis]
                dist = np.maximum(lo - coord, coord - hi) - bed
                outside = dist > 0
                t = dist[outside] / relief[outside]
                coord[outside] -= np.sign(coord[outside] - (lo + hi) / 2) * (
                    dist[outside] - relief[outside] * t / (1 + t ** 3) ** (1 / 3))
            # Небольшая фаска на ребре двух наружных граней.
            x, y = verts[:, 0], verts[:, 1]
            dx = np.maximum(X0 - x, x - X1) - bed
            dy = np.maximum(Y0 - y, y - Y1) - bed
            bevel = np.maximum(dx + dy - 1.45 * relief, 0) * 0.5
            x -= np.sign(x - (X0 + X1) / 2) * bevel
            y -= np.sign(y - (Y0 + Y1) / 2) * bevel


# ---------------------------------------------------------------- дом
def house(name, loc=(0, 0, 0), rot=0.0, seed=1, W=5.5, D=7.5, courses=13,
          windows_front=((-1.1, 0.5, 1.0, 0.42), (1.1, 0.5, 1.0, 0.42)),
          windows_side=((1.7, 0.5, 1.0, 0.42),), door=(-1.6, 0.85, 1.55),
          door_side=1, roof='tes', plinth=True, ground=None, state='ok',
          smoke='dymnik', gable=None, canopy=True, shutters=True, fill='dark',
          caulk=True, settle=0.04, ridge_cross=None, chimney_xy=(-0.75, -0.9), steps='auto'):
    """Изба-сруб.
    windows_* — (центр вдоль стены, ширина, низ над полом, высота); door — (центр вдоль y, ширина, высота).
    door_side: +1 — дверь в стене x = +W/2, -1 — в стене x = -W/2.
    roof: 'tes' | 'dranka' | 'soloma'. state: 'ok' | 'abandoned'.
    smoke: 'dymnik' (курная: дымник в кровле + волоковое окошко) | 'stone' (труба из бута) | 'clay' (труба, обмазанная глиной) | None.
    gable: 'logs' (самцы) | 'boards' (зашит вертикальной доской); по умолчанию boards у соломы, logs у остальных.
    fill: 'dark' (волоковые/тёмные) | 'membrane' (бычий пузырь/слюда, для изб побогаче).
    settle — осадка одного угла, м (перекос); у брошенной больше.
    steps — ступени к двери: 'stone' (две плиты бута) | 'wood' (помост из колотых досок на лежнях и ступень-полубревно) | None;
    'auto' — по seed (у дома на столбиках — деревянные)."""
    rng = random.Random(seed)
    aband = state == 'abandoned'
    d = P['d']
    r = d / 2
    p = P['pk'] * d
    pitch = math.radians(P['pitch'] if roof != 'soloma' else 47.0)
    if gable is None:
        gable = 'boards' if roof == 'soloma' else 'logs'
    if ridge_cross is None:
        ridge_cross = roof == 'dranka'
    zg = 0.0
    zmin = -0.35
    if ground is not None:
        zg, zmin = ground
    z0 = zg + P['plinth']          # низ первого венца (относительно начала координат дома)
    acc = Acc()
    X0, X1, Y0, Y1 = -W / 2, W / 2, -D / 2, D / 2
    eave = P['eave'] if roof != 'soloma' else 0.75
    gover = P['gable_over'] if roof != 'soloma' else 0.5

    def rlog(kf=1.0):
        rad = (r + rng.uniform(-P['d_var'], P['d_var']) / 2) * kf
        tp = rad * P['taper'] * rng.uniform(0.6, 1.2)
        return (rad + tp / 2, rad - tp / 2) if rng.random() < 0.5 else (rad - tp / 2, rad + tp / 2)

    dwall = 'right' if door_side > 0 else 'left'

    # То же зерно, что при выборе цоколя. Нужен до сборки нижнего венца.
    plinth_kind = plinth
    if plinth and not isinstance(plinth, str):
        plinth_kind = random.Random(seed * 7 + 3).choice(('rubble', 'rubble', 'rubble', 'low', 'low', 'piers'))

    def wall_courses(wall):
        k0 = 0 if wall in ('front', 'back') else -1
        off = 0.0 if wall in ('front', 'back') else 0.5
        return [(k, z0 + r + (k + off) * p) for k in range(k0, courses)]

    # проёмы: (стена, центр, ширина, низ, верх, вид, номера венцов|None)
    ops = []
    for xc, w, sill, h in windows_front:
        ops.append(['front', xc, w, sill, h, 'win', None])
    if door:
        yc, w, h = door
        ops.append([dwall, yc, w, 0.0, h, 'door', None])
    for yc, w, sill, h in windows_side:
        ops.append([dwall, yc, w, sill, h, 'win', None])
    if smoke == 'dymnik':
        # волоковые окошки — в один венец, под потолком: на фасаде над окнами и на стене с дверью
        kv = courses - 3
        ops.append(['front', 0.0, 0.34, None, None, 'vol', [kv]])
        ops.append([dwall, 0.6 if door and door[0] < 0 else -0.6, 0.34, None, None, 'vol', [kv]])

    z_top_side = z0 + r + (courses - 1 + 0.5) * p + r      # верх последнего бокового венца
    zt = z_top_side + P['roof_gap']

    def zroof(x):
        return zt + (W / 2 - abs(x)) * math.tan(pitch)

    # брошенная: на стене с дверью выпали нижние брёвна у одного угла
    gap = None
    if aband:
        gs = -1 if rng.random() < 0.5 else 1
        gap = (dwall, (Y0 + 0.05, Y0 + 1.5) if gs < 0 else (Y1 - 1.5, Y1 - 0.05), {0, 1})

    opening_info = []
    seams = []          # (стена, z, [(s0, s1)]) — пазы для пакли
    for wall in ('front', 'back', 'left', 'right'):
        if wall in ('front', 'back'):
            yw = Y1 if wall == 'front' else Y0
            a = np.array([1.0, 0, 0])
            span = (X0, X1)
            pos = lambda s, z, yw=yw: np.array([s, yw, z])
        else:
            xw = X1 if wall == 'right' else X0
            a = np.array([0, 1.0, 0])
            span = (Y0, Y1)
            pos = lambda s, z, xw=xw: np.array([xw, s, z])
        crs = wall_courses(wall)
        zc_map = dict(crs)
        cut_k = {}
        for op in ops:
            if op[0] != wall:
                continue
            _, sc, w, sill, h, kind, ks = op
            if ks is None:
                lo, hi = z0 + sill, z0 + sill + h
                ks = [k for k, zc in crs if lo - 0.02 < zc < hi + 0.02]
                if kind == 'door':
                    ks = [k for k, zc in crs if zc < hi + 0.02]
            if not ks:
                continue
            for k in ks:
                cut_k.setdefault(k, []).append((sc - w / 2, sc + w / 2))
            below = zc_map.get(min(ks) - 1)
            above = zc_map.get(max(ks) + 1)
            zb = (below + r * 0.55) if below is not None else z0
            za = (above - r * 0.55) if above is not None else zc_map[max(ks)] + r
            opening_info.append((wall, sc, w, zb, za, kind))
        if gap and gap[0] == wall:
            for k in gap[2]:
                cut_k.setdefault(k, []).append(gap[1])
        prev = None
        for k, zc in crs:
            o1, o2 = rng.uniform(-1, 1) * P['over_var'], rng.uniform(-1, 1) * P['over_var']
            s0, s1 = span[0] - P['over'] - o1, span[1] + P['over'] + o2
            if k == -1:   # окладной половинный под боковыми стенами — без остатка
                s0, s1 = span[0] + 0.05, span[1] - 0.05
            pieces = [(s0, s1)]
            for (c0_, c1_) in sorted(cut_k.get(k, [])):
                new = []
                for (q0, q1) in pieces:
                    if c1_ <= q0 or c0_ >= q1:
                        new.append((q0, q1))
                        continue
                    if c0_ - q0 > 0.15:
                        new.append((q0, c0_ - 0.02))
                    if q1 - c1_ > 0.15:
                        new.append((c1_ + 0.02, q1))
                pieces = new
            kf = 1.12 - 0.2 * max(k, 0) / max(courses - 1, 1)
            for (q0, q1) in pieces:
                ra, rb = rlog(kf)
                start = len(acc.V)
                log(acc, pos(q0, zc), a, q1 - q0, ra, rb, rng)
                if k == -1 and plinth_kind == 'rubble':
                    # Плоская постель окладного полубревна на уровне верха раствора.
                    for part in acc.V[start:]:
                        part[:, 2] = np.maximum(part[:, 2], z0 + 0.008)
            # паз между этим венцом и предыдущим — только в пролёте стены и там, где есть оба бревна
            if prev is not None and k >= 0:
                def clip(pp):
                    return [(max(a_, span[0] + 0.12), min(b_, span[1] - 0.12)) for a_, b_ in pp if min(b_, span[1] - 0.12) - max(a_, span[0] + 0.12) > 0.2]
                both = []
                for a_, b_ in clip(pieces):
                    for c_, e_ in clip(prev[1]):
                        lo_, hi_ = max(a_, c_), min(b_, e_)
                        if hi_ - lo_ > 0.2:
                            both.append((lo_ + 0.03, hi_ - 0.03))
                seams.append((wall, (zc + prev[0]) / 2, both))
            prev = (zc, pieces)
        # фронтоны
        if wall in ('front', 'back'):
            if gable == 'logs':
                k = courses
                while True:
                    zc = z0 + r + k * p
                    rad = r * rng.uniform(0.9, 1.0)
                    h = W / 2 - (zc + rad - zt + 0.015) / math.tan(pitch)
                    if h < 0.3:
                        break
                    cut = (0.0, 0.0, pitch)
                    log(acc, pos(-h, zc), a, 2 * h, rad, rad * rng.uniform(0.9, 1.0), rng, cut0=cut, cut1=cut, bow=0.0)
                    k += 1
            else:
                # зашит вертикальной колотой доской, внизу — брус по верху сруба
                zb_ = z_top_side - 0.02
                ow = 1 if wall == 'front' else -1
                x = X0 + 0.05
                while x < X1 - 0.08:
                    bw_ = rng.uniform(0.16, 0.26)
                    xm = x + bw_ / 2
                    top = zroof(xm) - 0.04 - abs(bw_ / 2 * math.tan(pitch))
                    if top - zb_ > 0.1:
                        board(acc, (xm, yw + ow * (r * 0.6), zb_), (0, 0, 1), (1, 0, 0), top - zb_, bw_ - 0.01, 0.035, rng,
                              mat=W_WOOD, nseg=3, rag=0.02, twist=0.006, out=(0, ow, 0))
                    x += bw_
                log(acc, (X0 - 0.2, yw + ow * r * 0.5, zb_ - 0.03), (1, 0, 0), W + 0.4, 0.09, 0.085, rng, rough=0.3)

    # пакля и мох в пазах
    if caulk:
        for wall, zs, segs in seams:
            for s0_, s1_ in segs:
                n = max(3, int((s1_ - s0_) / 0.25) + 1)
                ss = np.linspace(s0_, s1_, n)
                off = r * 0.86
                if wall == 'front':
                    pts = [(s, Y1 + off + rng.uniform(-0.01, 0.01), zs + rng.uniform(-0.008, 0.008)) for s in ss]
                elif wall == 'back':
                    pts = [(s, Y0 - off + rng.uniform(-0.01, 0.01), zs + rng.uniform(-0.008, 0.008)) for s in ss]
                elif wall == 'right':
                    pts = [(X1 + off + rng.uniform(-0.01, 0.01), s, zs + rng.uniform(-0.008, 0.008)) for s in ss]
                else:
                    pts = [(X0 - off + rng.uniform(-0.01, 0.01), s, zs + rng.uniform(-0.008, 0.008)) for s in ss]
                tube(acc, pts, rng.uniform(0.022, 0.032), rng, W_CAULK, ring=8, wob=0.35)

    # косяки, окна, двери, ставни
    for (wall, sc, w, zb, za, kind) in opening_info:
        front_like = wall in ('front', 'back')
        if front_like:
            yw = Y1 if wall == 'front' else Y0
            out = np.array([0, 1.0 if wall == 'front' else -1.0, 0])
            alongv = np.array([1.0, 0, 0])
            P0 = lambda s, yw=yw: np.array([s, yw, 0.0])
        else:
            xw = X1 if wall == 'right' else X0
            out = np.array([1.0 if wall == 'right' else -1.0, 0, 0])
            alongv = np.array([0, 1.0, 0])
            P0 = lambda s, xw=xw: np.array([xw, s, 0.0])
        jamb_w = 0.08 if kind != 'vol' else 0.05

        def bx(c, along_len, out_len, h, mat):
            if front_like:
                box(acc, (c[0], c[1], c[2]), (along_len, out_len, h), rng, mat)
            else:
                box(acc, (c[0], c[1], c[2]), (out_len, along_len, h), rng, mat)

        for sx in (-1, 1):
            c = P0(sc + sx * (w / 2 + jamb_w / 2)); c[2] = zb - 0.06
            bx(c, jamb_w, d * 0.95, za - zb + 0.12, W_WOOD)
        if kind in ('win', 'vol'):
            c = P0(sc) + out * 0.02; c[2] = zb - 0.06
            bx(c, w + 2 * jamb_w, d * 0.9, 0.07, W_WOOD)                        # подоконная доска
            c = P0(sc) + out * 0.02; c[2] = za
            bx(c, w + 2 * jamb_w, d * 0.9, 0.06, W_WOOD)                        # верхняя колода
            mat_fill = W_MEMB if (kind == 'win' and fill == 'membrane' and not aband) else W_DARK
            c = P0(sc) - out * (0.05 if mat_fill == W_DARK else -0.02); c[2] = zb
            bx(c, w, 0.02, za - zb, mat_fill)
            if kind == 'vol':
                # задвижка — доска, сдвинутая вбок наполовину
                c = P0(sc + w * rng.uniform(0.3, 0.6)) - out * 0.03; c[2] = zb + 0.01
                bx(c, w, 0.03, za - zb - 0.02, W_DOOR)
            elif shutters:
                face = r * 0.95 + 0.06
                hs = za - zb + 0.1
                wl = w / 2 + jamb_w + 0.01
                for sx in (-1, 1):
                    if aband and sx < 0:
                        continue          # одна ставня потеряна
                    hinge = P0(sc + sx * (w / 2 + jamb_w)) + out * face
                    ang = math.radians(rng.uniform(135, 165)) if not aband else math.radians(rng.uniform(95, 130))
                    shutter(acc, hinge, -sx * alongv, out, ang, wl, hs, rng, zb - 0.05, hang=aband)
        else:   # дверь
            c = P0(sc) - out * 0.25; c[2] = zb
            bx(c, w, 0.02, za - zb, W_DARK)                                     # темнота сеней за дверью
            c = P0(sc) + out * 0.02; c[2] = za
            bx(c, w + 2 * jamb_w, d * 0.9, 0.08, W_WOOD)
            if not aband:
                nb = max(3, int(round(w / 0.19)))
                bwid = w / nb
                base = P0(sc - w / 2) + out * 0.02
                for i in range(nb):
                    q = base + alongv * (bwid * (i + 0.5)); q[2] = zb
                    board(acc, q, (0, 0, 1), alongv, za - zb - 0.02, bwid - 0.008, 0.045, rng,
                          mat=W_DOOR, nseg=4, rag=0.01, twist=0.004, out=out)
                for zz in (zb + 0.25, za - 0.35):
                    q = base + alongv * 0.06 + out * 0.045; q[2] = zz
                    board(acc, q, alongv, (0, 0, 1), w - 0.12, 0.13, 0.035, rng,
                          mat=W_DOOR, nseg=3, rag=0.01, twist=0.003, out=out)
                    q = base + alongv * (0.3 if door_side > 0 else w - 0.3) + out * 0.085; q[2] = zz + 0.045
                    bx(q, 0.55, 0.012, 0.045, W_IRON)                          # кованая петля-полоса
                q = P0(sc + w * 0.32 * (1 if door_side > 0 else -1)) + out * 0.09; q[2] = zb + 0.95
                bx(q, 0.05, 0.03, 0.05, W_IRON)                                 # скоба-ручка
            c = P0(sc); c[2] = zb - 0.12
            bx(c, w + 0.2, d * 1.05, 0.12, W_WOOD)                              # порог
            # ступени от порога до земли
            stp = steps
            if stp == 'auto':
                pk = plinth if isinstance(plinth, str) else random.Random(seed * 7 + 3).choice(('rubble', 'rubble', 'boulders', 'low', 'piers'))
                stp = 'wood' if pk == 'piers' else random.Random(seed * 5 + 2).choice(('stone', 'wood'))
            hgt = zb - zg
            rot_a = math.atan2(alongv[1], alongv[0])
            if stp == 'stone' and hgt > 0.12:
                # верхняя плита — вплотную к цоколю, вровень с порогом; нижняя — ниже и дальше
                q = P0(sc) + out * (r + 0.27); q[2] = zg + hgt * 0.5 - 0.06
                boulder(acc, q, (w + 0.45, 0.5, hgt + 0.12), rng, W_BOULDER, rot=rot_a + rng.uniform(-0.04, 0.04),
                        flat_top=zb - 0.015, round_=0.5)
                if hgt > 0.28:
                    q = P0(sc) + out * (r + 0.72); q[2] = zg + hgt * 0.25 - 0.05
                    boulder(acc, q, (w + 0.7, 0.55, hgt * 0.5 + 0.1), rng, W_BOULDER, rot=rot_a + rng.uniform(-0.08, 0.08),
                            flat_top=zg + hgt * 0.52 - (0.04 if aband else 0.0), round_=0.5)
            elif stp == 'wood' and hgt > 0.12:
                top = zb - 0.012
                dep = 0.55
                # лежни — два коротких бревна от стены наружу, под ними камни
                for sx in (-1, 1):
                    q = P0(sc + sx * (w / 2 + 0.05)) + out * (r * 0.4); q[2] = top - 0.05 - 0.085
                    log(acc, q, out, dep + 0.1, 0.085, 0.08, rng, rough=0.5)
                    q2 = P0(sc + sx * (w / 2 + 0.05)) + out * (r + dep * 0.6); q2[2] = zg + (top - 0.22 - zg) / 2
                    boulder(acc, q2, (0.26, 0.26, max(0.1, top - 0.2 - zg)), rng, W_BOULDER, rot=rng.uniform(0, 3), round_=0.8,
                            flat_top=top - 0.215)
                # настил помоста — колотые доски вдоль стены
                o_ = r * 0.5
                while o_ < r * 0.5 + dep:
                    bw_ = rng.uniform(0.14, 0.2)
                    q = P0(sc - w / 2 - 0.25) + out * (o_ + bw_ / 2); q[2] = top - 0.05
                    board(acc, q, alongv, out, w + 0.5, bw_ - 0.01, 0.05, rng, mat=W_WOOD, nseg=3, rag=0.03, out=(0, 0, 1))
                    o_ += bw_
                # нижняя ступень — полубревно, стёсанное сверху, на земле
                if hgt > 0.28:
                    q = P0(sc - w / 2 - 0.15) + out * (r * 0.5 + dep + 0.2); q[2] = zg + hgt * 0.5 - 0.16
                    log(acc, q, alongv, w + 0.3, 0.16, 0.15, rng, rough=0.6, cut0=None)
                    q = P0(sc - w / 2 - 0.15) + out * (r * 0.5 + dep + 0.2 - 0.12); q[2] = zg + hgt * 0.5 - 0.035
                    board(acc, q + out * 0.12, alongv, out, w + 0.3, 0.2, 0.035, rng, mat=W_WOOD, nseg=3, rag=0.02, out=(0, 0, 1))
            # козырёк над дверью на двух кронштейнах
            if canopy and not aband:
                zc_ = za + 0.32
                cw = w + 0.7
                cl = 0.75
                for sx in (-1, 1):
                    q = P0(sc + sx * (cw / 2 - 0.12)) + out * (r * 0.3); q[2] = zc_
                    log(acc, q, out, cl, 0.05, 0.045, rng, rough=0.4)
                cp = math.radians(33)
                hw = cw / 2
                for sx in (-1, 1):
                    slope = alongv * sx * math.cos(cp) - np.array([0, 0, 1.0]) * math.sin(cp)
                    nrm_c = alongv * sx * math.sin(cp) + np.array([0, 0, 1.0]) * math.cos(cp)
                    top = P0(sc) + out * (r * 0.2); top[2] = zc_ + 0.07 + hw * math.tan(cp)
                    s_ = 0.0
                    while s_ < hw / math.cos(cp) + 0.08:
                        bw_ = rng.uniform(0.12, 0.2)
                        q = top + slope * (s_ + bw_ / 2)
                        board(acc, q, out, slope, cl + 0.12, bw_ - 0.01, 0.03, rng, mat=W_ROOF, nseg=2, rag=0.02, twist=0.004, out=nrm_c)
                        s_ += bw_ - 0.012
                    # подзор — доска по краю ската
                    q = top + out * (cl + 0.1)
                    board(acc, q, slope, (0, 0, 1), hw / math.cos(cp) + 0.08, 0.12, 0.025, rng, mat=W_WOOD, nseg=3, rag=0.01, out=out)

    # слеги
    Ls = D + 2 * gover
    xs = [0.0, -W / 2 * 0.62, W / 2 * 0.62]
    for xp in xs:
        rp = P['rp'] * rng.uniform(0.9, 1.15) * (1.25 if xp == 0 else 1)
        zc = zroof(xp) - (rp * 1.08 + 0.01) / math.cos(pitch)
        log(acc, (xp, Y0 - gover + rng.uniform(0.04, 0.1), zc), (0, 1, 0), Ls - rng.uniform(0.12, 0.2), rp, rp * 0.9, rng, bow=0.0, rough=0.3)

    ridge = zroof(0)
    ystart, yend = Y0 - gover, Y1 + gover
    # дыра в кровле у брошенной: (скат, центр вдоль ската 0..1, центр y, полуоси)
    hole = None
    if aband:
        hole = (1 if rng.random() < 0.5 else -1, rng.uniform(0.35, 0.55), rng.uniform(Y0 + 1.2, Y1 - 1.5), 0.28, 1.1)

    def in_hole(sgn, u, y):
        if not hole or sgn != hole[0]:
            return False
        return ((u - hole[1]) / hole[3]) ** 2 + ((y - hole[2]) / hole[4]) ** 2 < 1.0

    bt = P['board_t']
    for sgn in (-1, 1):
        xe = sgn * (W / 2 + eave)
        ze = zroof(xe)
        Lb = math.hypot(xe, ridge - ze) + 0.05
        adir = np.array([-xe, 0, ridge - ze]) / math.hypot(xe, ridge - ze)
        nrm = np.array([sgn * math.sin(pitch), 0, math.cos(pitch)])
        if roof == 'tes':
            y = ystart
            gaps = []
            while y < yend - 0.05:
                w = min(rng.uniform(*P['board_w']), yend - y)
                dz = rng.uniform(-0.06, 0.06)
                ad2 = adir + np.array([0, rng.uniform(-0.003, 0.003), 0])
                q = np.array([xe, y + w / 2, ze]) - adir * dz
                du = 0.0
                if hole and sgn == hole[0]:
                    dy = (y + w / 2 - hole[2]) / hole[4]
                    if abs(dy) < 1:
                        du = hole[3] * math.sqrt(1 - dy * dy)
                if du > 0:
                    l1 = (hole[1] - du) * Lb + dz
                    l2 = (1 - hole[1] - du) * Lb
                    if l1 > 0.2:
                        board(acc, q, ad2, (0, 1, 0), l1, w - 0.01, bt, rng, rag=0.1, out=nrm)
                    if l2 > 0.2:
                        board(acc, q + adir * (Lb + dz - l2), ad2, (0, 1, 0), l2, w - 0.01, bt, rng, rag=0.1, out=nrm)
                else:
                    board(acc, q, ad2, (0, 1, 0), Lb + dz, w - 0.01, bt, rng, out=nrm)
                y += w - 0.012
                gaps.append(y)
            for g in gaps[:-1]:
                if in_hole(sgn, 0.5, g):
                    continue
                w = rng.uniform(0.13, 0.22)
                dz = rng.uniform(-0.05, 0.08)
                ad2 = adir + np.array([0, rng.uniform(-0.003, 0.003), 0])
                board(acc, np.array([xe - sgn * 0.03, g + rng.uniform(-0.015, 0.015), ze]) - adir * dz + nrm * bt * 1.1, ad2, (0, 1, 0), Lb - 0.06 + dz, w, bt, rng, out=nrm)
        elif roof == 'dranka':
            # подшивка (сплошной настил) и ряды дранки внахлёст снизу вверх
            for y0_ in np.arange(ystart, yend - 0.01, 0.3):
                w = min(0.3, yend - y0_)
                if hole and sgn == hole[0] and abs(y0_ + w / 2 - hole[2]) < hole[4] * 0.8:
                    # в дыре настил сгнил: рвём доску на два куска
                    l1 = Lb * (hole[1] - hole[3] * 0.8)
                    l2 = Lb * (1 - hole[1] - hole[3] * 0.8)
                    board(acc, np.array([xe, y0_ + w / 2, ze]), adir, (0, 1, 0), l1, w - 0.01, 0.022, rng, nseg=3, rag=0.08, out=nrm)
                    board(acc, np.array([xe, y0_ + w / 2, ze]) + adir * (Lb - l2), adir, (0, 1, 0), l2, w - 0.01, 0.022, rng, nseg=3, rag=0.08, out=nrm)
                else:
                    board(acc, np.array([xe, y0_ + w / 2, ze]), adir, (0, 1, 0), Lb, w - 0.01, 0.022, rng, nseg=3, rag=0.02, out=nrm)
            ls, ex, ts = 0.5, 0.21, 0.016
            nrows = int((Lb - 0.1) / ex) + 1
            for i in range(nrows):
                s0_ = i * ex - 0.04
                l = min(ls, Lb + 0.04 - s0_)
                if l < 0.12:
                    continue
                lift = 0.022 + ts * (2.2 if i else 1.0)
                yy = ystart - 0.04 + (0.07 if i % 2 else 0.0)
                while yy < yend + 0.02:
                    w = rng.uniform(0.09, 0.17)
                    uc = (s0_ + l * 0.5) / Lb
                    if not in_hole(sgn, uc, yy + w / 2):
                        ad2 = adir - nrm * (ts * 1.6 / l) + np.array([0, rng.uniform(-0.03, 0.03), 0])
                        q = np.array([xe, yy + w / 2, ze]) + adir * (s0_ + rng.uniform(-0.015, 0.015)) + nrm * lift
                        board(acc, q, ad2, (0, 1, 0), l, w - 0.008, ts, rng, nseg=2, rag=0.025, twist=0.01, out=nrm)
                    yy += w
            # конёк: доска поверх стыка скатов
            board(acc, np.array([0, ystart - 0.05, ridge + 0.05]) - adir * 0.1 + nrm * 0.03, (0, 1, 0), adir, yend - ystart + 0.1, 0.24, 0.03, rng, nseg=6, rag=0.02, out=nrm)
        if roof in ('tes', 'dranka'):
            # причелины по краю фронтонов (у дранки — с перекрестьем над коньком)
            ext = 0.32 if ridge_cross else 0.1
            for yy in (ystart - 0.03, yend + 0.03):
                board(acc, np.array([xe, yy, ze - 0.12]), adir, np.cross(adir, (0, 1, 0)), Lb + ext, 0.24, 0.045, rng,
                      mat=W_WOOD, nseg=5, rag=0.02)
        # обломки досок в дыре
        if hole and sgn == hole[0]:
            for _ in range(rng.randint(3, 6)):
                u = hole[1] + rng.uniform(-0.8, 0.8) * hole[3]
                yy = hole[2] + rng.uniform(-0.7, 0.7) * hole[4]
                q = np.array([xe, yy, ze]) + adir * (u * Lb)
                droop = adir * math.cos(0.9) - nrm * math.sin(0.9) * rng.uniform(0.6, 1.0)
                board(acc, q, droop + np.array([0, rng.uniform(-0.4, 0.4), 0]), (0, 1, 0), rng.uniform(0.5, 1.2), rng.uniform(0.1, 0.18), 0.02, rng, nseg=2, rag=0.1, out=nrm)

    if roof == 'tes':
        ro = 0.16
        log(acc, (0, Y0 - gover - 0.15, ridge + bt * 2.2 + ro * 0.55), (0, 1, 0), Ls + 0.3, ro, ro * 0.92, rng, bow=0.0, sag=0.0)
    if roof == 'soloma':
        _thatch(acc, rng, W, eave, ystart, yend, zt, pitch, ridge)

    # дым: труба из бута / обмазанная глиной, или деревянный дымник
    if smoke in ('stone', 'clay'):
        cx, cy = chimney_xy
        stone_stack(acc, cx, cy, zt - 0.4, zroof(cx) + (ridge - zroof(cx)) + 0.75, 0.62, 0.62, rng,
                    W_STONE if smoke == 'stone' else W_CLAY)
    elif smoke == 'dymnik':
        cx, cy = 0.45 * (1 if rng.random() < 0.5 else -1), chimney_xy[1]
        zb_ = zroof(cx) - 0.2
        h = (ridge - zroof(cx)) + 0.55
        s = 0.42
        for (dx, dy, wd) in ((0, -s / 2, (1, 0, 0)), (0, s / 2, (1, 0, 0)), (-s / 2, 0, (0, 1, 0)), (s / 2, 0, (0, 1, 0))):
            board(acc, (cx + dx, cy + dy, zb_), (0, 0, 1), wd, h, s + 0.04, 0.03, rng, mat=W_WOOD, nseg=2, rag=0.01, out=(np.sign(dx), np.sign(dy), 0))
        for sx in (-1, 1):
            sl = np.array([sx * math.cos(0.6), 0, -math.sin(0.6)])
            q = np.array([cx, cy - s / 2 - 0.08, zb_ + h + 0.22]) + sl * 0.17
            board(acc, q, (0, 1, 0), sl, s + 0.16, 0.36, 0.025, rng, mat=W_ROOF, nseg=2, rag=0.01, out=(sx * math.sin(0.6), 0, math.cos(0.6)))

    # цоколь из бута
    if plinth == 'box':
        th_ = d + 0.12
        zb_ = zmin - 0.15
        for (cx, cy, sx, sy) in ((0, Y0, W + th_, th_), (0, Y1, W + th_, th_),
                                 (X0, 0, th_, D - th_), (X1, 0, th_, D - th_)):
            box(acc, (cx, cy, zb_), (sx, sy, z0 - zb_ + 0.02), rng, W_STONE)
    elif plinth:
        plinth_stones(acc, X0, X1, Y0, Y1, zmin - 0.12, z0 + 0.02, d + 0.14, rng, kind=plinth_kind)

    # брошенная: выпавшие брёвна лежат у стены
    if gap:
        xw = X1 if gap[0] == 'right' else X0
        o = 1 if gap[0] == 'right' else -1
        for i in range(rng.randint(2, 3)):
            L_ = rng.uniform(1.2, 2.0)
            ang = rng.uniform(-0.5, 0.5)
            q = np.array([xw + o * (0.6 + i * 0.32), (gap[1][0] + gap[1][1]) / 2 - L_ / 2 * math.cos(ang), zmin + 0.12 + 0.02])
            log(acc, q, (o * math.sin(ang), math.cos(ang), 0), L_, 0.12, 0.11, rng)

    # перекос: осадка угла и прогиб конька (у брошенной сильнее)
    st = settle * (3.5 if aband else 1.0)
    cxs, cys = rng.choice((-1, 1)), rng.choice((-1, 1))
    sag_r = 0.03 * (3.0 if aband else 1.0)
    lean = rng.uniform(-1, 1) * (0.006 if not aband else 0.02)

    def deform(V):
        V = V.copy()
        above = np.clip((V[:, 2] - z0) / 0.6, 0, 1)
        wx = np.clip((V[:, 0] * cxs + W / 2) / W, 0, 1)
        wy = np.clip((V[:, 1] * cys + D / 2) / D, 0, 1)
        V[:, 2] -= st * (wx * wy) ** 1.5 * above
        rf = np.clip((V[:, 2] - zt) / 0.5, 0, 1)
        yy = np.clip((V[:, 1] - ystart) / (yend - ystart), 0, 1)
        V[:, 2] -= sag_r * np.sin(np.pi * yy) * rf
        V[:, 0] += lean * np.clip(V[:, 2] - z0, 0, None)
        return V

    me = acc.mesh(name, z0, deform=deform)
    for m in MATS:
        me.materials.append(bpy.data.materials.get(m))
    ob = bpy.data.objects.get(name)
    if ob:
        ob.data = me
    else:
        ob = bpy.data.objects.new(name, me)
        _coll().objects.link(ob)
    ob.matrix_world = Matrix.Translation(Vector(loc)) @ Matrix.Rotation(rot, 4, 'Z')
    ob['srub'] = dict(seed=seed, W=W, D=D, courses=courses, roof=roof, state=state, smoke=str(smoke))
    ob['srub_moss'] = 1.0 if not aband else 2.2
    tr = random.Random(seed * 13 + 1)
    ob['srub_stone_tint'] = tr.random()          # 0 — тёплый охристый известняк, 1 — холодный серый камень
    ob['srub_stone_val'] = tr.uniform(0.8, 1.15)  # светлее / темнее
    ob['srub_plinth'] = plinth if isinstance(plinth, str) else str(locals().get('plinth_kind', plinth))
    return ob


def _thatch(acc, rng, W, eave, ystart, yend, zt, pitch, ridge):
    """Соломенная кровля: толстый неровный пласт на каждом скате, валик на коньке,
    крестовины-«кобылки» из жердей и прижимные жерди вдоль скатов."""
    g = np.random.default_rng(rng.randint(0, 10**9))
    th0 = 0.5
    for sgn in (-1, 1):
        xe = sgn * (W / 2 + eave)
        ze = zt + (W / 2 - abs(xe)) * math.tan(pitch)
        Lb = math.hypot(xe, ridge - ze) + 0.06
        adir = np.array([-xe, 0, ridge - ze]) / math.hypot(xe, ridge - ze)
        nrm = np.array([sgn * math.sin(pitch), 0, math.cos(pitch)])
        nu, nv = 34, max(60, int((yend - ystart) / 0.035))
        u = np.linspace(0, 1, nu)
        v = np.linspace(0, 1, nv)
        U, Vv = np.meshgrid(u, v, indexing='ij')
        yy = ystart - 0.02 + Vv * (yend - ystart + 0.04)
        # неровная кромка свеса
        edge = g.normal(0, 0.035, nv)
        edge = np.convolve(edge, np.ones(3) / 3, mode='same')
        s = U * Lb - (1 - U) ** 6 * edge[None, :] * 1.0
        base = np.array([xe, 0, ze])[None, None, :] + s[..., None] * adir[None, None, :]
        base[..., 1] = yy
        # толщина: к коньку тоньше, к фронтонам — скругление, бугры
        yl = Vv * (yend - ystart)
        lump = (0.04 * np.sin(yl * 2.1 + g.uniform(0, 6)) * np.sin(U * 7 + g.uniform(0, 6))
                + 0.03 * np.sin(yl * 5.3 + g.uniform(0, 6)) * (0.6 + 0.4 * np.sin(U * 3 + g.uniform(0, 6)))
                + 0.012 * np.sin(yl * 23.0 + g.uniform(0, 6) + U * 2) + 0.008 * np.sin(yl * 57.0 + g.uniform(0, 6))
                + g.normal(0, 0.006, U.shape))
        # слоистость: ступеньки по рядам укладки (каждые ~0.45 м вдоль ската)
        lay = 0.025 * ((s / 0.45) % 1.0)
        T = th0 * (1 - 0.3 * U) + lump + lay
        endf = np.clip(np.minimum(Vv, 1 - Vv) * (yend - ystart) / 0.5, 0, 1)
        T = T * (0.7 + 0.3 * np.sqrt(np.sin(endf * np.pi / 2)))
        eavef = np.clip(U * Lb / 0.3, 0, 1)
        T = T * (0.7 + 0.3 * np.sqrt(eavef))
        top = base + T[..., None] * nrm[None, None, :]
        bot = base - (1 - eavef[..., None]) * 0.05 * nrm[None, None, :]
        Vt = top.reshape(-1, 3)
        Vb = bot.reshape(-1, 3)
        idx = lambda i, j: i * nv + j
        F = []
        for i in range(nu - 1):
            for j in range(nv - 1):
                F.append((idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1)))
        UVt = np.stack([s.ravel(), yy.ravel()], 1)
        acc.add(Vt, F, W_THATCH, UVt, rng.random(), True)
        Fb = [(f[3], f[2], f[1], f[0]) for f in F]
        acc.add(Vb, Fb, W_THATCH, UVt, rng.random(), True)
        # торцы пласта: свес (видны концы соломы) и фронтоны
        def strip(A, B, along_uv):
            n = len(A)
            VV = np.concatenate([A, B])
            FF = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
            UVs = np.concatenate([np.stack([along_uv, np.zeros(n)], 1), np.stack([along_uv, np.full(n, 0.3)], 1)])
            acc.add(VV, FF, W_THATCH, UVs, rng.random(), True)
        strip(bot[0], top[0], yy[0])
        strip(top[:, 0], bot[:, 0], s[:, 0])
        strip(bot[:, -1], top[:, -1], s[:, -1])
        # прижимные жерди вдоль ската
        for uu in (0.42, 0.72):
            i = int(uu * (nu - 1))
            hmax = float(np.max((top[i] - base[i]) @ nrm))
            q = base[i, 0] + nrm * (hmax * 0.85 + 0.02)
            q[1] = ystart + 0.15
            log(acc, q, (0, 1, 0), yend - ystart - 0.3, 0.04, 0.035, rng, bow=0.03, sag=0.03, rough=0.4)
    # валик на коньке
    log(acc, (0, ystart - 0.05, ridge + 0.3), (0, 1, 0), yend - ystart + 0.1, 0.3, 0.28, rng, mat=W_THATCH, bow=0.0, sag=0.02, rough=0.5)
    # конёк-жердь и «кобылки» крест-накрест
    log(acc, (0, ystart - 0.25, ridge + 0.64), (0, 1, 0), yend - ystart + 0.5, 0.045, 0.04, rng, bow=0.04, rough=0.4)
    y = ystart + 0.35
    while y < yend - 0.3:
        for sgn in (-1, 1):
            a_ = np.array([sgn * math.cos(pitch), rng.uniform(-0.05, 0.05), math.sin(pitch)])
            q = np.array([-sgn * 1.2 * math.cos(pitch), y, ridge + 0.6 - 1.2 * math.sin(pitch)])
            log(acc, q, a_, 1.65, 0.045, 0.035, rng, bow=0.03, rough=0.4)
        y += rng.uniform(0.85, 1.05)


def _coll():
    c = bpy.data.collections.get(COLL)
    if not c:
        c = bpy.data.collections.new(COLL)
        bpy.context.scene.collection.children.link(c)
    return c


# ---------------------------------------------------------------- материалы
def _new_mat(name):
    m = bpy.data.materials.get(name)
    if m is None:
        m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt


def _wood(name, ramp, warm, tint_amt=0.35, crack_k=1.0, moss=0.0, door=False):
    m, nt = _new_mat(name)
    N, Lk = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial'); out.location = (1400, 0)
    bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (1100, 0)
    Lk.new(bs.outputs[0], out.inputs[0])
    uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'srubUV'; uvn.location = (-1400, 0)
    sep = N.new('ShaderNodeSeparateXYZ'); sep.location = (-1200, 0)
    Lk.new(uvn.outputs[0], sep.inputs[0])

    def comb(ku, kv, loc):
        mu = N.new('ShaderNodeMath'); mu.operation = 'MULTIPLY'; mu.inputs[1].default_value = ku; mu.location = (loc[0], loc[1])
        mv = N.new('ShaderNodeMath'); mv.operation = 'MULTIPLY'; mv.inputs[1].default_value = kv; mv.location = (loc[0], loc[1] - 160)
        Lk.new(sep.outputs[0], mu.inputs[0]); Lk.new(sep.outputs[1], mv.inputs[0])
        cb = N.new('ShaderNodeCombineXYZ'); cb.location = (loc[0] + 180, loc[1])
        Lk.new(mu.outputs[0], cb.inputs[0]); Lk.new(mv.outputs[0], cb.inputs[1])
        return cb
    # волокно
    cg = comb(0.18, 9.0, (-1000, 300))
    ng = N.new('ShaderNodeTexNoise'); ng.location = (-700, 300)
    ng.inputs['Scale'].default_value = 3.0; ng.inputs['Detail'].default_value = 9.0; ng.inputs['Roughness'].default_value = 0.62
    Lk.new(cg.outputs[0], ng.inputs['Vector'])
    # трещины — вытянутые ячейки
    cc = comb(0.045, 1.3, (-1000, -100))
    vo = N.new('ShaderNodeTexVoronoi'); vo.location = (-700, -100)
    vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs['Scale'].default_value = 7.0
    Lk.new(cc.outputs[0], vo.inputs['Vector'])
    cr = N.new('ShaderNodeMapRange'); cr.location = (-500, -100)
    cr.inputs[1].default_value = 0.0; cr.inputs[2].default_value = 0.010 * crack_k
    cr.inputs[3].default_value = 1.0; cr.inputs[4].default_value = 0.0
    Lk.new(vo.outputs['Distance'], cr.inputs[0])
    # крупные пятна
    nb = N.new('ShaderNodeTexNoise'); nb.location = (-700, 600)
    nb.inputs['Scale'].default_value = 0.6; nb.inputs['Detail'].default_value = 3.0
    Lk.new(cg.outputs[0], nb.inputs['Vector'])
    mixf = N.new('ShaderNodeMath'); mixf.operation = 'MULTIPLY_ADD'; mixf.location = (-450, 400)
    mixf.inputs[1].default_value = 0.6
    Lk.new(ng.outputs['Fac'], mixf.inputs[0])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.4; m2.location = (-600, 600)
    Lk.new(nb.outputs['Fac'], m2.inputs[0])
    Lk.new(m2.outputs[0], mixf.inputs[2])
    rp = N.new('ShaderNodeValToRGB'); rp.location = (-250, 400)
    el = rp.color_ramp.elements
    el[0].position, el[0].color = ramp[0]
    el[1].position, el[1].color = ramp[-1]
    for pos, col in ramp[1:-1]:
        e = el.new(pos); e.color = col
    Lk.new(mixf.outputs[0], rp.inputs[0])
    # тёплый оттенок по бревну
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'lograndom'; at.location = (-500, 700)
    oi = N.new('ShaderNodeObjectInfo'); oi.location = (-500, 900)
    ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.location = (-300, 800)
    Lk.new(at.outputs['Fac'], ad.inputs[0]); Lk.new(oi.outputs['Random'], ad.inputs[1])
    fr = N.new('ShaderNodeMath'); fr.operation = 'FRACT'; fr.location = (-150, 800)
    Lk.new(ad.outputs[0], fr.inputs[0])
    wk = N.new('ShaderNodeMath'); wk.operation = 'MULTIPLY'; wk.inputs[1].default_value = tint_amt; wk.location = (0, 800)
    Lk.new(fr.outputs[0], wk.inputs[0])
    mw = N.new('ShaderNodeMix'); mw.data_type = 'RGBA'; mw.blend_type = 'MULTIPLY'; mw.location = (100, 400)
    mw.inputs[7].default_value = warm
    Lk.new(wk.outputs[0], mw.inputs[0]); Lk.new(rp.outputs[0], mw.inputs[6])
    # трещины темнее
    mc = N.new('ShaderNodeMix'); mc.data_type = 'RGBA'; mc.location = (300, 300)
    mc.inputs[7].default_value = (0.035, 0.03, 0.025, 1)
    k = N.new('ShaderNodeMath'); k.operation = 'MULTIPLY'; k.location = (150, 100)
    Lk.new(cr.outputs[0], k.inputs[0])
    cm = N.new('ShaderNodeMapRange'); cm.location = (0, 100)
    cm.inputs[1].default_value = 0.45; cm.inputs[2].default_value = 0.6; cm.inputs[3].default_value = 0.0; cm.inputs[4].default_value = 0.7
    Lk.new(nb.outputs['Fac'], cm.inputs[0]); Lk.new(cm.outputs[0], k.inputs[1])
    Lk.new(k.outputs[0], mc.inputs[0]); Lk.new(mw.outputs[2], mc.inputs[6])
    last = mc.outputs[2]
    # низ темнее и зеленее (сырость)
    hg = N.new('ShaderNodeAttribute'); hg.attribute_name = 'hgt'; hg.location = (100, -300)
    hm = N.new('ShaderNodeMapRange'); hm.location = (300, -300)
    hm.inputs[1].default_value = 0.0; hm.inputs[2].default_value = 0.7
    hm.inputs[3].default_value = 0.55; hm.inputs[4].default_value = 0.0
    Lk.new(hg.outputs['Fac'], hm.inputs[0])
    md = N.new('ShaderNodeMix'); md.data_type = 'RGBA'; md.location = (550, 200)
    md.inputs[7].default_value = (0.07, 0.075, 0.045, 1)
    Lk.new(hm.outputs[0], md.inputs[0]); Lk.new(last, md.inputs[6])
    last = md.outputs[2]
    if moss > 0:
        gm = N.new('ShaderNodeNewGeometry'); gm.location = (100, -600)
        sz = N.new('ShaderNodeSeparateXYZ'); sz.location = (280, -600)
        Lk.new(gm.outputs['Normal'], sz.inputs[0])
        nmo = N.new('ShaderNodeTexNoise'); nmo.location = (280, -800)
        nmo.inputs['Scale'].default_value = 1.6; nmo.inputs['Detail'].default_value = 6.0
        Lk.new(gm.outputs['Position'], nmo.inputs['Vector'])
        mr = N.new('ShaderNodeMapRange'); mr.location = (480, -800)
        mr.inputs[1].default_value = 0.56; mr.inputs[2].default_value = 0.68
        Lk.new(nmo.outputs['Fac'], mr.inputs[0])
        mz = N.new('ShaderNodeMath'); mz.operation = 'MULTIPLY'; mz.location = (650, -650)
        Lk.new(sz.outputs[2], mz.inputs[0]); Lk.new(mr.outputs[0], mz.inputs[1])
        mk = N.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; mk.inputs[1].default_value = moss; mk.location = (800, -650)
        Lk.new(mz.outputs[0], mk.inputs[0])
        mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.location = (800, 100)
        mm.inputs[7].default_value = (0.09, 0.11, 0.035, 1)
        Lk.new(mk.outputs[0], mm.inputs[0]); Lk.new(last, mm.inputs[6])
        last = mm.outputs[2]
    # яркость по бревну и выгорание верха (низ бревна темнее)
    vr = N.new('ShaderNodeMapRange'); vr.location = (950, 500)
    vr.inputs[1].default_value = 0.0; vr.inputs[2].default_value = 1.0
    vr.inputs[3].default_value = 0.72; vr.inputs[4].default_value = 1.22
    Lk.new(fr.outputs[0], vr.inputs[0])
    gq = N.new('ShaderNodeNewGeometry'); gq.location = (700, 700)
    sq = N.new('ShaderNodeSeparateXYZ'); sq.location = (850, 700)
    Lk.new(gq.outputs['Normal'], sq.inputs[0])
    nz = N.new('ShaderNodeMapRange'); nz.location = (1000, 700)
    nz.inputs[1].default_value = -1.0; nz.inputs[2].default_value = 1.0
    nz.inputs[3].default_value = 0.55; nz.inputs[4].default_value = 1.15
    Lk.new(sq.outputs[2], nz.inputs[0])
    mv = N.new('ShaderNodeMath'); mv.operation = 'MULTIPLY'; mv.location = (1150, 600)
    Lk.new(vr.outputs[0], mv.inputs[0]); Lk.new(nz.outputs[0], mv.inputs[1])
    mb = N.new('ShaderNodeMix'); mb.data_type = 'RGBA'; mb.blend_type = 'MULTIPLY'; mb.location = (1150, 300)
    mb.inputs[0].default_value = 1.0
    cv = N.new('ShaderNodeCombineColor'); cv.location = (1300, 600)
    for i in range(3):
        Lk.new(mv.outputs[0], cv.inputs[i])
    Lk.new(last, mb.inputs[6]); Lk.new(cv.outputs[0], mb.inputs[7])
    last = mb.outputs[2]
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.location = (1150, 0)
    ao.inputs['Distance'].default_value = 0.12
    aom = N.new('ShaderNodeMapRange'); aom.location = (1300, -150)
    aom.inputs[1].default_value = 0.2; aom.inputs[2].default_value = 0.9
    aom.inputs[3].default_value = 0.25; aom.inputs[4].default_value = 1.0
    Lk.new(ao.outputs['AO'], aom.inputs[0])
    ma = N.new('ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MULTIPLY'; ma.location = (1350, 200)
    ma.inputs[0].default_value = 1.0
    Lk.new(last, ma.inputs[6]); Lk.new(aom.outputs[0], ma.inputs[7])
    last = ma.outputs[2]
    bs.location = (1500, 0); out.location = (1800, 0)
    Lk.new(last, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.88
    # рельеф
    bsum = N.new('ShaderNodeMath'); bsum.operation = 'MULTIPLY_ADD'; bsum.location = (700, -150)
    bsum.inputs[1].default_value = 0.35
    Lk.new(ng.outputs['Fac'], bsum.inputs[0])
    inv = N.new('ShaderNodeMath'); inv.operation = 'MULTIPLY'; inv.inputs[1].default_value = -1.0; inv.location = (550, -150)
    Lk.new(cr.outputs[0], inv.inputs[0])
    Lk.new(inv.outputs[0], bsum.inputs[2])
    bp = N.new('ShaderNodeBump'); bp.location = (900, -200)
    bp.inputs['Strength'].default_value = 0.9
    bp.inputs['Distance'].default_value = 0.02
    tcx = N.new('ShaderNodeTexCoord'); tcx.location = (300, -500)
    nr = N.new('ShaderNodeTexNoise'); nr.location = (500, -500)
    nr.inputs['Scale'].default_value = 7.0; nr.inputs['Detail'].default_value = 12.0; nr.inputs['Roughness'].default_value = 0.7
    Lk.new(tcx.outputs['Object'], nr.inputs['Vector'])
    b2 = N.new('ShaderNodeMath'); b2.operation = 'MULTIPLY_ADD'; b2.location = (750, -400)
    b2.inputs[1].default_value = 0.6
    Lk.new(nr.outputs['Fac'], b2.inputs[0]); Lk.new(bsum.outputs[0], b2.inputs[2])
    ca = comb(0.8, 2.2, (300, -800))
    vx = N.new('ShaderNodeTexVoronoi'); vx.location = (550, -800)
    vx.inputs['Scale'].default_value = 3.0
    Lk.new(ca.outputs[0], vx.inputs['Vector'])
    b3 = N.new('ShaderNodeMath'); b3.operation = 'MULTIPLY_ADD'; b3.location = (800, -650)
    b3.inputs[1].default_value = 0.45
    Lk.new(vx.outputs['Distance'], b3.inputs[0]); Lk.new(b2.outputs[0], b3.inputs[2])
    Lk.new(b3.outputs[0], bp.inputs['Height'])
    Lk.new(bp.outputs[0], bs.inputs['Normal'])
    return m


def _end_mat():
    m, nt = _new_mat('srub_end')
    N, Lk = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial'); out.location = (1000, 0)
    bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (750, 0)
    Lk.new(bs.outputs[0], out.inputs[0])
    uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = 'srubUV'; uvn.location = (-800, 0)
    wv = N.new('ShaderNodeTexWave'); wv.location = (-500, 100)
    wv.wave_type = 'RINGS'; wv.inputs['Scale'].default_value = 38.0
    wv.inputs['Distortion'].default_value = 2.5; wv.inputs['Detail'].default_value = 3.0
    Lk.new(uvn.outputs[0], wv.inputs['Vector'])
    ns = N.new('ShaderNodeTexNoise'); ns.location = (-500, -200)
    ns.inputs['Scale'].default_value = 14.0; ns.inputs['Detail'].default_value = 6.0
    Lk.new(uvn.outputs[0], ns.inputs['Vector'])
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.location = (-250, 0)
    mx.inputs[1].default_value = 0.35
    Lk.new(wv.outputs['Fac'], mx.inputs[0]); Lk.new(ns.outputs['Fac'], mx.inputs[2])
    rp = N.new('ShaderNodeValToRGB'); rp.location = (0, 0)
    el = rp.color_ramp.elements
    el[0].position, el[0].color = 0.25, (0.12, 0.10, 0.08, 1)
    el[1].position, el[1].color = 0.95, (0.36, 0.30, 0.22, 1)
    Lk.new(mx.outputs[0], rp.inputs[0])
    Lk.new(rp.outputs[0], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.92
    bp = N.new('ShaderNodeBump'); bp.location = (500, -250)
    bp.inputs['Strength'].default_value = 0.4; bp.inputs['Distance'].default_value = 0.006
    Lk.new(ns.outputs['Fac'], bp.inputs['Height'])
    Lk.new(bp.outputs[0], bs.inputs['Normal'])
    return m


def _stone_mat():
    """Бут цоколя и трубы: копия кладки хозпостройки (masonry_3), если она есть, иначе простой камень."""
    src = bpy.data.materials.get('masonry_3')
    old = bpy.data.materials.get('srub_stone')
    if src:
        m = src.copy()
        if old:
            old.user_remap(m)
            bpy.data.materials.remove(old)
        m.name = 'srub_stone'
        return m
    return _simple('srub_stone', [(0.3, (0.22, 0.20, 0.17, 1)), (0.7, (0.42, 0.39, 0.33, 1))], 'projUV', 6.0, 0.9, bump=0.6)


def _simple(name, ramp, uvname, scale, rough, bump=0.3, stretch=(1, 1), moss=0.0, detail=8.0):
    """Простой материал: шум по развёртке → цвет; рельеф; мох сверху по свойству объекта srub_moss."""
    m, nt = _new_mat(name)
    N, Lk = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial'); out.location = (1200, 0)
    bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (900, 0)
    Lk.new(bs.outputs[0], out.inputs[0])
    uvn = N.new('ShaderNodeUVMap'); uvn.uv_map = uvname; uvn.location = (-900, 0)
    mp = N.new('ShaderNodeMapping'); mp.location = (-700, 0)
    mp.inputs['Scale'].default_value = (stretch[0], stretch[1], 1)
    Lk.new(uvn.outputs[0], mp.inputs['Vector'])
    ns = N.new('ShaderNodeTexNoise'); ns.location = (-450, 100)
    ns.inputs['Scale'].default_value = scale; ns.inputs['Detail'].default_value = detail; ns.inputs['Roughness'].default_value = 0.65
    Lk.new(mp.outputs[0], ns.inputs['Vector'])
    rp = N.new('ShaderNodeValToRGB'); rp.location = (-200, 100)
    el = rp.color_ramp.elements
    el[0].position, el[0].color = ramp[0]
    el[1].position, el[1].color = ramp[-1]
    for pos, col in ramp[1:-1]:
        e = el.new(pos); e.color = col
    Lk.new(ns.outputs['Fac'], rp.inputs[0])
    last = rp.outputs[0]
    if moss > 0:
        gm = N.new('ShaderNodeNewGeometry'); gm.location = (-200, -300)
        sz = N.new('ShaderNodeSeparateXYZ'); sz.location = (0, -300)
        Lk.new(gm.outputs['Normal'], sz.inputs[0])
        nm = N.new('ShaderNodeTexNoise'); nm.location = (0, -500)
        nm.inputs['Scale'].default_value = 1.3; nm.inputs['Detail'].default_value = 6.0
        Lk.new(gm.outputs['Position'], nm.inputs['Vector'])
        oa = N.new('ShaderNodeAttribute'); oa.attribute_type = 'OBJECT'; oa.attribute_name = 'srub_moss'; oa.location = (0, -700)
        lo = N.new('ShaderNodeMath'); lo.operation = 'MULTIPLY_ADD'; lo.location = (200, -700)
        lo.inputs[1].default_value = -0.08; lo.inputs[2].default_value = 0.66
        Lk.new(oa.outputs['Fac'], lo.inputs[0])
        mr = N.new('ShaderNodeMapRange'); mr.location = (350, -500)
        Lk.new(nm.outputs['Fac'], mr.inputs[0]); Lk.new(lo.outputs[0], mr.inputs[1])
        ad = N.new('ShaderNodeMath'); ad.operation = 'ADD'; ad.inputs[1].default_value = 0.1; ad.location = (350, -700)
        Lk.new(lo.outputs[0], ad.inputs[0]); Lk.new(ad.outputs[0], mr.inputs[2])
        mz = N.new('ShaderNodeMath'); mz.operation = 'MULTIPLY'; mz.location = (550, -400)
        Lk.new(sz.outputs[2], mz.inputs[0]); Lk.new(mr.outputs[0], mz.inputs[1])
        mk = N.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; mk.inputs[1].default_value = moss; mk.location = (700, -400)
        mk.use_clamp = True
        Lk.new(mz.outputs[0], mk.inputs[0])
        mm = N.new('ShaderNodeMix'); mm.data_type = 'RGBA'; mm.location = (700, 100)
        mm.inputs[7].default_value = (0.10, 0.12, 0.04, 1)
        Lk.new(mk.outputs[0], mm.inputs[0]); Lk.new(last, mm.inputs[6])
        last = mm.outputs[2]
    Lk.new(last, bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = rough
    if bump:
        bp = N.new('ShaderNodeBump'); bp.location = (650, -150)
        bp.inputs['Strength'].default_value = bump; bp.inputs['Distance'].default_value = 0.01
        Lk.new(ns.outputs['Fac'], bp.inputs['Height'])
        Lk.new(bp.outputs[0], bs.inputs['Normal'])
    return m


def _thatch_mat():
    """Солома: волокно вдоль ската (u развёртки — вдоль ската, м), серо-бурая старая с более светлыми прядями, мох."""
    m = _simple('srub_thatch', [(0.1, (0.035, 0.03, 0.02, 1)), (0.4, (0.13, 0.11, 0.075, 1)),
                                (0.65, (0.24, 0.20, 0.13, 1)), (0.9, (0.36, 0.30, 0.19, 1))],
                'srubUV', 1.0, 0.97, bump=1.0, stretch=(2.0, 90.0), moss=1.4, detail=12.0)
    N, Lk = m.node_tree.nodes, m.node_tree.links
    bp = [n for n in N if n.type == 'BUMP'][0]
    bp.inputs['Distance'].default_value = 0.03
    # пучки: второй шум крупнее, тоже вытянут вдоль ската, затемняет промежутки между пучками
    mp2 = N.new('ShaderNodeMapping'); mp2.inputs['Scale'].default_value = (0.8, 9.0, 1)
    Lk.new(N['UV Map'].outputs[0], mp2.inputs['Vector'])
    n2 = N.new('ShaderNodeTexNoise'); n2.inputs['Scale'].default_value = 1.0; n2.inputs['Detail'].default_value = 4.0
    Lk.new(mp2.outputs[0], n2.inputs['Vector'])
    mr = N.new('ShaderNodeMapRange'); mr.inputs[1].default_value = 0.3; mr.inputs[2].default_value = 0.7
    mr.inputs[3].default_value = 0.55; mr.inputs[4].default_value = 1.15
    Lk.new(n2.outputs['Fac'], mr.inputs[0])
    bs = N['Principled BSDF']
    src = bs.inputs['Base Color'].links[0].from_socket
    mx = N.new('ShaderNodeMix'); mx.data_type = 'RGBA'; mx.blend_type = 'MULTIPLY'; mx.inputs[0].default_value = 1.0
    cc = N.new('ShaderNodeCombineColor')
    for i in range(3):
        Lk.new(mr.outputs[0], cc.inputs[i])
    Lk.new(src, mx.inputs[6]); Lk.new(cc.outputs[0], mx.inputs[7])
    Lk.new(mx.outputs[2], bs.inputs['Base Color'])
    return m


def _boulder_mat():
    """Бутовый камень (известняк, серо-охристый): тон по камню (атрибут lograndom), мелкий шум, затенение в стыках,
    лишайник пятнами, мох и сырость внизу."""
    m, nt = _new_mat('srub_boulder')
    N, Lk = nt.nodes, nt.links
    out = N.new('ShaderNodeOutputMaterial'); out.location = (1400, 0)
    bs = N.new('ShaderNodeBsdfPrincipled'); bs.location = (1150, 0)
    Lk.new(bs.outputs[0], out.inputs[0])
    tc = N.new('ShaderNodeTexCoord'); tc.location = (-900, 0)
    n1 = N.new('ShaderNodeTexNoise'); n1.location = (-650, 150)
    n1.inputs['Scale'].default_value = 9.0; n1.inputs['Detail'].default_value = 10.0; n1.inputs['Roughness'].default_value = 0.6
    Lk.new(tc.outputs['Object'], n1.inputs['Vector'])
    at = N.new('ShaderNodeAttribute'); at.attribute_name = 'lograndom'; at.location = (-650, 400)
    mx = N.new('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.location = (-400, 250)
    mx.inputs[1].default_value = 0.55
    Lk.new(n1.outputs['Fac'], mx.inputs[0])
    m2 = N.new('ShaderNodeMath'); m2.operation = 'MULTIPLY'; m2.inputs[1].default_value = 0.45; m2.location = (-450, 400)
    Lk.new(at.outputs['Fac'], m2.inputs[0]); Lk.new(m2.outputs[0], mx.inputs[2])
    rp = N.new('ShaderNodeValToRGB'); rp.location = (-200, 250)
    el = rp.color_ramp.elements
    el[0].position, el[0].color = 0.15, (0.07, 0.065, 0.055, 1)
    el[1].position, el[1].color = 0.9, (0.33, 0.30, 0.25, 1)
    e = el.new(0.5); e.color = (0.19, 0.175, 0.15, 1)
    Lk.new(mx.outputs[0], rp.inputs[0])
    # оттенок камня у каждого дома свой: свойства объекта srub_stone_tint (насыщенность) и srub_stone_val (яркость)
    ot = N.new('ShaderNodeAttribute'); ot.attribute_type = 'OBJECT'; ot.attribute_name = 'srub_stone_tint'; ot.location = (-200, 550)
    ov = N.new('ShaderNodeAttribute'); ov.attribute_type = 'OBJECT'; ov.attribute_name = 'srub_stone_val'; ov.location = (-200, 700)
    sat = N.new('ShaderNodeMapRange'); sat.location = (0, 550)
    sat.inputs[3].default_value = 1.25; sat.inputs[4].default_value = 0.35
    Lk.new(ot.outputs['Fac'], sat.inputs[0])
    hsv = N.new('ShaderNodeHueSaturation'); hsv.location = (0, 300)
    Lk.new(sat.outputs[0], hsv.inputs['Saturation'])
    vv = N.new('ShaderNodeMath'); vv.operation = 'MAXIMUM'; vv.inputs[1].default_value = 0.0; vv.location = (0, 700)
    Lk.new(ov.outputs['Fac'], vv.inputs[0])
    vz = N.new('ShaderNodeMath'); vz.operation = 'COMPARE'; vz.inputs[1].default_value = 0.0; vz.inputs[2].default_value = 0.0001; vz.location = (150, 750)
    Lk.new(ov.outputs['Fac'], vz.inputs[0])
    va = N.new('ShaderNodeMath'); va.operation = 'ADD'; va.location = (300, 700)
    Lk.new(vv.outputs[0], va.inputs[0]); Lk.new(vz.outputs[0], va.inputs[1])
    Lk.new(va.outputs[0], hsv.inputs['Value'])
    Lk.new(rp.outputs[0], hsv.inputs['Color'])
    # лишайник
    n2 = N.new('ShaderNodeTexNoise'); n2.location = (-650, -200)
    n2.inputs['Scale'].default_value = 4.0; n2.inputs['Detail'].default_value = 8.0
    Lk.new(tc.outputs['Object'], n2.inputs['Vector'])
    lr = N.new('ShaderNodeMapRange'); lr.location = (-400, -200)
    lr.inputs[1].default_value = 0.62; lr.inputs[2].default_value = 0.68
    Lk.new(n2.outputs['Fac'], lr.inputs[0])
    ml = N.new('ShaderNodeMix'); ml.data_type = 'RGBA'; ml.location = (100, 200)
    ml.inputs[7].default_value = (0.26, 0.25, 0.15, 1)
    Lk.new(lr.outputs[0], ml.inputs[0]); Lk.new(hsv.outputs[0], ml.inputs[6])
    # стыки и сырость снизу — затенение
    ao = N.new('ShaderNodeAmbientOcclusion'); ao.location = (100, -150)
    ao.inputs['Distance'].default_value = 0.08
    am = N.new('ShaderNodeMapRange'); am.location = (300, -150)
    am.inputs[1].default_value = 0.2; am.inputs[2].default_value = 0.85
    am.inputs[3].default_value = 0.3; am.inputs[4].default_value = 1.0
    Lk.new(ao.outputs['AO'], am.inputs[0])
    ma = N.new('ShaderNodeMix'); ma.data_type = 'RGBA'; ma.blend_type = 'MULTIPLY'; ma.location = (500, 150)
    ma.inputs[0].default_value = 1.0
    cc = N.new('ShaderNodeCombineColor'); cc.location = (450, -150)
    for i in range(3):
        Lk.new(am.outputs[0], cc.inputs[i])
    Lk.new(ml.outputs[2], ma.inputs[6]); Lk.new(cc.outputs[0], ma.inputs[7])
    hg = N.new('ShaderNodeAttribute'); hg.attribute_name = 'hgt'; hg.location = (500, -350)
    hm = N.new('ShaderNodeMapRange'); hm.location = (700, -350)
    hm.inputs[1].default_value = -0.4; hm.inputs[2].default_value = -0.05
    hm.inputs[3].default_value = 0.6; hm.inputs[4].default_value = 0.0
    Lk.new(hg.outputs['Fac'], hm.inputs[0])
    md = N.new('ShaderNodeMix'); md.data_type = 'RGBA'; md.location = (850, 150)
    md.inputs[7].default_value = (0.08, 0.09, 0.05, 1)
    Lk.new(hm.outputs[0], md.inputs[0]); Lk.new(ma.outputs[2], md.inputs[6])
    Lk.new(md.outputs[2], bs.inputs['Base Color'])
    bs.inputs['Roughness'].default_value = 0.9
    bp = N.new('ShaderNodeBump'); bp.location = (850, -250)
    bp.inputs['Strength'].default_value = 1.0; bp.inputs['Distance'].default_value = 0.02
    vo = N.new('ShaderNodeTexVoronoi'); vo.inputs['Scale'].default_value = 14.0
    Lk.new(tc.outputs['Object'], vo.inputs['Vector'])
    bh = N.new('ShaderNodeMath'); bh.operation = 'MULTIPLY_ADD'; bh.inputs[1].default_value = 0.6
    Lk.new(vo.outputs['Distance'], bh.inputs[0]); Lk.new(n1.outputs['Fac'], bh.inputs[2])
    Lk.new(bh.outputs[0], bp.inputs['Height'])
    Lk.new(bp.outputs[0], bs.inputs['Normal'])
    return m


def materials():
    _wood('srub_wood', [(0.05, (0.06, 0.05, 0.04, 1)), (0.4, (0.17, 0.145, 0.12, 1)), (0.72, (0.27, 0.25, 0.22, 1)), (1.0, (0.35, 0.33, 0.30, 1))],
          (0.86, 0.66, 0.44, 1), tint_amt=0.55)
    _wood('srub_roof', [(0.05, (0.035, 0.033, 0.028, 1)), (0.5, (0.12, 0.115, 0.10, 1)), (1.0, (0.24, 0.23, 0.21, 1))],
          (0.8, 0.72, 0.6, 1), tint_amt=0.3, crack_k=1.3, moss=0.85)
    _wood('srub_door', [(0.05, (0.06, 0.045, 0.03, 1)), (0.6, (0.20, 0.15, 0.10, 1)), (1.0, (0.30, 0.24, 0.17, 1))],
          (0.85, 0.7, 0.5, 1), tint_amt=0.3)
    _end_mat()
    _stone_mat()
    _thatch_mat()
    _simple('srub_caulk', [(0.3, (0.05, 0.05, 0.03, 1)), (0.6, (0.12, 0.11, 0.06, 1)), (0.85, (0.16, 0.17, 0.07, 1))],
            'srubUV', 25.0, 1.0, bump=0.8, stretch=(1, 3))
    m = _simple('srub_membrane', [(0.2, (0.06, 0.04, 0.015, 1)), (0.8, (0.14, 0.10, 0.04, 1))], 'srubUV', 30.0, 0.45, bump=0.2)
    bs = m.node_tree.nodes['Principled BSDF']
    bs.inputs['Transmission Weight'].default_value = 0.12
    m = _simple('srub_iron', [(0.3, (0.025, 0.022, 0.02, 1)), (0.7, (0.09, 0.05, 0.03, 1))], 'projUV', 40.0, 0.75, bump=0.4)
    m.node_tree.nodes['Principled BSDF'].inputs['Metallic'].default_value = 0.6
    _simple('srub_clay', [(0.2, (0.28, 0.25, 0.20, 1)), (0.6, (0.45, 0.41, 0.34, 1)), (0.9, (0.55, 0.51, 0.44, 1))],
            'projUV', 3.0, 0.95, bump=0.5)
    _boulder_mat()
    _simple('srub_mortar', [(0.25, (0.10, 0.095, 0.082, 1)), (0.7, (0.20, 0.19, 0.165, 1)), (0.95, (0.26, 0.25, 0.22, 1))], 'projUV', 8.0, 0.95, bump=0.5)
    if not bpy.data.materials.get('window_dark'):
        m, nt = _new_mat('window_dark')
        bs = nt.nodes.new('ShaderNodeBsdfPrincipled')
        bs.inputs['Base Color'].default_value = (0.01, 0.009, 0.008, 1)
        bs.inputs['Roughness'].default_value = 0.9
        o = nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(bs.outputs[0], o.inputs[0])








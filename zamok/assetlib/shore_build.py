# shore_build.py — берег и вода вблизи (06.12.2026, задача 4 растительности по зонам)
#   nuphar() — кубышка жёлтая: пятна плавающих листьев vp_nuphar (своё, скриптом)
#   props()  — камни и плавник Poly Haven (CC0, 2k): vp_rocks (rock_moss_set_01 ×6, rock_moss_set_02 ×7),
#              vp_driftwood (dead_tree_trunk_02 LOD0, dry_branches_medium_01 ×3). Источник — Assets\downloads\polyhaven\<id>_2k.blend,
#              текстуры — Assets\textures\flora\<id>\ (пути в библиотеке относительные). Повторный вызов не дублирует.
#   Полоса намокания и тины на камнях и плавнике (_wet): по атрибутам экземпляра (Instancer) wl — уровень воды над низом
#   экземпляра (м), wet_on — 1 включает. Без атрибутов (поставили руками) — сухие, как в Poly Haven.
# Шаги flora_build: 'nuphar', 'shore_props'.
import bpy, os, sys, math, numpy as np
from mathutils import Matrix, Vector

BUILD = r'C:\Seneshal\Assets\build'
if BUILD not in sys.path:
    sys.path.insert(0, BUILD)
import tree_lib as TL

DL = r'C:\Seneshal\Assets\downloads\polyhaven'
TEX = r'C:\Seneshal\Assets\textures\flora'

# ---------------- кубышка ----------------
NUPHAR_MATS = {
    'nuphar_leaf': dict(stops=((0.0, (0.03, 0.065, 0.02)), (0.62, (0.06, 0.10, 0.03)), (0.8, (0.17, 0.17, 0.045)),
                               (0.92, (0.25, 0.19, 0.05)), (1.0, (0.13, 0.075, 0.03))), vt_k=0.0, r_k=1.0, obj_k=0.15, transl=0.08, rough=0.5),
    'nuphar_fl': dict(stops=((0.0, (0.80, 0.58, 0.03)), (0.45, (0.62, 0.48, 0.05)), (0.6, (0.13, 0.17, 0.04)), (1.0, (0.10, 0.12, 0.035))),
                      vt_k=0.0, r_k=1.0, obj_k=0.0, transl=0.1, rough=0.4),
}
# пятно: радиус R (м), листьев n, длина листа L (м), ширина/длина asp, загиб края up (доля L), цветов fl, коробочек pod
NUPHAR = dict(seeds=(61, 62, 63, 64, 65), R=(0.8, 2.3), n=(14, 55), L=(0.22, 0.38), asp=(0.68, 0.8), up=0.07,
              yellow=0.18, emerge=0.07, fl=(0, 2), pod=(1, 4))


def _leaf(acc, cx, cy, ang, L, W, z0, rnd, lift=0.0, tilt=0.0, up=0.07, nseg=26):
    """лист кубышки: овал L x W, глубокая выемка у основания до точки черешка (на 0.36 L от края), край чуть загнут вверх"""
    a, b = L / 2, W / 2; dl = math.radians(14)
    th = np.linspace(math.pi + dl, 3 * math.pi - dl, nseg)
    xs = np.append(a * np.cos(th), -a + 0.36 * L); ys = np.append(b * np.sin(th), 0.0)
    rho = np.sqrt((xs / a) ** 2 + (ys / b) ** 2)
    zs = up * L * np.clip(rho, 0, 1) ** 6
    xs = np.append(xs, 0.08 * L); ys = np.append(ys, 0.0); zs = np.append(zs, 0.0)   # центр веера
    V = np.stack([xs, ys, zs], 1); m = len(V) - 1; c = m
    if tilt:   # приподнятый, полусложенный лист
        ca, sa = math.cos(tilt), math.sin(tilt)
        V = V @ np.array([[1, 0, 0], [0, ca, sa], [0, -sa, ca]])
    ca, sa = math.cos(ang), math.sin(ang)
    V = V @ np.array([[ca, sa, 0], [-sa, ca, 0], [0, 0, 1]])
    V = V + np.array([cx, cy, z0 + lift])
    F = np.array([[c, i, (i + 1) % m] for i in range(m)])
    uv = np.stack([xs / L + 0.5, ys / L + 0.5], 1)
    acc.add(V, F, 0, uv[F], rnd)


def nuphar_patch(seed, name, mats):
    P = NUPHAR; rng = np.random.default_rng(seed); acc = TL.Acc()
    R = rng.uniform(*P['R']); n = int(rng.integers(*P['n'])); ax = rng.uniform(0.55, 1.0); rot = rng.uniform(0, 2 * np.pi)
    pts = []; tries = 0
    while len(pts) < n and tries < n * 80:
        tries += 1
        r = R * math.sqrt(rng.random()) ** 0.8; a = rng.uniform(0, 2 * np.pi)
        x, y = r * math.cos(a), r * math.sin(a) * ax
        x, y = x * math.cos(rot) - y * math.sin(rot), x * math.sin(rot) + y * math.cos(rot)
        L = rng.uniform(*P['L']) * (1 - 0.25 * r / R)
        if any((x - q[0]) ** 2 + (y - q[1]) ** 2 < (0.42 * (L + q[2])) ** 2 for q in pts):
            continue
        pts.append((x, y, L))
    for k, (x, y, L) in enumerate(pts):
        W = L * rng.uniform(*P['asp']); g = rng.random() ** 1.3 * 0.75
        if rng.random() < P['yellow']: g = rng.uniform(0.8, 1.0)          # желтеющие и бурые листья
        lift = tilt = 0.0
        if rng.random() < P['emerge']: lift = rng.uniform(0.04, 0.18); tilt = rng.uniform(0.4, 1.1) * (1 if rng.random() < 0.5 else -1)
        _leaf(acc, x, y, rng.uniform(0, 2 * np.pi), L, W, 0.002 + 0.0012 * (k % 4), g, lift, tilt, P['up'])
    for kind, nn in (('fl', P['fl']), ('pod', P['pod'])):
        for q in range(int(rng.integers(nn[0], nn[1] + 1))):
            r = R * 0.8 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
            base = np.array([r * math.cos(a), r * math.sin(a) * ax, -0.05]); h = rng.uniform(0.05, 0.14)
            d = TL._n(TL.Z + rng.normal(size=3) * 0.15); top = base + d * (h + 0.05)
            TL.tube(acc, np.stack([base, (base + top) / 2, top]), np.array([0.005, 0.005, 0.0045]), 5, 1, 0.8)
            t = np.linspace(0, 1, 6)
            if kind == 'fl':   # жёлтая чашечка (отцветает)
                prof = 0.012 + 0.016 * np.sin(np.pi * 0.5 * t) ** 0.7; L1 = 0.035; rr = rng.uniform(0.0, 0.3)
            else:              # зелёная коробочка-кувшинчик
                prof = 0.006 + 0.011 * np.sin(np.pi * t) ** 0.6; L1 = 0.05; rr = rng.uniform(0.75, 0.9)
            TL.tube(acc, top + d[None, :] * (t[:, None] * L1), prof, 10, 1, rr)
    return acc.build(name, mats)


def nuphar():
    TL._flora_guard()
    M = {k: TL.plantmat(k, **v) for k, v in NUPHAR_MATS.items()}
    # 06.12: блик слабее — под углом листья ловили небо и белели «конфетти» (plantmat ставит Specular 0.35)
    bs = next(n for n in M['nuphar_leaf'].node_tree.nodes if n.bl_idname == 'ShaderNodeBsdfPrincipled'); bs.inputs['Specular IOR Level'].default_value = 0.18
    c = TL._coll('vp_nuphar'); out = {}
    for q, sd in enumerate(NUPHAR['seeds']):
        nm = 'nuphar_%d' % q
        ob = nuphar_patch(sd, nm, [M['nuphar_leaf'], M['nuphar_fl']])
        if ob.name not in c.objects: c.objects.link(ob)
        out[nm] = (len(ob.data.polygons), [round(v, 2) for v in ob.dimensions])
    return out


# ---------------- камни и плавник Poly Haven ----------------
PH = {'vp_rocks': ('rock_moss_set_01', 'rock_moss_set_02'), 'vp_driftwood': ('dead_tree_trunk_02', 'dry_branches_medium_01')}
SKIP = ('_LOD1', '_LOD2', '_LOD3')
# полоса у воды: мокрое темнее (wet_k) и глаже (wet_r) до h_wet над водой; тина (tina) до h_tina под водой и чуть выше; под водой - матовое
WET = dict(wet_k=0.5, wet_r=0.22, h_wet=0.2, tina=(0.07, 0.08, 0.03), tina_k=0.7, h_tina=0.3, under_r=0.9)


def _wet(m):
    nt = m.node_tree; N = nt.nodes; Lk = nt.links.new
    if N.get('wet_band'):
        return False
    bs = next(n for n in N if n.bl_idname == 'ShaderNodeBsdfPrincipled')
    def sock(x, i, v):
        if isinstance(v, (int, float, tuple)): x.inputs[i].default_value = v
        else: Lk(v, x.inputs[i])
    def op(o, a, b=0.0, clamp=False):
        x = N.new('ShaderNodeMath'); x.operation = o; x.use_clamp = clamp; sock(x, 0, a); sock(x, 1, b); return x.outputs[0]
    def mr(v, a, b, c=0.0, d=1.0):
        x = N.new('ShaderNodeMapRange'); x.interpolation_type = 'SMOOTHSTEP'; x.clamp = True
        sock(x, 0, v); sock(x, 1, a); sock(x, 2, b); sock(x, 3, c); sock(x, 4, d); return x.outputs[0]
    def mixc(f, a, b, blend='MIX'):
        x = N.new('ShaderNodeMix'); x.data_type = 'RGBA'; x.blend_type = blend; sock(x, 0, f); sock(x, 6, a); sock(x, 7, b); return x.outputs[2]
    def mixf(f, a, b):
        x = N.new('ShaderNodeMix'); x.data_type = 'FLOAT'; sock(x, 0, f); sock(x, 2, a); sock(x, 3, b); return x.outputs[0]
    def attr(nm):
        x = N.new('ShaderNodeAttribute'); x.attribute_type = 'INSTANCER'; x.attribute_name = nm; return x.outputs['Fac']
    geo = N.new('ShaderNodeNewGeometry'); oi = N.new('ShaderNodeObjectInfo')
    sp = N.new('ShaderNodeSeparateXYZ'); Lk(geo.outputs['Position'], sp.inputs[0])
    so = N.new('ShaderNodeSeparateXYZ'); Lk(oi.outputs['Location'], so.inputs[0])
    nz = N.new('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 3.0
    Lk(geo.outputs['Position'], nz.inputs['Vector'])
    nz2 = N.new('ShaderNodeTexNoise'); nz2.inputs['Scale'].default_value = 9.0; nz2.inputs['Detail'].default_value = 2.0
    Lk(geo.outputs['Position'], nz2.inputs['Vector'])
    on = attr('wet_on')
    d = op('SUBTRACT', op('SUBTRACT', sp.outputs['Z'], so.outputs['Z']), attr('wl'))          # высота над водой
    dn = op('ADD', d, op('MULTIPLY', op('SUBTRACT', nz.outputs['Fac'], 0.5), 0.14))
    wet = op('MULTIPLY', mr(dn, -0.02, WET['h_wet'], 1.0, 0.0), on)
    tina = op('MULTIPLY', op('MULTIPLY', mr(dn, -WET['h_tina'], 0.04, 1.0, 0.0), on), mr(nz2.outputs['Fac'], 0.38, 0.62))
    under = op('MULTIPLY', mr(d, -0.02, -0.12), on)
    col = bs.inputs['Base Color'].links[0].from_socket if bs.inputs['Base Color'].links else tuple(bs.inputs['Base Color'].default_value)
    c = mixc(op('MULTIPLY', wet, WET['wet_k']), col, (0.5, 0.5, 0.5, 1.0), 'MULTIPLY')
    c = mixc(op('MULTIPLY', tina, WET['tina_k']), c, (*WET['tina'], 1.0))
    Lk(c, bs.inputs['Base Color'])
    rg = bs.inputs['Roughness'].links[0].from_socket if bs.inputs['Roughness'].links else bs.inputs['Roughness'].default_value
    r = mixf(op('MULTIPLY', wet, op('SUBTRACT', 1.0, under)), rg, WET['wet_r'])
    r = mixf(under, r, WET['under_r'])
    Lk(r, bs.inputs['Roughness'])
    sl = bs.inputs.get('Specular IOR Level')
    if sl is not None and not sl.links:
        Lk(op('MULTIPLY', op('SUBTRACT', 1.0, under), sl.default_value), sl)
    fr = N.new('NodeFrame'); fr.name = 'wet_band'; fr.label = 'wet_band (shore_build, задача 4)'
    return True


def props():
    TL._flora_guard()
    lib_dir = os.path.dirname(bpy.data.filepath); out = {}
    ids = [a for v in PH.values() for a in v]
    for cn, lst in PH.items():
        c = TL._coll(cn)
        for aid in lst:
            path = os.path.join(DL, aid + '_2k.blend')
            with bpy.data.libraries.load(path) as (src, dst):
                dst.objects = [nm for nm in src.objects if not nm.endswith(SKIP) and bpy.data.objects.get(nm) is None]
            for o in dst.objects:
                if o is None: continue
                me = o.data
                me.transform(o.matrix_basis); o.matrix_basis = Matrix.Identity(4)
                co = np.empty(len(me.vertices) * 3); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3)
                off = Vector(((co[:, 0].min() + co[:, 0].max()) / 2, (co[:, 1].min() + co[:, 1].max()) / 2, co[:, 2].min()))
                me.transform(Matrix.Translation(-off)); me.update()
                if o.name not in c.objects: c.objects.link(o)
            for o in c.objects:
                out[o.name] = (len(o.data.polygons), [round(v, 2) for v in o.dimensions])
    # текстуры -> Assets\textures\flora\<id>\, пути относительно файла библиотеки
    fixed = 0
    for img in bpy.data.images:
        base = os.path.basename(bpy.path.abspath(img.filepath))
        for aid in ids:
            if base.startswith(aid + '_'):
                newp = os.path.join(TEX, aid, base)
                if os.path.exists(newp):
                    img.filepath = bpy.path.relpath(newp, start=lib_dir); img.reload(); fixed += 1
    wet = [m.name for m in bpy.data.materials if m.name in ids and m.use_nodes and _wet(m)]
    out['_images'] = fixed; out['_wet'] = wet
    return out

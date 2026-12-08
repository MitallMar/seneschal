# edge_build.py — мелочи у стен и дорог (задача 7, 06.12.2026) для библиотеки растительности.
# ГЛАВНАЯ КОПИЯ — этот файл (C:\Seneshal\Assets\build). Запуск — через flora_build.py: шаги 'edge_plants', 'edge_patches', 'hay'.
# Решения пользователя (06.12 ~18:30): у стен — бурьян у углов и выходов (крапива и лопух по пояс); обочины — подорожник и спорыш;
# стога на жерди на покосе, 3–6 шт., один-два потемневшие.
#   vp_e_plants   — свои виды: крапива (e_nettle_*) ×3, спорыш (e_knot_*) ×3
#   vp_e_nettle   — куртины крапивы 1.4–3.4 м: крапива гнездом, по краю лопух (репейник flower_build), сухие стебли, мелкая крапива
#   vp_e_wayside  — притоптанный ковёр обочин 0.9–1.8 м: подорожник (herb_build, приплюснут), спорыш, клевер, мелкая трава Poly Haven
#   vp_e_wayplants — то же мелкими гнёздами 0.25–0.5 м — для полосы между колеями (рассев по полотну дороги)
#   vp_e_hay      — стога на жерди (e_hay_*): стог вокруг шеста на подстилке из жердей, сверху пригнёт из двух пар жердей; e_hay_3 — старый
import bpy, math
import numpy as np

Z = np.array([0.0, 0.0, 1.0])


def _tl():
    import tree_lib
    return tree_lib


def _hb():
    import herb_build
    return herb_build


def _fb():
    import flower_build
    return flower_build


# цвета (линейные), как в flower_build: низ шкалы leafrand — свежее, верх — желтеющее, бурое; dry — тяга к соломе с veg_dry
MATS = {
    'e_nettle_leaf': dict(stops=((0.0, (0.030, 0.055, 0.018)), (0.55, (0.050, 0.080, 0.026)), (0.82, (0.085, 0.100, 0.030)), (1.0, (0.20, 0.16, 0.045))),
                          vt_k=0.0, r_k=1.0, transl=0.35, rough=0.5, dry=0.15),
    'e_nettle_stem': dict(stops=((0.0, (0.028, 0.045, 0.016)), (0.6, (0.045, 0.055, 0.02)), (1.0, (0.07, 0.05, 0.03))), vt_k=0.5, r_k=0.4, dry=0.1),
    'e_nettle_seed': dict(stops=((0.0, (0.05, 0.06, 0.025)), (0.6, (0.09, 0.09, 0.035)), (1.0, (0.15, 0.11, 0.05))), vt_k=0.0, r_k=1.0, transl=0.2, rough=0.7, dry=0.3),
    'e_knot_leaf': dict(stops=((0.0, (0.035, 0.055, 0.025)), (0.7, (0.06, 0.08, 0.035)), (1.0, (0.13, 0.11, 0.05))), vt_k=0.0, r_k=0.7, transl=0.2, rough=0.55, dry=0.35),
    'e_knot_stem': dict(stops=((0.0, (0.05, 0.06, 0.03)), (1.0, (0.12, 0.07, 0.045))), vt_k=0.3, r_k=0.6, dry=0.3),
    'e_knot_flower': dict(stops=((0.0, (0.30, 0.22, 0.20)), (1.0, (0.55, 0.45, 0.42))), vt_k=0.0, r_k=1.0, transl=0.3, dry=0.0),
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


# ---------- виды ----------
def _nleaf(acc, rng, p, d, L, W, mi, rnd, droop=0.8, n=12, teeth=0.12):
    """лист крапивы: яйцевидный, сердцевидное основание, оттянутый конец; зубчатый край (чередование ширины по сегментам),
    сложен по средней жилке (края ниже середины), никнет к концу на droop рад; полоса из 3 вершин поперёк"""
    tl = _tl(); d = tl._n(np.asarray(d, float)); side = tl._n(np.cross(Z, d)) if abs(d[2]) < 0.95 else tl._perp(d); up = tl._n(np.cross(side, d))
    t = np.linspace(0, 1, n + 1)
    a = droop * t ** 1.3
    D = np.cos(a)[:, None] * d + np.sin(a)[:, None] * (-up)
    P = p + np.vstack([np.zeros(3), np.cumsum(D[:-1] * (L / n), axis=0)])
    f = t ** 0.4 * (1 - t) ** 0.95; f = f / f.max()
    tooth = 1 + teeth * np.where(np.arange(n + 1) % 2 == 1, 1.0, -0.6); tooth[0] = tooth[-1] = 1
    w = 0.5 * W * f * tooth; w[-1] = 0.0
    fold = W * 0.16 * np.sin(np.pi * t) * rng.uniform(0.6, 1.2)
    wr = rng.normal(0, W * 0.025, n + 1)
    Up = np.cross(D, side)
    Lp = P - side * w[:, None] - Up * fold[:, None] + Up * wr[:, None]
    Rp = P + side * w[:, None] - Up * fold[:, None] - Up * wr[:, None]
    V = np.stack([Lp, P, Rp], 1).reshape(-1, 3)
    i = np.arange(n)[:, None] * 3
    F = np.concatenate([np.concatenate([i, i + 1, i + 4, i + 3], 1), np.concatenate([i + 1, i + 2, i + 5, i + 4], 1)], 0)
    uvv = np.stack([np.tile([0.0, 0.5, 1.0], n + 1), np.repeat(t, 3)], -1)
    acc.add(V, F, mi, uvv[F], rnd, vt=np.repeat(t, 3))


def nettle(seed, name, mats):
    # крапива двудомная: куст 4–10 стеблей 0.7–1.3 м от корневища; листья супротивные крест-накрест, яйцевидные с острым концом,
    # крупнее в середине стебля; нижние частью опали, желтеют; в пазухах верхних — свисающие зелёно-бурые серёжки (ранняя осень)
    tl = _tl(); fb = _fb(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(8, 19))):
        r = 0.26 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); H = rng.uniform(0.6, 1.3)
        P, hd = fb._stalk(acc, rng, np.array([r * math.cos(a), r * math.sin(a), -0.02]), H, 0.14, 1, 0.0042, bend=(0.0, 0.25))
        for k in range(int(rng.integers(2, 5))):   # верхушка — пучок мелких листьев
            ht = tl._hor(rng.uniform(0, 2 * np.pi))
            _nleaf(acc, rng, P[-1], tl._n(ht + Z * rng.uniform(0.8, 2.0)), rng.uniform(0.03, 0.06), rng.uniform(0.018, 0.03), 0, rng.uniform(0.0, 0.5),
                   droop=rng.uniform(0.2, 0.6), n=8)
        az = rng.uniform(0, np.pi); nn = max(8, int(H / 0.065))
        for q in range(nn):
            t = min(0.99, 0.12 + 0.86 * q / nn + rng.normal() * 0.01)
            p, d = fb._pt(P, t)
            az += np.pi / 2 + rng.normal() * 0.12
            s = 0.55 + 0.75 * math.sin(math.pi * min(1.0, max(0.0, (t - 0.05) / 0.95)) * 0.85)
            low = t < 0.35
            if low and rng.random() < 0.45: continue
            for side in (0.0, np.pi):
                hdl = tl._hor(az + side)
                L = 0.12 * s * rng.uniform(0.85, 1.15); W = L * rng.uniform(0.55, 0.68)
                rnd = rng.uniform(0.78, 1.0) if (low and rng.random() < 0.6) else rng.uniform(0.0, 0.75)
                pe = p + hdl * 0.025 * s + Z * 0.01
                tl.tube(acc, np.array([p, pe]), np.array([0.0012, 0.001]), 3, 1, rnd)
                _nleaf(acc, rng, pe, tl._n(hdl + Z * rng.uniform(0.1, 0.6)), L, W, 0, rnd, droop=rng.uniform(0.6, 1.2))
                if t > 0.55 and rng.random() < 0.75:
                    for w in range(int(rng.integers(1, 3))):
                        hd2 = tl._hor(az + side + rng.normal() * 0.4)
                        tl.ribbon(acc, p + hd2 * 0.01, tl._n(hd2 + Z * 0.3), -Z, rng.uniform(0.04, 0.08), 0.0045, 4, rng.uniform(1.6, 2.4),
                                  rng.uniform(-1, 1), 2, rng.random(), taper=0.3, tipw=0.5)
    return acc.build(name, mats)


def knotgrass(seed, name, mats):
    # спорыш (горец птичий): плоская розетка 6–14 стелющихся ветвистых стеблей 0.15–0.45 м, мелкие листья 1–2.5 см,
    # в пазухах — крошечные бело-розовые цветки; растёт на вытоптанном у дорог и во дворах
    tl = _tl(); fb = _fb(); rng = np.random.default_rng(seed); acc = tl.Acc()

    def stem(base, a, L, depth):
        n = max(3, int(L / 0.03)); pts = [np.array(base, float)]; angs = []; ang = a
        for i in range(n):
            ang += rng.normal() * 0.25; angs.append(ang)
            p = pts[-1] + np.array([math.cos(ang), math.sin(ang), 0.0]) * L / n
            p[2] = 0.004 + 0.02 * math.sin(math.pi * (i + 1) / n) * rng.uniform(0.3, 1.0)
            pts.append(p)
        P = np.array(pts); tl.tube(acc, P, np.linspace(0.0011, 0.0006, len(P)), 3, 1, rng.random())
        for i in range(1, len(P)):
            for side_k in ((1 if i % 2 else -1),) + ((-(1 if i % 2 else -1),) if rng.random() < 0.4 else ()):
                d = tl._n(P[i] - P[i - 1]); side = tl._n(np.cross(Z, d)) * side_k
                dl = tl._n(d * 0.6 + side * 0.8 + Z * rng.uniform(0.1, 0.5)); Ll = rng.uniform(0.015, 0.032) * (1 - 0.4 * i / len(P))
                tl.ribbon(acc, P[i], dl, Z, Ll, Ll * rng.uniform(0.4, 0.5), 2, rng.uniform(-0.3, 0.2), rng.uniform(-0.3, 0.3), 0, rng.random(),
                          taper=0.5, tipw=0.15, pw=1.2)
                if rng.random() < 0.25:
                    fb._blob(acc, P[i] + Z * 0.002, Z + d, 0.0018, 0.003, 2, rng.random(), k=4, prof=(0.5, 1.0, 0.6))
            if depth < 1 and rng.random() < 0.15 and i < len(P) - 2:
                stem(P[i], angs[i - 1] + rng.choice([-1, 1]) * rng.uniform(0.4, 0.9), L * rng.uniform(0.3, 0.5), depth + 1)

    for _ in range(int(rng.integers(10, 21))):
        stem((rng.normal() * 0.01, rng.normal() * 0.01, 0.003), rng.uniform(0, 2 * np.pi), rng.uniform(0.15, 0.45), 0)
    return acc.build(name, mats)


SPEC = {   # вид: (функция, материалы по mi, сиды)
    'nettle': (nettle, ('e_nettle_leaf', 'e_nettle_stem', 'e_nettle_seed'), (701, 702, 703)),
    'knot': (knotgrass, ('e_knot_leaf', 'e_knot_stem', 'e_knot_flower'), (711, 712, 713)),
}


def make(kind, q, name=None):
    """построить один вариант вида (без коллекции) — для просмотра"""
    materials(); fn, mats, seeds = SPEC[kind]
    return fn(seeds[q], name or 'e_%s_%d' % (kind, q), [bpy.data.materials[m] for m in mats])


def build():
    tl = _tl(); materials(); M = bpy.data.materials; out = {}
    c = tl._coll('vp_e_plants')
    for kind, (fn, mats, seeds) in SPEC.items():
        for q, sd in enumerate(seeds):
            nm = 'e_%s_%d' % (kind, q)
            ob = fn(sd, nm, [M[m] for m in mats])
            if ob.name not in c.objects: c.objects.link(ob)
            out[nm] = len(ob.data.polygons)
    return out


# ---------- куртины ----------
# источники растений по коротким именам
def _src():
    C = bpy.data.collections; O = bpy.data.objects
    pick = lambda cn, pre='': [o for o in C[cn].objects if o.type == 'MESH' and o.name.startswith(pre)]
    return dict(nettle=pick('vp_e_plants', 'e_nettle_'), knot=pick('vp_e_plants', 'e_knot_'), burdock=pick('vp_f_plants', 'fl_burdock_'),
                dry=pick('vp_h_dry'), plantain=pick('vp_h_plantain'), clover=pick('vp_h_clover'),
                bermuda=[O[n] for n in ('grass_bermuda_01_medium_a', 'grass_bermuda_01_medium_c', 'grass_medium_01_small_a_LOD0') if n in O])


# группа: n куртин, R — радиус (от, до); core — гнездо (вид, растений, масштаб, сплющ. по z); edge — по краю (кольцо 0.55–1.1 R)
EP = dict(seed=71,
          vp_e_nettle=dict(n=8, R=(0.7, 1.7), core=[('nettle', (12, 24), (0.85, 1.25), 1.0)],
                           edge=[('burdock', (0, 2), (0.9, 1.2), 1.0), ('dry', (2, 5), (0.9, 1.3), 1.0), ('nettle', (2, 5), (0.5, 0.75), 1.0)]),
          vp_e_wayside=dict(n=6, R=(0.45, 0.9), core=[('plantain', (8, 14), (0.7, 1.0), 0.55), ('knot', (3, 6), (0.8, 1.2), 1.0)],
                            edge=[('knot', (4, 8), (0.8, 1.2), 1.0), ('clover', (1, 3), (0.6, 0.9), 0.8), ('bermuda', (4, 10), (0.8, 1.2), 0.8)]),
          vp_e_wayplants=dict(n=6, R=(0.12, 0.25), core=[('plantain', (1, 2), (0.6, 0.85), 0.5), ('knot', (1, 2), (0.7, 1.0), 1.0)],
                              edge=[('bermuda', (1, 3), (0.7, 1.0), 0.7)]))


def patches():
    from mathutils import Matrix, Euler
    tl = _tl(); hb = _hb(); rng = np.random.default_rng(EP['seed']); src = _src(); out = {}
    for cn in ('vp_e_nettle', 'vp_e_wayside', 'vp_e_wayplants'):
        c = tl._coll(cn); G = EP[cn]
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        for v in range(G['n']):
            R = rng.uniform(*G['R']); parts = []
            for ring, lst in ((0, G['core']), (1, G['edge'])):
                for kind, nr, sc, zs in lst:
                    for _ in range(int(rng.integers(nr[0], nr[1] + 1))):
                        ob = src[kind][rng.integers(len(src[kind]))]
                        u = R * (0.8 * math.sqrt(rng.random()) if ring == 0 else rng.uniform(0.55, 1.1)); a = rng.uniform(0, 2 * np.pi)
                        s = rng.uniform(*sc)
                        rot = Euler((rng.normal(0, 0.05), rng.normal(0, 0.05), rng.uniform(0, 2 * np.pi)))
                        mx = Matrix.Translation((u * math.cos(a), u * math.sin(a), -0.01)) @ rot.to_matrix().to_4x4() @ \
                             Matrix.Diagonal((s, s, s * zs * rng.uniform(0.85, 1.15), 1))
                        parts.append((ob, mx))
            nm = '%s_%d' % (cn, v)
            me = hb._merge(nm, parts); o = bpy.data.objects.new(nm, me); c.objects.link(o)
        out[cn] = (len(c.objects), sum(len(o.data.polygons) for o in c.objects) // max(len(c.objects), 1))
    return out


# ---------- стога ----------
HAY = dict(seed=91, n=4, old=(3,), H=(3.6, 4.6), R=(1.55, 1.9), strands=9000, loose=900)


def _mat_hay(name, old):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled')
    tc = N('ShaderNodeTexCoord'); nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 3.0; nz.inputs['Detail'].default_value = 6
    L(tc.outputs['Object'], nz.inputs['Vector'])
    ar = N('ShaderNodeAttribute'); ar.attribute_name = 'leafrand'
    nzs = N('ShaderNodeTexNoise'); nzs.inputs['Scale'].default_value = 40.0; nzs.inputs['Detail'].default_value = 4; L(tc.outputs['Object'], nzs.inputs['Vector'])
    ad = N('ShaderNodeMath'); ad.operation = 'MULTIPLY_ADD'; ad.inputs[1].default_value = 0.5; L(nzs.outputs['Fac'], ad.inputs[0]); L(nz.outputs['Fac'], ad.inputs[2])
    mx = N('ShaderNodeMath'); mx.operation = 'MULTIPLY_ADD'; mx.inputs[1].default_value = 0.45; L(ar.outputs['Fac'], mx.inputs[0]); L(ad.outputs[0], mx.inputs[2])
    mx2 = N('ShaderNodeMath'); mx2.operation = 'MULTIPLY'; mx2.inputs[1].default_value = 0.62; L(mx.outputs[0], mx2.inputs[0])
    cr = N('ShaderNodeValToRGB'); L(mx2.outputs[0], cr.inputs[0]); e = cr.color_ramp.elements
    cols = ((0.0, (0.07, 0.06, 0.035)), (0.35, (0.15, 0.13, 0.075)), (0.7, (0.25, 0.21, 0.12)), (1.0, (0.35, 0.30, 0.18)))
    e[0].position, e[0].color = cols[0][0], (*cols[0][1], 1); e[1].position, e[1].color = cols[-1][0], (*cols[-1][1], 1)
    for p, c in cols[1:-1]:
        el = e.new(p); el.color = (*c, 1)
    col = cr.outputs[0]
    if old:
        # потемневший: верх и наветренные бока серо-бурые, ниже — темнее от сырости
        geo = N('ShaderNodeNewGeometry'); sep = N('ShaderNodeSeparateXYZ'); L(geo.outputs['Normal'], sep.inputs[0])
        av = N('ShaderNodeAttribute'); av.attribute_name = 'vt'
        w = N('ShaderNodeMath'); w.operation = 'MULTIPLY_ADD'; w.inputs[1].default_value = 0.3; w.inputs[2].default_value = 0.6; w.use_clamp = True
        L(sep.outputs['Z'], w.inputs[0])
        mc = N('ShaderNodeMix'); mc.data_type = 'RGBA'; L(w.outputs[0], mc.inputs[0]); L(col, mc.inputs[6]); mc.inputs[7].default_value = (0.055, 0.046, 0.034, 1)
        col = mc.outputs[2]
    # тёмные провалы между пучками сена
    ao = N('ShaderNodeTexNoise'); ao.inputs['Scale'].default_value = 9.0; ao.inputs['Detail'].default_value = 3; L(tc.outputs['Object'], ao.inputs['Vector'])
    ar2 = N('ShaderNodeMapRange'); L(ao.outputs['Fac'], ar2.inputs['Value']); ar2.inputs['From Min'].default_value = 0.35; ar2.inputs['From Max'].default_value = 0.6
    ar2.inputs['To Min'].default_value = 0.55; ar2.inputs['To Max'].default_value = 1.0
    mo = N('ShaderNodeMix'); mo.data_type = 'RGBA'; mo.blend_type = 'MULTIPLY'; mo.inputs[0].default_value = 1.0; L(col, mo.inputs[6])
    cc = N('ShaderNodeCombineColor'); L(ar2.outputs['Result'], cc.inputs[0]); L(ar2.outputs['Result'], cc.inputs[1]); L(ar2.outputs['Result'], cc.inputs[2])
    L(cc.outputs[0], mo.inputs[7]); col = mo.outputs[2]
    L(col, bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.85; bs.inputs['Specular IOR Level'].default_value = 0.25
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.8; nz2 = N('ShaderNodeTexWave'); nz2.wave_type = 'BANDS'
    nz2.inputs['Scale'].default_value = 25.0; nz2.inputs['Distortion'].default_value = 12.0; nz2.inputs['Detail'].default_value = 4
    L(tc.outputs['Object'], nz2.inputs['Vector']); L(nz2.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], bs.inputs['Normal'])
    L(bs.outputs[0], out.inputs['Surface'])
    return m


def _mat_pole():
    m = bpy.data.materials.get('e_pole') or bpy.data.materials.new('e_pole')
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); N = nt.nodes.new; L = nt.links.new
    out = N('ShaderNodeOutputMaterial'); bs = N('ShaderNodeBsdfPrincipled'); tc = N('ShaderNodeTexCoord')
    nz = N('ShaderNodeTexNoise'); nz.inputs['Scale'].default_value = 18.0; nz.inputs['Detail'].default_value = 8; L(tc.outputs['Object'], nz.inputs['Vector'])
    cr = N('ShaderNodeValToRGB'); L(nz.outputs['Fac'], cr.inputs[0]); e = cr.color_ramp.elements
    e[0].position, e[0].color = 0.3, (0.035, 0.03, 0.022, 1); e[1].position, e[1].color = 0.75, (0.16, 0.14, 0.11, 1)
    L(cr.outputs[0], bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.8
    bp = N('ShaderNodeBump'); bp.inputs['Strength'].default_value = 0.6; L(nz.outputs['Fac'], bp.inputs['Height']); L(bp.outputs['Normal'], bs.inputs['Normal'])
    L(bs.outputs[0], out.inputs['Surface'])
    return m


def _sines(rng, k):
    # гладкий «шум» на цилиндре: сумма синусов со случайными фазами
    A = [(rng.uniform(1, 9), rng.uniform(0.5, 4.0), rng.uniform(0, 2 * np.pi), rng.uniform(0.3, 1.0)) for _ in range(k)]
    def f(th, h):
        s = 0.0
        for ka, kh, ph, am in A:
            s = s + am * np.sin(np.round(ka) * th + kh * h + ph)
        return s / sum(a[3] for a in A)
    return f


def stack(seed, name, mats):
    # стог на жерди: тело вращения (раздутый низ, купол к шесту), бугры сена, пучки-соломины по поверхности сверху вниз,
    # шест над верхом 0.7–1.1 м, подстилка из 6–9 жердей, пригнёт из двух пар тонких жердей крест-накрест, сено на земле вокруг
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    H = rng.uniform(*HAY['H']); Rm = rng.uniform(*HAY['R']); z0 = 0.10
    lean = tl._hor(rng.uniform(0, 2 * np.pi)) * rng.uniform(0.0, 0.18); ell = rng.uniform(0.0, 0.07); ell_a = rng.uniform(0, np.pi)
    bump = _sines(rng, 9); fine = _sines(rng, 24)

    def prof(u):
        u = np.asarray(u, float)
        lo = 0.88 + 0.12 * np.sin(np.pi / 2 * np.clip(u / 0.3, 0, 1))
        hi = np.clip(1 - (u - 0.3) / 0.72, 0, 1) ** 0.72
        return np.where(u < 0.3, lo, np.maximum(hi, 0.035))

    def surf(th, u, off=0.0):
        r = Rm * prof(u) * (1 + ell * np.cos(2 * (th - ell_a))) + (0.07 * Rm * bump(th, u * H) + 0.035 * fine(th * 3, u * H * 4)) * np.minimum(1, prof(u) * 3) + off
        c = lean[None, :] * (u[..., None] ** 2) if np.ndim(u) else lean * u ** 2
        x = r * np.cos(th); y = r * np.sin(th); zz = z0 + u * H
        return np.stack([x + c[..., 0], y + c[..., 1], zz], -1)

    nt_, nh = 128, 72
    th = np.linspace(0, 2 * np.pi, nt_, endpoint=False); uu = np.linspace(0, 1, nh) ** 0.9
    TH, UU = np.meshgrid(th, uu)
    V = surf(TH, UU).reshape(-1, 3)
    i = np.arange(nh - 1)[:, None] * nt_; j = np.arange(nt_)[None, :]; j1 = (j + 1) % nt_
    F = np.stack([i + j, i + j1, i + nt_ + j1, i + nt_ + j], -1).reshape(-1, 4)
    acc.add(V, F, 0, np.zeros((len(F), 4, 2)), 0.5, vt=np.repeat(uu, nt_))
    # соломины по поверхности: сверху вниз по образующей, чуть отстают
    for _ in range(HAY['strands']):
        a = rng.uniform(0, 2 * np.pi); u = rng.uniform(0.02, 0.97) ** 0.85
        p = surf(np.array(a), np.array(u), -0.02)
        p2 = surf(np.array(a + rng.normal() * 0.1), np.array(max(u - 0.06, 0.0)), rng.uniform(0.02, 0.08))
        d = tl._n(p2 - p + rng.normal(size=3) * 0.25)
        tl.ribbon(acc, p, d, -Z, rng.uniform(0.15, 0.4), rng.uniform(0.003, 0.007), 3, rng.uniform(-0.3, 0.9), rng.uniform(-1.5, 1.5), 0,
                  rng.random(), taper=0.5, tipw=0.3)
    # сено на земле вокруг
    for _ in range(HAY['loose']):
        a = rng.uniform(0, 2 * np.pi); r = Rm * rng.uniform(0.85, 1.4)
        p = np.array([r * math.cos(a), r * math.sin(a), 0.008]); hd = tl._hor(rng.uniform(0, 2 * np.pi))
        tl.ribbon(acc, p, tl._n(hd + Z * rng.uniform(-0.05, 0.12)), Z, rng.uniform(0.1, 0.3), rng.uniform(0.004, 0.008), 3, rng.uniform(-0.2, 0.2),
                  rng.uniform(-1, 1), 0, rng.random(), taper=0.4, tipw=0.3)
    # шест
    top = H + z0 + rng.uniform(0.7, 1.1); kz = np.linspace(-0.4, top, 12)
    P = np.stack([lean[0] * np.clip(kz / H, 0, 1.3) ** 2 + rng.normal(0, 0.015, 12), lean[1] * np.clip(kz / H, 0, 1.3) ** 2 + rng.normal(0, 0.015, 12), kz], -1)
    tl.tube(acc, P, np.linspace(0.055, 0.035, 12), 8, 1, rng.random())
    # подстилка — жерди и хворост под низом, концы торчат
    for q in range(int(rng.integers(6, 10))):
        a = rng.uniform(0, np.pi); c = tl._hor(a + np.pi / 2) * rng.uniform(-0.8, 0.8) * Rm; d = tl._hor(a); Lp = rng.uniform(2.6, 3.8)
        kk = np.linspace(-Lp / 2, Lp / 2, 8)
        P = c[None, :] + kk[:, None] * d[None, :] + np.array([0, 0, 0.05 + 0.03 * (q % 2)]) + rng.normal(0, 0.01, (8, 3))
        tl.tube(acc, P, np.linspace(0.045, 0.03, 8) * rng.uniform(0.7, 1.1), 6, 1, rng.random())
    # пригнёт: две пары тонких жердей крест-накрест через верх, концы на боках
    for pair in range(2):
        a0 = rng.uniform(0, np.pi) if pair == 0 else a0 + np.pi / 2 + rng.normal() * 0.15
        for sgn in (0.0, np.pi):
            us = np.linspace(0.97, 0.5, 10)
            P = surf(np.full(10, a0 + sgn + rng.normal() * 0.03), us, 0.05)
            tl.tube(acc, P, np.linspace(0.024, 0.02, 10), 5, 1, rng.random())
    return acc.build(name, mats)


def hay():
    tl = _tl(); c = tl._coll('vp_e_hay'); out = {}
    pole = _mat_pole()
    for q in range(HAY['n']):
        old = q in HAY['old']; hm = _mat_hay('e_hay_old' if old else 'e_hay_fresh', old)
        ob = stack(HAY['seed'] + q, 'e_hay_%d' % q, [hm, pole])
        if ob.name not in c.objects: c.objects.link(ob)
        out[ob.name] = (len(ob.data.polygons), tuple(round(x, 2) for x in ob.dimensions))
    return out

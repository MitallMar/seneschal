# Свои травы (ежа, тимофеевка, полевица, клевер, подорожник, сухостой) и пятна луговой травы vp_patch_mtall / vp_patch_mlow.
# Вынесено из herb_lib.py файла замка (06.12.2026) для пересборки образцов в C:\Seneshal\Assets\seneshal_flora.blend.
# ГЛАВНАЯ КОПИЯ — этот файл. В файле замка остались старые копии функций; там они остановятся с ошибкой (образцы — ссылкой).
# Запуск — через flora_build.py (см. FLORA.md).

import bpy, math
import numpy as np


Z = np.array([0.0, 0.0, 1.0])


def _tl():
    import tree_lib
    return tree_lib


# цвета (линейные): низ -> верх по vt
MATS = {
    'herb_blade': dict(stops=((0.0, (0.045, 0.065, 0.024)), (0.45, (0.09, 0.10, 0.038)), (0.8, (0.24, 0.22, 0.10)), (1.0, (0.38, 0.32, 0.16))), vt_k=0.5, r_k=0.5, dry=0.55),
    'herb_seed': dict(stops=((0.0, (0.26, 0.21, 0.12)), (1.0, (0.46, 0.39, 0.23))), vt_k=0.3, r_k=0.6, transl=0.4, dry=0.2),
    'herb_spike': dict(stops=((0.0, (0.09, 0.06, 0.035)), (1.0, (0.20, 0.15, 0.08))), vt_k=0.2, r_k=0.8, transl=0.1, rough=0.8, dry=0.0),
    'clover_leaf': dict(stops=((0.0, (0.035, 0.06, 0.022)), (0.7, (0.06, 0.09, 0.032)), (1.0, (0.15, 0.14, 0.06))), vt_k=0.3, r_k=0.5, rough=0.5, dry=0.35),
    'plantain_leaf': dict(stops=((0.0, (0.045, 0.07, 0.028)), (0.75, (0.08, 0.10, 0.038)), (1.0, (0.20, 0.17, 0.08))), vt_k=0.4, r_k=0.5, rough=0.6, dry=0.35),
    'herb_dry': dict(stops=((0.0, (0.15, 0.11, 0.07)), (0.6, (0.28, 0.22, 0.14)), (1.0, (0.40, 0.33, 0.21))), vt_k=0.4, r_k=0.6, transl=0.25, rough=0.75, dry=0.0),
}


DRY_COL = (0.40, 0.33, 0.19)   # к чему тянет сухость


def materials():
    tl = _tl()
    for nm, P in MATS.items():
        kw = {k: v for k, v in P.items() if k != 'dry'}
        m = tl.plantmat(nm, **kw)
        nt = m.node_tree
        cr = next(n for n in nt.nodes if n.bl_idname == 'ShaderNodeValToRGB')
        users = [l.to_socket for l in nt.links if l.from_node == cr]
        at = nt.nodes.new('ShaderNodeAttribute'); at.attribute_type = 'INSTANCER'; at.attribute_name = 'veg_dry'
        mk = nt.nodes.new('ShaderNodeMath'); mk.operation = 'MULTIPLY'; mk.inputs[1].default_value = P['dry']
        nt.links.new(at.outputs['Fac'], mk.inputs[0])
        mx = nt.nodes.new('ShaderNodeMix'); mx.data_type = 'RGBA'
        nt.links.new(mk.outputs[0], mx.inputs[0]); nt.links.new(cr.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = (*DRY_COL, 1)
        for s in users: nt.links.new(mx.outputs[2], s)
    return list(MATS)


def _blades(tl, acc, rng, n, R, L, W, mi=0, wind=None):
    for _ in range(n):
        r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
        base = np.array([r * math.cos(a), r * math.sin(a), -0.02]); hd = tl._hor(a + rng.normal() * 0.7)
        tl.ribbon(acc, base, tl._n(Z + hd * rng.uniform(0.15, 0.8)), hd, rng.uniform(*L), rng.uniform(*W), 4,
                  rng.uniform(0.5, 1.8), rng.uniform(-0.6, 0.6), mi, rng.random(), taper=0.7)


def _stem(tl, acc, rng, R, H, lean=0.18, mi=0, r0=0.0018):
    r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
    base = np.array([r * math.cos(a), r * math.sin(a), -0.02]); hd = tl._hor(rng.uniform(0, 2 * np.pi))
    h = rng.uniform(*H)
    P = tl.ribbon(tl.Acc(), base, tl._n(Z + hd * rng.uniform(0, lean)), hd, h, 0.01, 7, rng.uniform(0.0, 0.35), 0, 0, 0)
    tl.tube(acc, P, np.linspace(r0, r0 * 0.6, len(P)), 3, mi, rng.random())
    return P, hd


def cocksfoot(seed, name, mats):
    # ежа сборная: кочка листьев 25-45 см, 3-7 стеблей 0.5-0.95 м, метёлка из плотных гроздей на одну сторону
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    _blades(tl, acc, rng, int(rng.integers(26, 40)), 0.09, (0.2, 0.45), (0.006, 0.01))
    for _ in range(int(rng.integers(3, 8))):
        P, hd = _stem(tl, acc, rng, 0.07, (0.5, 0.95))
        top = P[-1]; d = tl._n(P[-1] - P[-2]); g = rng.random()
        for q in range(int(rng.integers(3, 6))):
            # гроздь: веточка 2-6 см, на конце комок из 6-10 мелких колосков
            p = top - d * rng.uniform(0, 0.14); bd = tl._n(d * 0.6 + hd * 0.5 + rng.normal(size=3) * 0.3)
            B = tl.ribbon(tl.Acc(), p, bd, hd, rng.uniform(0.02, 0.06), 0.01, 2, rng.uniform(0.1, 0.4), 0, 0, 0)
            tl.tube(acc, B, np.array([0.0008, 0.0007, 0.0006]), 3, 0, g)
            for w in range(int(rng.integers(6, 11))):
                sd = tl._n(bd + rng.normal(size=3) * 0.6)
                tl.ribbon(acc, B[-1] + rng.normal(size=3) * 0.004, sd, hd, rng.uniform(0.007, 0.012), 0.004, 1, 0, rng.uniform(0, 3), 1, g, taper=0.5, tipw=0.3)
    return acc.build(name, mats)


def timothy(seed, name, mats):
    # тимофеевка: листья 20-40 см, 2-5 стеблей 0.5-0.85 м с колосом-цилиндром 6-11 см
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    _blades(tl, acc, rng, int(rng.integers(20, 32)), 0.07, (0.18, 0.4), (0.006, 0.009))
    for _ in range(int(rng.integers(2, 6))):
        P, hd = _stem(tl, acc, rng, 0.05, (0.5, 0.85), lean=0.12)
        d = tl._n(P[-1] - P[-2]); L = rng.uniform(0.06, 0.11)
        S = P[-1] + np.linspace(0, L, 5)[:, None] * d
        tl.tube(acc, S, np.array([0.0025, 0.004, 0.0042, 0.0038, 0.002]), 5, 2, rng.random())
    return acc.build(name, mats)


def bent(seed, name, mats):
    # мятлик / полевица: тонкие листья, 3-6 стеблей 0.4-0.7 м, воздушная метёлка из волосков
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    _blades(tl, acc, rng, int(rng.integers(24, 38)), 0.08, (0.12, 0.3), (0.003, 0.006))
    for _ in range(int(rng.integers(3, 7))):
        P, hd = _stem(tl, acc, rng, 0.07, (0.4, 0.7), r0=0.0012)
        top = P[-1]; d = tl._n(P[-1] - P[-2]); g = rng.random()
        for q in range(int(rng.integers(9, 15))):
            p = top - d * rng.uniform(0, 0.12); bd = tl._n(d * 0.45 + tl._hor(rng.uniform(0, 2 * np.pi)) * 0.8)
            tl.ribbon(acc, p, bd, hd, rng.uniform(0.04, 0.09), 0.0025, 3, rng.uniform(0.2, 0.8), 0, 1, g, taper=0.2, tipw=0.5)
    return acc.build(name, mats)


def clover(seed, name, mats):
    # клевер: 10-22 листа на черешках 5-12 см, по три листочка; изредка побуревшая головка
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc(); R = rng.uniform(0.08, 0.14)
    for _ in range(int(rng.integers(10, 22))):
        r = R * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.01])
        hd = tl._hor(a + rng.normal() * 0.5); g = rng.random()
        P = tl.ribbon(acc, base, tl._n(Z + hd * rng.uniform(0.2, 0.9)), hd, rng.uniform(0.05, 0.12), 0.0016, 3, rng.uniform(0.1, 0.6), 0, 0, g)
        a0 = rng.uniform(0, 2 * np.pi); s = rng.uniform(0.8, 1.25)
        for q in range(3):
            ld = tl._n(tl._hor(a0 + q * 2.094) + Z * rng.uniform(-0.05, 0.25))
            tl.ribbon(acc, P[-1], ld, ld, 0.02 * s, 0.017 * s, 2, rng.uniform(-0.3, 0.1), 0, 0, g, taper=0.55, tipw=0.35, pw=1.0)
    for _ in range(int(rng.integers(0, 3))):
        P, hd = _stem(tl, acc, rng, R, (0.08, 0.16), lean=0.3, mi=0, r0=0.0012)
        for q in range(8):
            tl.ribbon(acc, P[-1], tl._n(rng.normal(size=3) + Z * 0.5), hd, 0.008, 0.009, 1, 0, 0, 1, rng.random(), taper=0.2, tipw=0.6)
    return acc.build(name, mats)


def plantain(seed, name, mats):
    # подорожник большой: розетка 5-9 широких листьев 10-20 см у земли, 1-4 стрелки 15-30 см с бурым колоском
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc()
    for _ in range(int(rng.integers(5, 10))):
        a = rng.uniform(0, 2 * np.pi); hd = tl._hor(a)
        tl.ribbon(acc, np.array([0, 0, 0.0]), tl._n(hd + Z * rng.uniform(0.25, 0.6)), Z, rng.uniform(0.1, 0.2), rng.uniform(0.06, 0.09), 4,
                  rng.uniform(-0.6, -0.15), rng.uniform(-0.2, 0.2), 0, rng.random(), taper=0.7, tipw=0.2, pw=1.2)
    for _ in range(int(rng.integers(1, 5))):
        P, hd = _stem(tl, acc, rng, 0.02, (0.15, 0.3), lean=0.35, mi=1, r0=0.0013)
        d = tl._n(P[-1] - P[-2]); L = rng.uniform(0.04, 0.08)
        tl.tube(acc, P[-1] + np.linspace(0, L, 4)[:, None] * d, np.array([0.002, 0.0032, 0.003, 0.0015]), 5, 1, rng.random())
    return acc.build(name, mats)


def drystem(seed, name, mats):
    # сухие и полёгшие стебли: бурые прошлогодние стебли, часть лежит; редкие старые метёлки; сухие листья
    tl = _tl(); rng = np.random.default_rng(seed); acc = tl.Acc(); lod = rng.uniform(0, 2 * np.pi)
    for _ in range(int(rng.integers(8, 16))):
        r = 0.15 * math.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi); base = np.array([r * math.cos(a), r * math.sin(a), -0.01])
        lay = rng.random() < 0.5; hd = tl._hor(lod + rng.normal() * (0.4 if lay else 2.0))
        d0 = tl._n(hd * (rng.uniform(1.5, 4.0) if lay else rng.uniform(0.0, 0.4)) + Z)
        P = tl.ribbon(tl.Acc(), base, d0, hd, rng.uniform(0.3, 0.75), 0.01, 6, rng.uniform(0.1, 0.9) * (1.5 if lay else 0.3), 0, 0, 0)
        if lay: P[:, 2] = np.minimum(P[:, 2], 0.02 + 0.05 * np.linspace(0, 1, len(P)) ** 2)
        tl.tube(acc, P, np.linspace(0.0018, 0.001, len(P)), 3, 0, rng.random())
        if rng.random() < 0.6:
            d = tl._n(P[-1] - P[-2])
            for q in range(int(rng.integers(3, 7))):
                tl.ribbon(acc, P[-1] - d * rng.uniform(0, 0.06), tl._n(d + rng.normal(size=3) * 0.5), hd, rng.uniform(0.02, 0.05), 0.006, 2, 0.4, 0, 0, rng.random(), taper=0.3)
    _blades(tl, acc, rng, int(rng.integers(10, 20)), 0.15, (0.15, 0.35), (0.004, 0.008), mi=0)
    return acc.build(name, mats)


SPEC = {   # коллекция: (функция, материалы, сиды)
    'vp_h_cocksfoot': (cocksfoot, ('herb_blade', 'herb_seed', 'herb_spike'), (101, 102, 103, 104)),
    'vp_h_timothy': (timothy, ('herb_blade', 'herb_seed', 'herb_spike'), (111, 112, 113)),
    'vp_h_bent': (bent, ('herb_blade', 'herb_seed'), (121, 122, 123)),
    'vp_h_clover': (clover, ('clover_leaf', 'herb_seed'), (131, 132, 133, 134)),
    'vp_h_plantain': (plantain, ('plantain_leaf', 'herb_spike'), (141, 142, 143)),
    'vp_h_dry': (drystem, ('herb_dry',), (151, 152, 153, 154)),
}


def build():
    tl = _tl(); materials(); M = bpy.data.materials; out = {}
    for cn, (fn, mats, seeds) in SPEC.items():
        c = tl._coll(cn)
        for q, sd in enumerate(seeds):
            nm = cn[5:] + '_%d' % q
            ob = fn(sd, nm, [M[m] for m in mats])
            if ob.name not in c.objects: c.objects.link(ob)
            out[nm] = len(ob.data.polygons)
    return out


# ---------- пятна-заготовки для красной зоны (2а) ----------
# mtall - луговое пятно с рваным краем 1.1-1.9 м (вытянутое), виды гнёздами внахлёст: трава Poly Haven, ежа, тимофеевка,
# мятлик, shrub_03 (колоски), сухие стебли, редкий клевер и weed_plant_02 понизу;
# mlow - низкий ковёр 0.7-1.2 м: bermuda, мелкая трава, клевер, подорожник, weed_plant_02, полёгшие стебли - закрывает землю
# (а на покосе - это и есть густая отава). Источник: (коллекция, ключи имён или None, вес, масштаб).
PM = dict(seed=7,
          mtall=dict(n=6, R=(1.1, 1.9), elong=(1.0, 1.6), dens=28.0, nests=3, nest_k=3.0,
                     mix=(('vp_gm1', ('large', 'mid', 'tall'), 0.30, (1.0, 1.6)), ('vp_gm2', ('c', 'd', 'e'), 0.16, (0.9, 1.35)),
                          ('vp_h_cocksfoot', None, 0.12, (0.9, 1.2)), ('vp_h_timothy', None, 0.08, (0.9, 1.15)),
                          ('vp_h_bent', None, 0.10, (0.9, 1.2)), ('vp_shrub3', None, 0.05, (1.0, 1.5)),
                          ('vp_h_dry', None, 0.09, (0.9, 1.2)), ('vp_h_clover', None, 0.04, (1.3, 1.8)), ('vp_weed2', None, 0.04, (1.4, 2.0)))),
          mlow=dict(n=5, R=(0.7, 1.2), elong=(1.0, 1.5), dens=120.0, nests=2, nest_k=3.0,
                    mix=(('vp_gb', ('medium', 'small', 'flattened', 'dead'), 0.34, (1.3, 2.0)), ('vp_gm1', ('tiny', 'small'), 0.30, (0.9, 1.3)),
                         ('vp_h_clover', None, 0.11, (1.3, 1.9)), ('vp_h_plantain', None, 0.04, (0.9, 1.3)),
                         ('vp_weed2', None, 0.07, (1.5, 2.2)), ('vp_h_dry', None, 0.06, (0.5, 0.8)), ('vp_gm2', ('a', 'b'), 0.08, (0.6, 0.9)))))


def _src(coll, keys):
    obs = [o for o in bpy.data.collections[coll].objects if o.type == 'MESH']
    if keys: obs = [o for o in obs if any(('_' + k + '_') in o.name or o.name.endswith('_' + k) for k in keys)]
    return obs


def _merge(name, parts):
    # как veg_lib._merge, но переносит и атрибуты vt (точка) и leafrand (грань) для своих трав (у Poly Haven их нет - 0.5)
    mats, V, L, T, U, M, VT, LR = [], [], [], [], [], [], [], []
    off = 0
    for ob, mx in parts:
        me = ob.data; n = len(me.vertices)
        v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3); A = np.array(mx)
        V.append(v @ A[:3, :3].T + A[:3, 3])
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
        tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv)
        pm = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', pm)
        a = me.attributes.get('vt'); vt = np.full(n, 0.5, np.float32)
        if a is not None and a.domain == 'POINT': a.data.foreach_get('value', vt)
        a = me.attributes.get('leafrand'); lr = np.full(len(me.polygons), 0.5, np.float32)
        if a is not None and a.domain == 'FACE': a.data.foreach_get('value', lr)
        rm = []
        for m in me.materials:
            if m not in mats: mats.append(m)
            rm.append(mats.index(m))
        L.append(li + off); T.append(tot); U.append(uv); M.append(np.array(rm, np.int32)[pm]); VT.append(vt); LR.append(lr); off += n
    me = bpy.data.meshes.new(name)
    Vv = np.vstack(V); Ll = np.concatenate(L); Tt = np.concatenate(T)
    me.vertices.add(len(Vv)); me.vertices.foreach_set('co', Vv.astype(np.float32).ravel())
    me.loops.add(len(Ll)); me.loops.foreach_set('vertex_index', Ll.astype(np.int32))
    me.polygons.add(len(Tt)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(Tt)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', np.concatenate(U))
    me.polygons.foreach_set('material_index', np.concatenate(M))
    a = me.attributes.new('vt', 'FLOAT', 'POINT'); a.data.foreach_set('value', np.concatenate(VT))
    a = me.attributes.new('leafrand', 'FLOAT', 'FACE'); a.data.foreach_set('value', np.concatenate(LR))
    for m in mats: me.materials.append(m)
    me.shade_smooth(); me.update()
    return me


def patches():
    _flora_guard()
    from mathutils import Matrix, Euler
    rng = np.random.default_rng(PM['seed']); root = bpy.data.collections['veg_protos']; out = {}
    for kind in ('mtall', 'mlow'):
        K = PM[kind]
        srcs = [(_src(c, k), w, sc) for c, k, w, sc in K['mix']]
        srcs = [s for s in srcs if s[0]]
        W0 = np.array([w for _, w, _ in srcs], float)
        cn = 'vp_patch_' + kind
        c = bpy.data.collections.get(cn) or bpy.data.collections.new(cn)
        if c.name not in root.children: root.children.link(c)
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        for v in range(K['n']):
            R = rng.uniform(*K['R']); el = rng.uniform(*K['elong']); th = rng.uniform(0, np.pi)
            ph = rng.uniform(0, 2 * np.pi, 4); amp = rng.uniform(0.08, 0.22, 4)
            def edge(a): return R * (1 + sum(amp[k] * np.sin((k + 2) * a + ph[k]) for k in range(4)))
            area = np.pi * R * R * el; n = int(area * K['dens'])
            nests = [(rng.normal(size=2) * R * 0.5, int(rng.integers(len(srcs)))) for _ in range(K['nests'])]
            parts = []
            while len(parts) < n:
                x, y = rng.uniform(-1.3, 1.3, 2) * R * np.array([el, 1.0])
                u = (x * math.cos(th) + y * math.sin(th)) / el; w = -x * math.sin(th) + y * math.cos(th)
                rr = math.hypot(u, w); a = math.atan2(w, u)
                if rr > edge(a): continue
                if rr > 0.75 * edge(a) and rng.random() < 0.35: continue      # к краю реже - край рваный, не стенка
                wt = W0.copy()
                for (cx, cy), si in nests:
                    wt[si] *= 1 + (K['nest_k'] - 1) * math.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (0.5 * R) ** 2)
                si = rng.choice(len(srcs), p=wt / wt.sum()); obs, _, sc = srcs[si]
                ob = obs[rng.integers(len(obs))]; s = rng.uniform(*sc)
                rot = Euler((rng.normal(0, 0.06), rng.normal(0, 0.06), rng.uniform(0, 2 * np.pi)))
                mx = Matrix.Translation((x, y, -0.02)) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s * rng.uniform(0.85, 1.2), 1))
                parts.append((ob, mx))
            nm = '%s_%d' % (cn, v)
            me = _merge(nm, parts); o = bpy.data.objects.new(nm, me); c.objects.link(o)
        out[kind] = (len(c.objects), sum(len(o.data.polygons) for o in c.objects) // max(len(c.objects), 1))
    return out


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

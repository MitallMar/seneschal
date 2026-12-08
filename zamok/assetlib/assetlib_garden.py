'''assetlib_garden - группа «Цвингер-огород» библиотеки Сенешаля (05.12.2026).
Ассеты: lib_garden_beds (грядки с плетёными бортами), lib_log_hives (колоды-ульи), lib_chicken_coop (плетёный курятник),
lib_apple_tree (старая яблоня с урожаем).
Общие куски: weave - плетение по ломаной (борта, стены, изгороди), материалы огорода, капуста, лук, укроп, трава.
Яблоня - на tree_lib (копия текста из файла замка лежит рядом: build\\tree_lib.py).
Загрузка: sys.path += build; import assetlib_garden as G; G.build_garden(sc).'''
import bpy, bmesh, math, random, os
from mathutils import Vector, Matrix, noise
import assetlib as A
import assetlib_repair as R
from assetlib import MB, tube, beam, helix, stone, piece, slab, mats, new_coll, _mat_new, _straws, hay_loose_mat, _perp
from assetlib_repair import (_smooth, _attr, _ramp, _noise, add_lime, site_pad, site_ground_mat, riven_plank, hollow_log,
                             heightfield_solid, heightfield_open, set_point_attr, plate, pole, wooden_shovel, mark, preview,
                             preview_ground_holes, end_weathered_mat, swap_mat)


def _inst(c, name, cn, loc, rot=(0, 0, 0), scale=1.0):
    '''экземпляр другого ассета библиотеки (коллекции) внутри ассета'''
    src = bpy.data.collections.get(cn)
    if src is None: return None
    e = bpy.data.objects.new(name, None)
    e.instance_type = 'COLLECTION'; e.instance_collection = src; e.location = loc; e.rotation_euler = rot
    e.scale = (scale, scale, scale); e.empty_display_size = 0.2
    c.objects.link(e); return e


# ================= МАТЕРИАЛЫ ОГОРОДА =================
def soil_mat():
    '''рыхлая огородная земля: тёмный перегной, комки, по атрибуту wet - сырость, mask - край'''
    m, nt, bs = _mat_new("lib_soil_garden"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]; wet = _attr(N, "wet")
    n1 = _noise(N, L, co, 6.0, 8); n2 = _noise(N, L, co, 45.0, 6); gr = _noise(N, L, co, 300.0, 2)
    base = _ramp(N, (0.026, 0.02, 0.014), (0.068, 0.052, 0.036)); L(n1.outputs["Fac"], base.inputs[0])
    vo = N("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 38.0; L(co, vo.inputs["Vector"])
    cl = N("ShaderNodeMapRange"); cl.inputs[1].default_value = 0.35; cl.inputs[2].default_value = 0.05; L(vo.outputs["Distance"], cl.inputs[0])
    lt = N("ShaderNodeMix"); lt.data_type = 'RGBA'; lt.blend_type = 'SCREEN'; L(cl.outputs[0], lt.inputs[0]); L(base.outputs[0], lt.inputs[6]); lt.inputs[7].default_value = (0.03, 0.025, 0.018, 1)
    dk = N("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], dk.inputs[0]); L(lt.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (0.55, 0.55, 0.55, 1)
    L(dk.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.95; rg.inputs[4].default_value = 0.55; L(wet.outputs["Fac"], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(cl.outputs[0], bh.inputs[0]); bh.inputs[1].default_value = 0.8; L(n2.outputs["Fac"], bh.inputs[2])
    bh2 = N("ShaderNodeMath"); bh2.operation = 'MULTIPLY_ADD'; L(gr.outputs["Fac"], bh2.inputs[0]); bh2.inputs[1].default_value = 0.3; L(bh.outputs[0], bh2.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.006; L(bh2.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    msk = _attr(N, "mask")
    return m


def leafy_mat(name, c_base, c_tip, c_old, c_vein=None, transl=0.18, rough=0.5, spec=0.4, vein_k=0.0):
    '''лист: цвет по длине (атрибут vt: 0 у основания, 1 к концу) и по детали (piece_rnd: доля старого/желтеющего);
    по UV (U поперёк -1..1) - светлая средняя жилка и боковые жилки, если задан c_vein'''
    m, nt, bs = _mat_new(name); L = nt.links.new; N = nt.nodes.new
    vt = _attr(N, "vt"); pr = _attr(N, "piece_rnd")
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL')
    c1 = N("ShaderNodeMix"); c1.data_type = 'RGBA'; L(vt.outputs["Fac"], c1.inputs[0]); c1.inputs[6].default_value = (*c_base, 1); c1.inputs[7].default_value = (*c_tip, 1)
    om = N("ShaderNodeMapRange"); om.inputs[1].default_value = 0.72; om.inputs[2].default_value = 1.0; L(pr.outputs["Fac"], om.inputs[0])
    c2 = N("ShaderNodeMix"); c2.data_type = 'RGBA'; L(om.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[6]); c2.inputs[7].default_value = (*c_old, 1)
    col = c2.outputs[2]; hgt = None
    if c_vein:
        uv = N("ShaderNodeUVMap"); sp = N("ShaderNodeSeparateXYZ"); L(uv.outputs[0], sp.inputs[0])
        au = N("ShaderNodeMath"); au.operation = 'ABSOLUTE'; L(sp.outputs[0], au.inputs[0])
        mid = N("ShaderNodeMapRange"); mid.inputs[1].default_value = 0.0; mid.inputs[2].default_value = 0.07; mid.inputs[3].default_value = 1.0; mid.inputs[4].default_value = 0.0; L(au.outputs[0], mid.inputs[0])
        lv = N("ShaderNodeMath"); lv.operation = 'MULTIPLY_ADD'; L(au.outputs[0], lv.inputs[0]); lv.inputs[1].default_value = 0.9; L(sp.outputs[1], lv.inputs[2])
        lv2 = N("ShaderNodeMath"); lv2.operation = 'MULTIPLY'; L(lv.outputs[0], lv2.inputs[0]); lv2.inputs[1].default_value = 7.0
        sn = N("ShaderNodeMath"); sn.operation = 'FRACT'; L(lv2.outputs[0], sn.inputs[0])
        sv = N("ShaderNodeMapRange"); sv.inputs[1].default_value = 0.06; sv.inputs[2].default_value = 0.0; L(sn.outputs[0], sv.inputs[0])
        sv2 = N("ShaderNodeMath"); sv2.operation = 'MULTIPLY'; L(sv.outputs[0], sv2.inputs[0]); sv2.inputs[1].default_value = 0.7
        vm = N("ShaderNodeMath"); vm.operation = 'MAXIMUM'; L(mid.outputs[0], vm.inputs[0]); L(sv2.outputs[0], vm.inputs[1])
        c3 = N("ShaderNodeMix"); c3.data_type = 'RGBA'; L(vm.outputs[0], c3.inputs[0]); L(col, c3.inputs[6]); c3.inputs[7].default_value = (*c_vein, 1)
        col = c3.outputs[2]; hgt = vm.outputs[0]
    L(col, bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = rough; bs.inputs["Specular IOR Level"].default_value = spec
    tr = N("ShaderNodeBsdfTranslucent"); L(col, tr.inputs["Color"])
    ms = N("ShaderNodeMixShader"); ms.inputs[0].default_value = transl
    L(bs.outputs[0], ms.inputs[1]); L(tr.outputs[0], ms.inputs[2]); L(ms.outputs[0], out.inputs["Surface"])
    if hgt is not None:
        bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.4; bp.inputs["Distance"].default_value = 0.002; L(hgt, bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def cabbage_mats():
    return (leafy_mat("lib_cabbage_leaf", (0.075, 0.105, 0.075), (0.1, 0.13, 0.09), (0.2, 0.17, 0.06), c_vein=(0.24, 0.27, 0.19), transl=0.15, rough=0.45, spec=0.45),
            leafy_mat("lib_cabbage_head", (0.2, 0.25, 0.13), (0.16, 0.21, 0.11), (0.17, 0.2, 0.1), transl=0.08, rough=0.4, spec=0.45))


def onion_mats():
    leaf = leafy_mat("lib_onion_leaf", (0.06, 0.09, 0.035), (0.26, 0.21, 0.08), (0.3, 0.24, 0.12), transl=0.12, rough=0.55)
    m, nt, bs = _mat_new("lib_onion_bulb"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); pr = _attr(N, "piece_rnd")
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (60.0, 60.0, 6.0); L(tc.outputs["Object"], mp.inputs[0])
    st = _noise(N, L, mp.outputs[0], 1.0, 4)
    cr = _ramp(N, (0.15, 0.085, 0.035), (0.3, 0.19, 0.08)); L(st.outputs["Fac"], cr.inputs[0])
    dk = N("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; L(pr.outputs["Fac"], dk.inputs[0]); L(cr.outputs[0], dk.inputs[6]); dk.inputs[7].default_value = (0.7, 0.65, 0.6, 1)
    L(dk.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.6
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.001; L(st.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return leaf, m


def grass_mat():
    return leafy_mat("lib_grass_blade", (0.05, 0.075, 0.025), (0.17, 0.16, 0.07), (0.26, 0.21, 0.1), transl=0.25, rough=0.6)


def dry_stalk_mat():
    return leafy_mat("lib_dry_stalk", (0.12, 0.1, 0.06), (0.2, 0.16, 0.09), (0.09, 0.075, 0.05), transl=0.05, rough=0.75)


# ================= ПЛЕТЕНИЕ =================
def weave(c, name, M, path, height, closed=False, step=0.3, z0=0.03, rod_r=(0.007, 0.012), stake_r=(0.018, 0.026),
          top_extra=(0.03, 0.14), depth=0.3, seed=0, piece_len=(1.3, 2.4), stakes=True, mats_=None):
    '''плетень по ломаной path [(x, y)]: колья (кора) с рубленым верхом и прутья змейкой (каждый ряд - куски 1.3-2.4 м
    с тонкими концами, ряды в разбег). closed - замкнутый контур. Возвращает (колья, прутья).'''
    random.seed(seed)
    P = [Vector((p[0], p[1], 0.0)) for p in path]
    if closed: P = P + [P[0]]
    st_s = []; st_p = []; st_n = []; seg_s = [0.0]
    for i in range(len(P) - 1):
        a, b = P[i], P[i + 1]; L_ = (b - a).length; n = max(1, round(L_ / step))
        for k in range(n):
            st_p.append(a + (b - a) * (k / n)); st_s.append(seg_s[-1] + L_ * k / n)
        seg_s.append(seg_s[-1] + L_)
    if not closed: st_p.append(P[-1]); st_s.append(seg_s[-1])
    total = seg_s[-1]
    def at(s):
        s = max(0.0, min(total, s))
        for i in range(len(P) - 1):
            if s <= seg_s[i + 1] or i == len(P) - 2:
                t = (s - seg_s[i]) / max(1e-6, seg_s[i + 1] - seg_s[i]); d = (P[i + 1] - P[i]).normalized()
                # нормаль, сглаженная у углов
                d2 = d
                if t > 0.85 and i < len(P) - 2: d2 = (d + (P[i + 2] - P[i + 1]).normalized()).normalized()
                elif t < 0.15 and i > 0: d2 = (d + (P[i] - P[i - 1]).normalized()).normalized()
                elif t < 0.15 and closed and i == 0: d2 = (d + (P[-1] - P[-2]).normalized()).normalized()
                return P[i] + (P[i + 1] - P[i]) * t, Vector((-d2.y, d2.x, 0.0))
        return P[-1], Vector((0, 1, 0))
    def stake_f(s):
        if closed: s = s % total
        k = 0
        while k < len(st_s) - 1 and st_s[k + 1] <= s: k += 1
        s0 = st_s[k]; s1 = st_s[k + 1] if k + 1 < len(st_s) else (total if closed else st_s[k] + step)
        return k + (s - s0) / max(1e-6, s1 - s0)
    Mm = mats_ or [M["bark"], M["split"], M["end"]]
    sk = MB(); jit = []
    if stakes:
        up = Matrix.Rotation(math.pi / 2, 3, 'X')
        for p in st_p:
            top = height + random.uniform(*top_extra); Ls = top + depth; r = random.uniform(*stake_r)
            dx, dy = random.uniform(-0.02, 0.02), random.uniform(-0.02, 0.02)
            piece(sk, p + Vector((dx * 0.5, dy * 0.5, top - Ls / 2)), r, Ls, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (0, 1, 2),
                  tilt=0.12, detail=3, irr=0.8, rings_n=max(8, int(Ls / 0.045)), knots=random.randint(0, 1), hewn=True, rnd=random.uniform(0.75, 1.0))
    so = sk.obj(name + "_stakes", Mm, c) if stakes else None
    rm = MB(); z = z0; row = 0
    while z < height:
        rw = random.uniform(*rod_r); ph = row % 2
        s = -random.uniform(0.02, 0.15) if not closed else random.uniform(0, 0.5)
        s_end = total + random.uniform(0.02, 0.15) if not closed else s + total
        while s < s_end - 0.05:
            L_ = random.uniform(*piece_len); a_ = s; b_ = min(s_end, s + L_)
            npts = max(5, int((b_ - a_) / 0.024)); pts = []
            for i in range(npts + 1):
                ss = a_ + (b_ - a_) * i / npts; p, nn = at(ss % total if closed else ss)
                f = stake_f(ss)
                cs = math.cos(math.pi * (f + ph)); amp = (stake_r[1] + rw) * math.copysign(abs(cs) ** 0.6, cs)
                zz = z + 0.01 * math.sin(ss * 2.1 + row) + 0.005 * noise.noise(Vector((ss * 2, row, 1.0)))
                pts.append(p + nn * amp + Vector((0, 0, zz)))
            tube(rm, pts, lambda t, rw=rw: rw * (0.55 + 0.45 * math.sin(math.pi * min(1.0, t * 1.15 + 0.05)) ** 0.4), 8, 0, jitter=0.05, seed=row + s, cap=True)
            if b_ >= s_end - 1e-6: break
            s = b_ - random.uniform(0.05, 0.15)
        z += 1.4 * rw + random.uniform(0.0, 0.002); row += 1
    ro = rm.obj(name + "_rods", [M["rod"]], c)
    return so, ro


# ================= РАСТЕНИЯ =================
def _vt_layer(mb):
    return mb.bm.verts.layers.float.get("vt") or mb.bm.verts.layers.float.new("vt")


def leaf_sheet(mb, base, h, L, W, e0, droop, cup, mi, rnd, nu=7, nv=7, holes=0.0, wave=0.01, twist=0.0, petiole=0.15, seed=0.0):
    '''широкий лист (капуста, лопух): base - откуда растёт, h - горизонтальное направление, e0 - угол подъёма в начале,
    droop - насколько опускается к концу (рад), cup - выгнутость краями вверх (доля ширины), holes - доля граней-дыр'''
    h = Vector((h[0], h[1], 0)).normalized(); s = Vector((-h.y, h.x, 0)); zz = Vector((0, 0, 1))
    lay = _vt_layer(mb); B = Vector(base)
    cen = [B]; dirs = []
    for k in range(nu):
        u = (k + 0.5) / nu; e = e0 - droop * u ** 1.3
        d = h * math.cos(e) + zz * math.sin(e); dirs.append(d)
        cen.append(cen[-1] + d * (L / nu))
    grid = []
    for k in range(nu + 1):
        u = k / nu; d = dirs[min(k, nu - 1)]; up_ = s.cross(d).normalized()
        if up_.z < 0: up_ = -up_
        if u < petiole: w = W / 2 * (0.1 + 0.45 * (u / petiole) ** 2)
        else:
            uu = (u - petiole) / (1 - petiole); w = W / 2 * max(0.0, math.sin(math.pi * (0.16 + 0.84 * uu))) ** 0.6
        ang = twist * u; ss = s * math.cos(ang) + up_ * math.sin(ang)
        row = []
        for j in range(nv + 1):
            v = -1 + 2 * j / nv
            off = ss * (v * w) + up_ * (cup * w * v * v + wave * (noise.noise(Vector((v * 3.0, u * 5.0, seed))) + 0.6 * math.sin(u * 23 + seed) * abs(v) ** 2) * abs(v) ** 1.5)
            vv = mb.bm.verts.new(cen[k] + off); vv[lay] = u; row.append(vv)
        grid.append(row)
    for k in range(nu):
        for j in range(nv):
            if holes > 0 and 0 < j < nv - 1 and k > 1 and random.random() < holes: continue
            mb.face((grid[k][j], grid[k][j + 1], grid[k + 1][j + 1], grid[k + 1][j]),
                    ((-1 + 2 * j / nv, k / nu), (-1 + 2 * (j + 1) / nv, k / nu), (-1 + 2 * (j + 1) / nv, (k + 1) / nu), (-1 + 2 * j / nv, (k + 1) / nu)), mi, rnd, True)
    return cen[-1]


def cabbage(mbl, mbh, base, sc_=1.0, rnd=0.5, cut=False, holes=0.0, seed=0.0, leaves=True):
    '''кочан: голова (не у срезанной) в 4-6 кроющих листьях и розетка 10-14 широких листьев с жилками и волнистым краем;
    нижние полегли на землю и желтеют'''
    B = Vector(base); rh = random.uniform(0.07, 0.095) * sc_
    if not cut:
        lay = _vt_layer(mbh); rings = 13; segs = 24; vs = []
        zc = B.z + rh * 0.95
        for i in range(rings + 1):
            th = math.pi * i / rings; row = []
            for k in range(segs):
                ph = 2 * math.pi * k / segs; d = Vector((math.sin(th) * math.cos(ph), math.sin(th) * math.sin(ph), math.cos(th)))
                r = rh * (1 + 0.05 * abs(math.sin(ph * 2.5 + th * 3 + seed)) + 0.05 * noise.noise(d * 3 + Vector((seed, 0, 0))))
                vv = mbh.bm.verts.new(B + Vector((0, 0, rh * 0.95)) + Vector((d.x * r, d.y * r, d.z * r * 0.82))); vv[lay] = 1 - i / rings; row.append(vv)
            vs.append(row)
        for i in range(rings):
            for k in range(segs):
                k2 = (k + 1) % segs
                mbh.face((vs[i][k], vs[i][k2], vs[i + 1][k2], vs[i + 1][k]), ((k / segs, i / rings), ((k + 1) / segs, i / rings), ((k + 1) / segs, (i + 1) / rings), (k / segs, (i + 1) / rings)), 0, rnd, True)
    else:
        tube(mbh, [B, B + Vector((0, 0, 0.06 * sc_))], 0.018 * sc_, 10, 0, cap=True, rnd=rnd)
    if not leaves or mbl is None: return
    a0 = random.uniform(0, 6.3)
    if not cut:   # кроющие листья: обнимают голову снизу и с боков
        for q in range(random.randint(4, 6)):
            a = a0 + q * 2.39996 * 0.62 + random.uniform(-0.2, 0.2); h = (math.cos(a), math.sin(a))
            p0 = B + Vector((math.cos(a) * rh * 0.55, math.sin(a) * rh * 0.55, 0.01))
            leaf_sheet(mbl, p0, h, rh * random.uniform(2.0, 2.6), rh * random.uniform(2.2, 2.8), math.radians(random.uniform(70, 85)), math.radians(random.uniform(60, 110)),
                       random.uniform(0.45, 0.7), 0, random.uniform(0.0, 0.45), nu=13, nv=12, wave=0.008 * sc_, twist=random.uniform(-0.2, 0.2), petiole=0.06, seed=seed + 50 + q)
    n = random.randint(10, 14)
    for q in range(n):
        a = a0 + q * 2.39996 + random.uniform(-0.25, 0.25); inner = q / n
        h = (math.cos(a), math.sin(a))
        e0 = (math.radians(random.uniform(40, 62)) if inner > 0.5 else math.radians(random.uniform(12, 38))) if not cut else math.radians(random.uniform(10, 40))
        dr = math.radians(random.uniform(55, 100)) if inner < 0.45 else math.radians(random.uniform(30, 70))
        L = random.uniform(0.24, 0.34) * sc_ * (0.85 if inner > 0.6 else 1.0); W = L * random.uniform(0.85, 1.05)
        lrnd = random.uniform(0.0, 0.55) if inner > 0.35 else random.uniform(0.35, 1.0)
        leaf_sheet(mbl, B + Vector((math.cos(a) * 0.03, math.sin(a) * 0.03, 0.02 + 0.03 * inner)) * sc_, h, L, W, e0, dr, random.uniform(0.18, 0.4), 0, lrnd,
                   nu=14, nv=12, holes=0.0, wave=0.022 * sc_, twist=random.uniform(-0.35, 0.35), seed=seed + q)


def cut_head(mbh, mbl, base, rnd=0.3):
    '''срезанный кочан, лежит на боку: голова и 3-4 кроющих листа, кочерыжка'''
    B = Vector(base); rh = random.uniform(0.075, 0.09); a = random.uniform(0, 6.3)
    lay = _vt_layer(mbh); vs = []; rings, segs = 13, 24
    ax = Vector((math.cos(a), math.sin(a), 0.25)).normalized(); X = _perp(ax); Y = ax.cross(X); C = B + Vector((0, 0, rh * 0.9))
    for i in range(rings + 1):
        th = math.pi * i / rings; row = []
        for k in range(segs):
            ph = 2 * math.pi * k / segs; r = rh * (1 + 0.05 * noise.noise(Vector((th * 2, ph * 2, a))))
            p = C + (X * math.cos(ph) * math.sin(th) + Y * math.sin(ph) * math.sin(th)) * r + ax * math.cos(th) * r * 0.85
            vv = mbh.bm.verts.new(p); vv[lay] = 1 - i / rings; row.append(vv)
        vs.append(row)
    for i in range(rings):
        for k in range(segs):
            k2 = (k + 1) % segs
            mbh.face((vs[i][k], vs[i][k2], vs[i + 1][k2], vs[i + 1][k]), ((k / segs, i / rings), ((k + 1) / segs, i / rings), ((k + 1) / segs, (i + 1) / rings), (k / segs, (i + 1) / rings)), 0, rnd, True)
    tube(mbh, [C - ax * rh * 0.8, C - ax * rh * 1.25], 0.017, 10, 0, cap=True, rnd=0.9)
    for q in range(random.randint(3, 4)):
        b = random.uniform(0, 6.3); d = (X * math.cos(b) + Y * math.sin(b))
        p0 = C - ax * rh * 0.7 + d * rh * 0.4
        hh = (ax + d * 0.3); hh.z = 0
        leaf_sheet(mbl, p0, (hh.x, hh.y) if hh.length > 1e-3 else (1, 0), rh * 2.2, rh * 2.4, math.radians(30), math.radians(40), 0.55, 0, random.uniform(0.2, 0.7), nu=12, nv=11, wave=0.008, seed=b)


def onion(mbb, mbl, base, rnd=0.5, pulled=False, lying_dir=None):
    '''луковица: в земле наполовину (или выдернута и лежит), шейка и 3-5 трубчатых листьев, полёгших и пожелтевших к концам'''
    B = Vector(base); r = random.uniform(0.026, 0.042); lay = _vt_layer(mbl)
    if pulled:
        d = Vector(lying_dir or (1, 0, 0)).normalized(); up = Vector((0, 0, 1))
        stone(mbb, B + Vector((0, 0, r * 0.85)), (r * 2.0, r * 1.9, r * 1.8), math.atan2(d.y, d.x), 0, rough=0.06, roundness=0.92, cuts=4)
        tube(mbb, [B + Vector((0, 0, r * 0.85)) - d * r * 0.9, B + Vector((0, 0, r * 0.6)) - d * (r * 1.4)], 0.004, 6, 0, cap=True)
        neck = B + Vector((0, 0, r * 0.85)) + d * r * 0.9
        for q in range(random.randint(3, 5)):
            sd = Vector((-d.y, d.x, 0)) * random.uniform(-0.25, 0.25)
            pts = []
            for i in range(9):
                pp = neck + (d + sd) * (i * 0.04); pp.z = max(B.z + 0.005, neck.z - i * 0.012); pts.append(pp)
            rings = tube(mbl, pts, lambda t: 0.0045 * (1 - 0.6 * t), 8, 0, cap=True, rnd=random.uniform(0.5, 1.0))
            for i, (ring, rr) in enumerate(rings):
                for v in ring: v[lay] = 0.4 + 0.6 * i / max(1, len(rings) - 1)
        return
    stone(mbb, B + Vector((0, 0, -r * 0.62)), (r * 2.0, r * 2.0, r * 1.75), random.uniform(0, 6.3), 0, rough=0.06, roundness=0.92, cuts=4)
    tube(mbb, [B + Vector((0, 0, r * 0.1)), B + Vector((0, 0, r * 0.5))], lambda t: r * 0.3 * (1 - 0.45 * t), 8, 0, cap=True)
    neck = B + Vector((0, 0, r * 0.5))
    for q in range(random.randint(3, 5)):
        a = random.uniform(0, 6.3); d = Vector((math.cos(a), math.sin(a), 0)); fallen = random.random() < 0.7
        Ln = random.uniform(0.22, 0.38); pts = []; p = neck.copy(); e = math.radians(random.uniform(60, 85))
        for i in range(10):
            t = i / 9
            pts.append(p.copy())
            ee = e - (math.radians(random.uniform(70, 110)) * t ** 1.5 if fallen else math.radians(20) * t)
            p = p + (d * math.cos(ee) + Vector((0, 0, math.sin(ee)))) * (Ln / 9)
            if p.z < B.z + 0.006: p.z = B.z + 0.006
        rings = tube(mbl, pts, lambda t: 0.005 * (1 - 0.55 * t), 8, 0, cap=True, rnd=random.uniform(0.3, 1.0) if fallen else random.uniform(0.0, 0.5))
        for i, (ring, rr) in enumerate(rings):
            for v in ring: v[lay] = (0.15 if fallen else 0.0) + (0.85 if fallen else 0.5) * i / max(1, len(rings) - 1)


def umbel_stalk(mb, base, H, rnd=0.5, lean=None):
    '''сухой зонтик (укроп на семена): стебель, 10-16 лучей, на концах - зонтички-семена'''
    B = Vector(base); lay = _vt_layer(mb)
    ln = Vector(lean or (random.uniform(-0.18, 0.18), random.uniform(-0.18, 0.18), 1.0)).normalized()
    pts = [B + ln * (H * i / 8) + Vector((0.012 * math.sin(i * 1.7 + rnd * 9), 0.012 * math.cos(i * 1.3), 0)) for i in range(9)]
    rings = tube(mb, pts, lambda t: 0.0075 * (1 - 0.55 * t), 6, 0, cap=True, rnd=rnd)
    for i, (ring, rr) in enumerate(rings):
        for v in ring: v[lay] = i / 8
    def umbel(top, sz):
        n = random.randint(9, 15)
        for q in range(n):
            a = 2 * math.pi * q / n + random.uniform(-0.2, 0.2); el = math.radians(random.uniform(20, 55)); Lr = random.uniform(0.6, 1.0) * sz
            e = top + (Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))) * Lr
            tube(mb, [top, (top + e) / 2 + Vector((0, 0, 0.008)), e], 0.0014, 4, 0, cap=False, rnd=rnd)
            for k in range(5):
                b = random.uniform(0, 6.3); rr_ = random.uniform(0.004, 0.016) * sz / 0.1
                stone(mb, e + Vector((math.cos(b) * rr_, math.sin(b) * rr_, 0.003)), (0.006, 0.005, 0.0035), b, 0, rough=0.2, roundness=0.5, cuts=1)
    umbel(pts[-1], random.uniform(0.08, 0.12))
    for k in range(random.randint(1, 3)):
        i = random.randint(4, 6); a = random.uniform(0, 6.3); Ls = H * random.uniform(0.22, 0.35)
        e = pts[i] + Vector((math.cos(a) * 0.5, math.sin(a) * 0.5, 0.85)).normalized() * Ls
        tube(mb, [pts[i], (pts[i] + e) / 2 + Vector((0, 0, 0.02)), e], lambda t: 0.004 * (1 - 0.5 * t), 5, 0, cap=True, rnd=rnd)
        umbel(e, random.uniform(0.05, 0.08))


def grass_tuft(mb, base, n=12, H=0.25, spread=0.05, rnd=None, dry=0.3):
    '''пучок травы: n листьев-лент, изогнутых; dry - доля сухих (piece_rnd высокий)'''
    B = Vector(base); lay = _vt_layer(mb)
    for q in range(n):
        a = random.uniform(0, 6.3); d = Vector((math.cos(a), math.sin(a), 0))
        p0 = B + d * random.uniform(0, spread); h_ = H * random.uniform(0.5, 1.2)
        e0 = math.radians(random.uniform(60, 88)); bend = math.radians(random.uniform(20, 80))
        w = random.uniform(0.003, 0.006); pts = [p0]; p = p0.copy()
        for i in range(6):
            t = (i + 1) / 6; e = e0 - bend * t ** 1.4
            p = p + (d * math.cos(e) + Vector((0, 0, math.sin(e)))) * (h_ / 6); pts.append(p.copy())
        side = Vector((-d.y, d.x, 0)); vs = []
        for i, pp in enumerate(pts):
            ww = w * (1 - 0.85 * i / 6)
            v1 = mb.bm.verts.new(pp - side * ww); v2 = mb.bm.verts.new(pp + side * ww); v1[lay] = i / 6; v2[lay] = i / 6; vs.append((v1, v2))
        rr = random.uniform(0.75, 1.0) if random.random() < dry else random.uniform(0.0, 0.6)
        for i in range(6):
            mb.face((vs[i][0], vs[i][1], vs[i + 1][1], vs[i + 1][0]), ((0, i / 6), (1, i / 6), (1, (i + 1) / 6), (0, (i + 1) / 6)), 0, rr if rnd is None else rnd, True)


# ================= ГРЯДКИ =================
def raised_bed(c, name, M, cx, cy, Lx, Wy, hb=0.26, soil_top=0.2, seed=0, furrows=0, dug=False):
    '''гряда в плетёном борту: борт по прямоугольнику, внутри рыхлая земля горбом (furrows - борозды вдоль x, dug - вскопано комьями)'''
    random.seed(seed); off = Vector((random.uniform(0, 30), random.uniform(0, 30), seed * 1.7))
    hx, hy = Lx / 2, Wy / 2
    path = [(cx - hx, cy - hy), (cx + hx, cy - hy), (cx + hx, cy + hy), (cx - hx, cy + hy)]
    weave(c, name + "_border", M, path, hb, closed=True, step=0.28, z0=0.02, rod_r=(0.007, 0.011), stake_r=(0.017, 0.024), top_extra=(0.02, 0.1), depth=0.25, seed=seed)
    def zf(x, y):
        u = (x - cx) / hx; v = (y - cy) / hy
        z = soil_top - 0.04 * (u * u) ** 3 - 0.035 * v * v + 0.008 * noise.noise(Vector((x * 4, y * 4, 0)) + off) + 0.004 * noise.noise(Vector((x * 14, y * 14, 0)) + off)
        if furrows:
            z += 0.018 * math.cos(v * math.pi * furrows) * (1 - abs(v) ** 4)
        if dug:
            dd, _p = noise.voronoi(Vector((x * 9, y * 9, 0)) + off)
            z += 0.025 * (1 - min(1.0, dd[0] * 1.6)) + 0.01 * noise.noise(Vector((x * 20, y * 20, 2)) + off)
        return z
    so = heightfield_solid(name + "_soil", cx - hx - 0.01, cx + hx + 0.01, cy - hy - 0.01, cy + hy + 0.01, 0.02, zf, 0.0, [soil_mat()], c,
                           attrs={"wet": lambda x, y: max(0.0, 0.35 + 0.4 * noise.noise(Vector((x * 2, y * 2, 4)) + off))})
    return zf


def garden_beds(sc, seed=111, name="lib_garden_beds"):
    '''огород в цвингере: три гряды 3.2 x 1 м в плетёных бортах вдоль x, между ними тропы 0.4 м.
    Гряда -y - капуста (12 кочанов, два срезаны, листья с дырками), средняя - лук (полёг, часть выдернута и сохнет на гряде),
    +y - вскопанная под зиму, сухие зонтики укропа на семена, лопата в земле. Сорная трава у бортов, солома и следы на тропах,
    корзина Poly Haven с кочанами. Точка вставки - центр, ~3.6 x 4.2 м.'''
    random.seed(seed); c = new_coll(name, sc); M = mats()
    Lx, Wy, gap = 3.2, 1.0, 0.42
    ys = [-(Wy + gap), 0.0, (Wy + gap)]
    z_cab = raised_bed(c, name + "_bed1", M, 0.0, ys[0], Lx, Wy, seed=seed + 1, furrows=0)
    z_oni = raised_bed(c, name + "_bed2", M, 0.0, ys[1], Lx, Wy, seed=seed + 2, furrows=3)
    z_dug = raised_bed(c, name + "_bed3", M, 0.0, ys[2], Lx, Wy, seed=seed + 3, dug=True)
    LM, HM = cabbage_mats(); OL, OB = onion_mats(); GM = grass_mat(); DM = dry_stalk_mat()
    # капуста: два ряда по 6
    cl = MB(); ch = MB()
    for r_ in (-0.24, 0.24):
        for k in range(6):
            x = -Lx / 2 + 0.3 + k * (Lx - 0.6) / 5 + random.uniform(-0.04, 0.04); y = ys[0] + r_ + random.uniform(-0.04, 0.04)
            cut = (k, r_) in ((2, -0.24), (4, 0.24))
            cabbage(cl, ch, (x, y, z_cab(x, y) - 0.005), sc_=random.uniform(0.9, 1.15), rnd=random.random(), cut=cut, seed=k * 3 + r_ * 10)
    cl.obj(name + "_cabbage_leaves", [LM], c); ch.obj(name + "_cabbage_heads", [HM], c)
    # лук: 4 ряда, часть выдернута
    ob = MB(); ol = MB()
    for r_ in (-0.33, -0.11, 0.11, 0.33):
        x = -Lx / 2 + 0.15
        while x < Lx / 2 - 0.15:
            y = ys[1] + r_ + random.uniform(-0.025, 0.025)
            if random.random() < 0.88:
                pulled = random.random() < 0.18
                onion(ob, ol, (x, y, z_oni(x, y) - (0.0 if pulled else 0.01)), rnd=random.random(), pulled=pulled, lying_dir=(random.uniform(-1, 1), random.uniform(-0.3, 0.3), 0))
            x += random.uniform(0.11, 0.16)
    ob.obj(name + "_onion_bulbs", [OB], c); ol.obj(name + "_onion_leaves", [OL], c)
    # вскопанная гряда: сухие зонтики укропа, ботва, лопата
    dm = MB()
    for k in range(9):
        x = random.uniform(-Lx / 2 + 0.2, -0.3); y = ys[2] + random.uniform(-0.35, 0.35)
        umbel_stalk(dm, (x, y, z_dug(x, y) - 0.02), random.uniform(0.45, 0.85), rnd=random.uniform(0.6, 1.0))
    dm.obj(name + "_dill", [DM], c)
    tops = MB()
    for _ in range(10):
        x = random.uniform(0.0, Lx / 2 - 0.2); y = ys[2] + random.uniform(-0.38, 0.38)
        leaf_sheet(tops, (x, y, z_dug(x, y) + 0.01), (random.uniform(-1, 1), random.uniform(-1, 1)), random.uniform(0.12, 0.2), 0.08, math.radians(10), math.radians(25), 0.1, 0,
                   random.uniform(0.75, 1.0), nu=5, nv=4, holes=0.15, wave=0.01, seed=x)
    tops.obj(name + "_dead_leaves", [LM], c)
    sw = MB(); si = MB(); ax = Vector((-0.45, 0.25, 1.0)).normalized()
    sb = Vector((0.9, ys[2] + 0.1, 0.0)); sb.z = z_dug(sb.x, sb.y) - 0.15
    R.wooden_shovel(sw, si, sb, ax, (1.0, 0.3, 0.0), rnd=0.85)
    shv = sw.obj(name + "_spade", [M["bark"], M["split"], M["end"]], c); si.obj(name + "_spade_iron", [M["iron"]], c)
    set_point_attr(shv, "worn", lambda co: _smooth(0.85, 1.2, (co - sb).dot(ax)) * 0.8)
    # сорная трава у бортов и на тропах, срезанные кочаны и солома
    gm = MB()
    for _ in range(70):
        side = random.choice((-1, 1)); bi = random.randint(0, 2)
        if random.random() < 0.6:
            x = random.uniform(-Lx / 2 - 0.05, Lx / 2 + 0.05); y = ys[bi] + side * (Wy / 2 + random.uniform(0.03, 0.09))
        else:
            x = side * (Lx / 2 + random.uniform(0.03, 0.12)); y = ys[bi] + random.uniform(-Wy / 2, Wy / 2)
        grass_tuft(gm, (x, y, 0.0), n=random.randint(6, 14), H=random.uniform(0.12, 0.32), spread=0.04, dry=0.35)
    for _ in range(14):
        bi = random.randint(0, 2); x = random.uniform(-Lx / 2 + 0.1, Lx / 2 - 0.1); y = ys[bi] + random.uniform(-0.4, 0.4); zf = (z_cab, z_oni, z_dug)[bi]
        grass_tuft(gm, (x, y, zf(x, y) - 0.005), n=random.randint(4, 8), H=random.uniform(0.08, 0.18), spread=0.02, dry=0.2)
    gm.obj(name + "_weeds", [GM], c)
    hy = MB()
    for y0 in (ys[0] + Wy / 2 + gap / 2, ys[1] + Wy / 2 + gap / 2):
        _straws(hy, (0.0, y0), (1.1, 0.07), 380, 0.007, 0, lmin=0.04, lmax=0.2)
    hy.obj(name + "_straw", [hay_loose_mat()], c)
    # земля вокруг: тропы, следы
    prints = []
    for y0 in (ys[0] + Wy / 2 + gap / 2, ys[1] + Wy / 2 + gap / 2):
        for k in range(8):
            prints.append((-1.4 + k * 0.38 + random.uniform(-0.05, 0.05), y0 + (0.07 if k % 2 else -0.07), random.choice((0.0, math.pi)) + random.uniform(-0.2, 0.2)))
    for k in range(6):
        prints.append((-Lx / 2 - 0.3, random.uniform(-1.6, 1.6), math.pi / 2 + random.uniform(-0.3, 0.3)))
    site_pad(c, name + "_ground", Lx + 1.4, 3 * Wy + 2 * gap + 1.0, seed + 9, prints=prints,
             wet=[(0.4, ys[0] + Wy / 2 + gap / 2, 0.3, 0.4), (-0.9, ys[1] + Wy / 2 + gap / 2, 0.25, 0.35)], step=0.03)
    _inst(c, name + "_basket", "lib_ph_wicker_basket_01", (Lx / 2 + 0.35, ys[0] + 0.15, 0.0), (0, 0, 0.4))
    hb = MB(); hl_ = MB()
    for (x, y) in ((Lx / 2 + 0.3, ys[0] - 0.3), (Lx / 2 + 0.55, ys[0] - 0.12)):
        cut_head(hb, hl_, (x, y, 0.0), rnd=random.uniform(0.1, 0.4))
    hb.obj(name + "_cut_heads", [HM], c); hl_.obj(name + "_cut_heads_leaves", [LM], c)
    return c


# ================= УЛЬИ-КОЛОДЫ =================
def dark_mat():
    m, nt, bs = _mat_new("lib_hole_dark")
    bs.inputs["Base Color"].default_value = (0.006, 0.005, 0.004, 1); bs.inputs["Roughness"].default_value = 0.95
    return m


def straw_ends_mat():
    """срез соломы (свес кровли, край шапки): трубочки стеблей - светлые кольца с тёмной серединой, тёмные щели"""
    m, nt, bs = _mat_new("lib_straw_ends"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    dis = _noise(N, L, co, 30.0, 3)
    vm = N("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'; L(dis.outputs["Color"], vm.inputs[0]); vm.inputs[1].default_value = (0.004, 0.004, 0.004); L(co, vm.inputs[2])
    vo = N("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 190.0; L(vm.outputs[0], vo.inputs["Vector"])
    ve = N("ShaderNodeTexVoronoi"); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs["Scale"].default_value = 190.0; L(vm.outputs[0], ve.inputs["Vector"])
    hole = N("ShaderNodeMapRange"); hole.inputs[1].default_value = 0.1; hole.inputs[2].default_value = 0.2; hole.inputs[3].default_value = 1.0; hole.inputs[4].default_value = 0.0; L(vo.outputs["Distance"], hole.inputs[0])
    gap = N("ShaderNodeMapRange"); gap.inputs[1].default_value = 0.0; gap.inputs[2].default_value = 0.07; gap.inputs[3].default_value = 1.0; gap.inputs[4].default_value = 0.0; L(ve.outputs["Distance"], gap.inputs[0])
    dk = N("ShaderNodeMath"); dk.operation = 'MAXIMUM'; L(hole.outputs[0], dk.inputs[0]); L(gap.outputs[0], dk.inputs[1])
    cr = _ramp(N, (0.075, 0.062, 0.04), (0.19, 0.155, 0.095)); L(vo.outputs["Color"], cr.inputs[0])
    n2 = _noise(N, L, co, 6.0, 4)
    cm = N("ShaderNodeMix"); cm.data_type = 'RGBA'; cm.blend_type = 'MULTIPLY'; L(n2.outputs["Fac"], cm.inputs[0]); L(cr.outputs[0], cm.inputs[6]); cm.inputs[7].default_value = (0.55, 0.55, 0.5, 1)
    mx = N("ShaderNodeMix"); mx.data_type = 'RGBA'; L(dk.outputs[0], mx.inputs[0]); L(cm.outputs[2], mx.inputs[6]); mx.inputs[7].default_value = (0.015, 0.012, 0.008, 1)
    L(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
    iv = N("ShaderNodeMath"); iv.operation = 'SUBTRACT'; iv.inputs[0].default_value = 1.0; L(dk.outputs[0], iv.inputs[1])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.7; bp.inputs["Distance"].default_value = 0.003; L(iv.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def straw_strand_mat():
    """отдельные соломины (бахрома, пучки): тон старой соломы по piece_rnd"""
    m, nt, bs = _mat_new("lib_straw_strand"); L = nt.links.new; N = nt.nodes.new
    pr = _attr(N, "piece_rnd"); cr = N("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (0.06, 0.05, 0.032, 1); e[1].color = (0.22, 0.18, 0.11, 1); x = e.new(0.55); x.color = (0.14, 0.115, 0.072, 1)
    L(pr.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.65
    return m


def straw_fringe(mb, edge, n_per_m=750, L=(0.025, 0.11), r=0.0017, mi=0, inset=0.04, droop=0.45, spread=0.22, lie=0.0):
    """бахрома соломин по краю кровли или шапки: edge - [(низ, верх, направление соломы)] вдоль края"""
    segl = []; tot = 0.0
    for k in range(len(edge) - 1):
        a = (edge[k][0] + edge[k][1]) / 2; b = (edge[k + 1][0] + edge[k + 1][1]) / 2; l = (b - a).length; segl.append(l); tot += l
    n = int(tot * n_per_m); cum = [0.0]
    for l in segl: cum.append(cum[-1] + l)
    import bisect
    for _ in range(n):
        u = random.uniform(0, tot); k = min(len(segl) - 1, max(0, bisect.bisect_right(cum, u) - 1)); t = (u - cum[k]) / max(segl[k], 1e-6)
        pb = edge[k][0].lerp(edge[k + 1][0], t); pt = edge[k][1].lerp(edge[k + 1][1], t); d = edge[k][2].lerp(edge[k + 1][2], t).normalized()
        nr = pt - pb; nr = nr.normalized() if nr.length > 1e-6 else Vector((0, 0, 1))
        t1 = d.cross(nr); t1 = t1.normalized() if t1.length > 1e-6 else _perp(d)
        base = pb.lerp(pt, lie + (1 - lie) * random.uniform(0.0, 1.0) ** 0.7) - d * inset
        Lr = random.uniform(*L) * (1.6 if random.random() < 0.06 else 1.0)
        dd = (d + t1 * random.gauss(0, spread) + nr * random.gauss(0, spread * 0.3)).normalized()
        tip = base + dd * (Lr + inset); tip.z -= droop * Lr * random.uniform(0.2, 0.8)
        mid = base.lerp(tip, 0.5) - Vector((0, 0, droop * Lr * 0.15))
        tube(mb, [base, mid, tip], lambda tt: r * (1 - 0.45 * tt), 3, mi, cap=False, rnd=random.random(), smooth=True)


def straw_tuft(mb, apex, n=70, L=(0.05, 0.14), r=0.0017, mi=0):
    """пучок соломы на макушке шапки"""
    A_ = Vector(apex)
    for _ in range(n):
        a = random.uniform(0, 6.3); el = math.radians(random.uniform(25, 85)); Lr = random.uniform(*L)
        d = Vector((math.cos(a) * math.cos(el), math.sin(a) * math.cos(el), math.sin(el)))
        b = A_ - Vector((0, 0, 0.04)) + Vector((random.gauss(0, 0.01), random.gauss(0, 0.01), 0)); tip = b + d * Lr; tip.z -= Lr * 0.25 * (1 - math.sin(el))
        tube(mb, [b, b.lerp(tip, 0.5) + Vector((0, 0, 0.01)), tip], lambda tt: r * (1 - 0.4 * tt), 3, mi, cap=False, rnd=random.random(), smooth=True)


def straw_cap_full(th, fr, rp, center, R, H, rnd=0.5, thick=0.075):
    """соломенная шапка целиком: тело (th: 0 - солома, 1 - срез), бахрома по краю и пучок на макушке (fr), перевязка жгутом у макушки (rp)"""
    edge, apex = thatch_cap(th, center, R, H, 0, 1, rnd=rnd, thick=thick)
    straw_fringe(fr, edge, n_per_m=700, L=(0.012, 0.05), droop=0.12, spread=0.1, inset=0.03, lie=0.35)
    straw_tuft(fr, apex, n=int(60 + 60 * R))
    C = Vector(center); t = 0.13; zt = H * (1 - t) ** 1.12; rr = R * t ** 0.9 + 0.006
    tube(rp, [C + Vector((math.cos(2 * math.pi * k / 40) * rr, math.sin(2 * math.pi * k / 40) * rr, zt + 0.004 * math.sin(k))) for k in range(41)], 0.008, 8, 0, cap=False)


def thatch_cap(mb, center, R, H, mi=0, mi_end=1, rnd=None, segs=110, rings=28, hem=0.045, thick=0.075, course=0.15):
    """соломенная шапка-конус: снаружи уступы слоёв, свес срезан наискось (на срезе - концы стеблей, материал mi_end),
    толщина thick; возвращает край для бахромы [(внутр, наружн, направление)] и точку макушки"""
    C = Vector(center); rnd = random.random() if rnd is None else rnd; off = Vector((rnd * 13, rnd * 7, 3.0))
    sl = math.hypot(R, H); out = []; inn = []; t0 = 0.03
    for i in range(rings + 1):
        t = t0 + (1 - t0) * i / rings; ro = []; ri = []
        for k in range(segs):
            a = 2 * math.pi * k / segs; d = Vector((math.cos(a), math.sin(a), 0))
            s = t * sl; cf = (s % course) / course
            r = R * t ** 0.9 * (1 + 0.045 * noise.noise(d * 2 + off) + 0.015 * noise.noise(d * 9 + off)) + 0.012 * cf ** 3 * t
            z = H * (1 - t) ** 1.12 + 0.012 * noise.noise(d * 5 + Vector((0, 0, t * 3)) + off)
            po = C + d * r + Vector((0, 0, z))
            sd = (d * R - Vector((0, 0, H))).normalized()          # вниз по скату
            nn = (d * H + Vector((0, 0, R))).normalized()          # наружу от ската
            if i == rings:   # свес: скат продолжается без загиба, край рваный, срез поперёк ската
                po = po + sd * (hem * (0.4 + 0.6 * abs(noise.noise(d * 7 + off))) + 0.01 * noise.noise(d * 31 + off))
            pi_ = po - nn * thick
            ro.append(mb.bm.verts.new(po)); ri.append(mb.bm.verts.new(pi_))
        out.append(ro); inn.append(ri)
    apo = mb.bm.verts.new(C + Vector((0, 0, H * (1 - t0) ** 0.2 + 0.01))); api = mb.bm.verts.new(C + Vector((0, 0, H - thick * 1.4)))
    for i in range(rings):
        for k in range(segs):
            k2 = (k + 1) % segs; u0 = k / segs * 2 * math.pi * R; u1 = (k + 1) / segs * 2 * math.pi * R; v0 = i / rings * sl; v1 = (i + 1) / rings * sl
            mb.face((out[i][k], out[i][k2], out[i + 1][k2], out[i + 1][k]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), mi, rnd, True)
            mb.face((inn[i][k2], inn[i][k], inn[i + 1][k], inn[i + 1][k2]), ((u1, v0), (u0, v0), (u0, v1), (u1, v1)), mi, rnd, True)
    for k in range(segs):
        k2 = (k + 1) % segs
        mb.face((apo, out[0][k], out[0][k2]), ((0, 0), (0.01, 0.01), (0.02, 0)), mi, rnd, True)
        mb.face((api, inn[0][k2], inn[0][k]), ((0, 0), (0.01, 0.01), (0.02, 0)), mi, rnd, True)
        mb.face((out[-1][k], out[-1][k2], inn[-1][k2], inn[-1][k]), ((k * 0.02, 0), ((k + 1) * 0.02, 0), ((k + 1) * 0.02, 0.05), (k * 0.02, 0.05)), mi_end, rnd, False)
    edge = []
    for k in list(range(segs)) + [0]:
        po = out[-1][k].co.copy(); pi_ = inn[-1][k].co.copy(); d = Vector((po.x - C.x, po.y - C.y, 0)).normalized()
        edge.append((pi_, po, (d * R - Vector((0, 0, H))).normalized()))
    return edge, apo.co.copy()


def hive_lid(wd, C, R, yaw, n=2, rnd=0.9):
    """крышка колоды: n колотых плах поперёк с напуском, сверху планка на деревянных нагелях; возвращает z верха"""
    Rz = Matrix.Rotation(yaw, 3, 'Z'); X = Rz @ Vector((1, 0, 0)); Yv = Rz @ Vector((0, 1, 0)); Z = Vector((0, 0, 1)); C = Vector(C)
    W = 2 * R + 0.1; w = W / n; t = 0.034
    for k in range(n):
        yo = -W / 2 + w * (k + 0.5) + random.uniform(-0.01, 0.01)
        a = C + Yv * yo - X * (R + random.uniform(0.04, 0.08)) + Z * (t / 2); b = C + Yv * yo + X * (R + random.uniform(0.04, 0.08)) + Z * (t / 2 + random.uniform(-0.004, 0.004))
        riven_plank(wd, a, b, (0, 0, 1), w=w * 0.97, t=t, mis=(1, 1, 2), rnd=rnd + random.uniform(-0.05, 0.05), wedge=0.25, irr=0.8, nw=9, rings=26, bow=0.4)
    zb = t + 0.014
    riven_plank(wd, C - Yv * (W / 2 - 0.03) + Z * zb, C + Yv * (W / 2 - 0.03) + Z * zb, (0, 0, 1), w=0.075, t=0.026, mis=(1, 1, 2), rnd=rnd, wedge=0.2, irr=0.6, nw=6, rings=20, bow=0.3)
    for k in range(n):
        yo = -W / 2 + w * (k + 0.5); p = C + Yv * yo + Z * (zb + 0.016)
        tube(wd, [p + Z * 0.004, p - Z * 0.05], 0.007, 10, 2, cap=True, rnd=0.95)
    return C.z + zb + 0.013


def log_hive(wd, rd, dk, st, base, R, H, yaw, roof, seed, lid_n=2, perch='peg'):
    """колода-улей стоймя на камнях: бревно с корой, торцы ровные; спереди (по -y после поворота yaw) должея - колотая плаха
    на клиньях, два обруча из прутьев; леток в нижней трети должеи, под ним присадочная палочка ('peg') или щепка ('chip');
    крышка из колотых плах с планкой; roof='straw' - поверх крышки соломенная шапка (её строит вызывающий)"""
    random.seed(seed); B = Vector(base); Rz = Matrix.Rotation(yaw, 3, 'Z'); fwd = Rz @ Vector((0, -1, 0)); side = Rz @ Vector((1, 0, 0))
    Z = Vector((0, 0, 1)); z0 = 0.1
    for k in range(3):
        a = yaw + k * 2.1 + random.uniform(-0.3, 0.3)
        stone(st, B + Vector((math.cos(a) * R * 0.55, math.sin(a) * R * 0.55, 0.04)), (R * 1.1, R * 0.9, 0.12), a, 0, rough=0.2, roundness=0.3, cuts=5)
    up = Matrix.Rotation(math.pi / 2, 3, 'X')
    wd.bm.verts.ensure_lookup_table(); n0 = len(wd.bm.verts)
    piece(wd, B + Vector((0, 0, z0 + H / 2)), R, H, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (0, 1, 2), tilt=0.006, detail=7, irr=0.9,
          knots=random.randint(2, 4), rings_n=max(30, int(H / 0.022)), hewn=False, rnd=random.uniform(0.8, 1.0))
    wd.bm.verts.ensure_lookup_table()
    za, zb = z0 + H * 0.12, z0 + H * 0.84
    # должея ложится на самое выступающее место бревна в своей полосе (наплывы и сучки не протыкают плаху)
    front = max([(v.co - B).dot(fwd) for v in wd.bm.verts[n0:] if za - 0.02 < v.co.z < zb + 0.02 and abs((v.co - B).dot(side)) < R * 0.5] or [R])
    tp = 0.036; pc = B + fwd * (front + tp / 2 + 0.003); fz = front + tp + 0.003
    riven_plank(wd, pc + Z * za, pc + Z * zb, fwd, w=R * 0.78, t=tp, mis=(1, 1, 2), rnd=random.uniform(0.82, 1.0), wedge=0.3, irr=0.5, nw=9, rings=40)
    for zz in (za + 0.08, zb - 0.08):
        for sg in (-1, 1):
            p = B + fwd * (fz - 0.012) + side * sg * R * 0.44 + Z * zz
            beam(wd, p - fwd * 0.01, p + fwd * 0.035, 0.025, 0.04, 1, up=(0, 0, 1), rnd=random.uniform(0.82, 0.98))
    # обвязка: верёвка в три витка вплотную на каждом поясе; витки ложатся по живой поверхности бревна и через должею
    wd.bm.verts.ensure_lookup_table(); vs_ = wd.bm.verts[n0:]; rr = 0.0062; nb = 120; a0 = math.atan2(-fwd.y, -fwd.x)
    for zz in (z0 + H * 0.27 + 0.12, zb - 0.2):
        prof = [0.0] * nb
        for v in vs_:
            if abs(v.co.z - zz) < 0.03:
                q = v.co - B; k = int(((math.atan2(q.y, q.x) - a0) % (2 * math.pi)) / (2 * math.pi) * nb) % nb
                prof[k] = max(prof[k], math.hypot(q.x, q.y))
        med = sorted(x for x in prof if x > 0)[len([x for x in prof if x > 0]) // 2]
        for k in range(nb):
            ak = a0 + 2 * math.pi * (k + 0.5) / nb; dvk = Vector((math.cos(ak), math.sin(ak), 0))
            front = dvk.dot(fwd) > 0.75
            if prof[k] == 0: prof[k] = med
            if not front: prof[k] = min(prof[k], med * 1.05)    # сучок у пояса верёвка обходит не выше
        # натянутая верёвка идёт по выпуклой оболочке сечения
        P2 = [(prof[k] * math.cos(2 * math.pi * (k + 0.5) / nb), prof[k] * math.sin(2 * math.pi * (k + 0.5) / nb)) for k in range(nb)]
        P2 = sorted(set(P2))
        def cr(o, a_, b_): return (a_[0] - o[0]) * (b_[1] - o[1]) - (a_[1] - o[1]) * (b_[0] - o[0])
        lo = []; up_ = []
        for q in P2:
            while len(lo) >= 2 and cr(lo[-2], lo[-1], q) <= 0: lo.pop()
            lo.append(q)
        for q in reversed(P2):
            while len(up_) >= 2 and cr(up_[-2], up_[-1], q) <= 0: up_.pop()
            up_.append(q)
        hull = lo[:-1] + up_[:-1]
        def ray(th):
            dx, dy = math.cos(th), math.sin(th); best = 0.0
            for i in range(len(hull)):
                (x1, y1), (x2, y2) = hull[i], hull[(i + 1) % len(hull)]
                den = dx * (y2 - y1) - dy * (x2 - x1)
                if abs(den) < 1e-12: continue
                t_ = (x1 * (y2 - y1) - y1 * (x2 - x1)) / den; u_ = (x1 * dy - y1 * dx) / den
                if t_ > 0 and -1e-6 <= u_ <= 1 + 1e-6: best = max(best, t_)
            return best
        p3 = [ray(2 * math.pi * (k + 0.5) / nb) for k in range(nb)]
        turns = 3; npts = nb * turns; pts = []
        for i in range(npts + 1):
            t = i / npts; a = 2 * math.pi * turns * t; fk = a / (2 * math.pi) * nb; k0 = int(fk) % nb; f = fk - int(fk)
            r = p3[k0] * (1 - f) + p3[(k0 + 1) % nb] * f + rr * 0.8
            pts.append(B + Vector((math.cos(a0 + a) * r, math.sin(a0 + a) * r, zz + (t - 0.5) * 2 * rr * 0.95 * (turns - 1))))
        tube(rd, pts, rr, 10, 0, cap=True, rnd=random.random())
        # узел сзади и хвосты
        back = B + Vector((math.cos(a0), math.sin(a0), 0)) * (p3[0] + rr * 2.2)
        stone(rd, back + Vector((0, 0, zz - 0.002)), (0.022, 0.016, 0.02), a0, 0, rough=0.35, roundness=0.6, cuts=2)
        for sg in (-1, 1):
            s0 = back + Vector((0, 0, zz - 0.008)) + Vector((-math.sin(a0), math.cos(a0), 0)) * sg * 0.006
            tube(rd, [s0, s0 + Vector((math.cos(a0), math.sin(a0), 0)) * 0.008 + Vector((0, 0, -0.03)), s0 + Vector((math.cos(a0) * 0.01 + sg * 0.008, math.sin(a0) * 0.01, -0.07 - 0.02 * random.random()))],
                 lambda t: rr * (1 - 0.3 * t), 8, 0, cap=True, rnd=random.random())
    lz = z0 + H * 0.27; lp = B + fwd * (fz - 0.0015) + Z * lz
    tube(dk, [lp - fwd * 0.012, lp + fwd * 0.0015], 0.014, 18, 0, cap=True)
    if perch == 'peg':
        a = lp - Z * 0.03 - fwd * 0.03; b = lp - Z * 0.026 + fwd * 0.085
        tube(wd, [a, (a + b) / 2 + Z * 0.002, b], lambda t: 0.0065 * (1 - 0.25 * t), 10, 1, cap=True, rnd=0.9)
    else:
        a = lp - Z * 0.03 - fwd * 0.012; b = lp - Z * 0.036 + fwd * 0.095
        beam(wd, a, b, 0.06, 0.007, 1, up=(0, 0, 1), rnd=0.88)
    top = z0 + H + 0.002
    lid_top = hive_lid(wd, B + Z * top, R, yaw + random.uniform(-0.3, 0.3), n=lid_n, rnd=random.uniform(0.85, 0.95))
    if roof == 'straw':
        return ('straw', B + Z * (lid_top - 0.01), R + 0.16)
    return None


def skep(sk, base, R=0.22, H=0.5, rope=0.034, rnd=0.6):
    """соломенный улей-сапетка: жгут соломы спиралью куполом (низ почти отвесный, верх скруглён), внизу леток"""
    B = Vector(base); turns = int(H / (rope * 0.92)); pts = []; n = turns * 44
    for i in range(n + 1):
        t = i / n; a = 2 * math.pi * turns * t + 0.0
        z = H * t; zz = max(0.0, (z - H * 0.35) / (H * 0.65)); r = R * math.sqrt(max(0.0, 1 - zz ** 2)) * (1 + 0.04 * (1 - t)) + rope * 0.25
        pts.append(B + Vector((math.cos(a) * r, math.sin(a) * r, z + rope / 2)))
    rings = tube(sk, pts, lambda t: rope / 2 * (1 - 0.3 * t ** 4), 11, 0, cap=True, rnd=rnd, jitter=0.12, seed=rnd * 7)
    return rings


def log_hives(sc, seed=121, name="lib_log_hives"):
    """пасека в цвингере: три колоды-улья стоймя на камнях, торцы ровные, крышки из колотых плах с планкой (на средней - ещё
    соломенная шапка), леток в нижней трети должеи с присадочной палочкой или щепкой; соломенная сапетка на пне под шапкой;
    вокруг некошеная трава, примятая тропа перед летками (-y). Точка вставки - центр, ~3.5 x 2.5 м."""
    random.seed(seed); c = new_coll(name, sc); M = mats()
    wd = MB(); rd = MB(); dk = MB(); st = MB(); th = MB(); fr = MB(); rp = MB()
    spots = [((-1.05, 0.15), 0.21, 1.25, -0.15, 'lid', 3, 'peg'), ((-0.25, 0.25), 0.24, 1.42, 0.08, 'straw', 2, 'chip'), ((0.55, 0.1), 0.2, 1.12, 0.2, 'lid', 2, 'peg')]
    for k, ((x, y), Rr, H, yaw, roof, ln, perch) in enumerate(spots):
        res = log_hive(wd, rd, dk, st, (x, y, 0.0), Rr, H, yaw, roof, seed + k * 11, lid_n=ln, perch=perch)
        if res: straw_cap_full(th, fr, rp, res[1], res[2], 0.32, rnd=0.5 + k * 0.1)
    # сапетка на пне
    sx, sy = 1.4, 0.0; up = Matrix.Rotation(math.pi / 2, 3, 'X'); hs = 0.42
    piece(wd, (sx, sy, hs / 2 - 0.02), 0.2, hs, 1, up @ Matrix.Rotation(0.7, 3, 'Y'), (0, 1, 2), tilt=0.006, detail=6, irr=0.9, rings_n=20, hewn=False, rnd=0.95)
    riven_plank(wd, (sx - 0.22, sy, hs + 0.005), (sx + 0.22, sy, hs + 0.01), (0, 0, 1), w=0.38, t=0.035, mis=(1, 1, 2), rnd=0.93, wedge=0.2, nw=10, rings=16)
    skp = MB(); skep(skp, (sx, sy, hs + 0.03), rnd=0.55)
    skp.obj(name + "_skep", [M["straw"]], c)
    straw_cap_full(th, fr, rp, (sx, sy, hs + 0.03 + 0.5 + 0.017 - 0.06), 0.3, 0.22, rnd=0.7, thick=0.065)
    tube(dk, [(sx, sy - 0.2, hs + 0.06), (sx, sy - 0.245, hs + 0.06)], 0.028, 16, 0, cap=True)
    wd.obj(name + "_wood", [M["bark"], M["split"], M["end"]], c)
    rd.obj(name + "_bands", [M["rope"]], c); dk.obj(name + "_holes", [dark_mat()], c)
    st.obj(name + "_stones", [M["stone"]], c)
    th.obj(name + "_caps", [thatch_old_mat(M), straw_ends_mat()], c)
    fr.obj(name + "_caps_fringe", [straw_strand_mat()], c); rp.obj(name + "_caps_ties", [M["rope"]], c)
    # трава
    GM = grass_mat(); gm = MB()
    for _ in range(420):
        x = random.uniform(-2.0, 2.1); y = random.uniform(-1.3, 1.3)
        if y < -0.25 and -1.5 < x < 1.7 and random.random() < 0.75: continue
        if any(math.hypot(x - sp[0][0], y - sp[0][1]) < sp[1] + 0.08 for sp in spots): continue
        grass_tuft(gm, (x, y, 0.0), n=random.randint(8, 16), H=random.uniform(0.18, 0.45), spread=0.05, dry=0.35)
    gm.obj(name + "_grass", [GM], c)
    prints = [(random.uniform(-1.5, 1.6), random.uniform(-0.9, -0.45), random.choice((0.0, math.pi)) + random.uniform(-0.4, 0.4)) for _ in range(10)]
    site_pad(c, name + "_ground", 4.4, 3.0, seed + 3, prints=prints, step=0.03)
    return c


# ================= ПЛЕТЁНЫЙ КУРЯТНИК =================
def thatch_roof(mb, x0, x1, ridge_y, ridge_z, eave_y, eave_z, thick=0.2, mi=0, mi_end=1, rnd=None, du=0.03, dv=0.03, course=0.24, ragged=0.035):
    """скат соломенной кровли от конька (ridge_y, ridge_z) до свеса (eave_y, eave_z), вдоль x от x0 до x1:
    толщина thick, уступы слоёв (course), бугры и провис между стропилами; свес и фронтоны срезаны наискось,
    срез - материал mi_end (концы стеблей), край рваный. UV: U вдоль конька, V вниз по скату.
    Возвращает {'eave', 'g0', 'g1': края для бахромы [(низ, верх, направление)], 'surf': f(x, s) - точка верха, 'dn', 'nrm', 'sl'}"""
    rnd = random.random() if rnd is None else rnd; off = Vector((rnd * 11, rnd * 5, 2.0))
    R0 = Vector((0.0, ridge_y, ridge_z)); sl = math.hypot(eave_y - ridge_y, eave_z - ridge_z)
    dn = Vector((0, eave_y - ridge_y, eave_z - ridge_z)).normalized(); nrm = Vector((0, -dn.z, dn.y))
    if nrm.z < 0: nrm = -nrm
    nu = max(8, int((x1 - x0) / du)); nv = max(6, int(sl / dv))
    def ext(x): return ragged * (0.6 * noise.noise(Vector((x * 5, 0.5, 1)) + off) + 0.4 * noise.noise(Vector((x * 23, 0.5, 2)) + off))
    def gext(s, side): return ragged * 0.8 * (0.6 * noise.noise(Vector((side * 7.0, s * 6, 3)) + off) + 0.4 * noise.noise(Vector((side * 7.0, s * 25, 3)) + off))
    def thk(x, s):
        v = max(0.0, min(1.0, s / sl)); ss = s + 0.05 * noise.noise(Vector((x * 1.3, 0.7, 9)) + off); cf = (ss % course) / course
        step = 0.016 * cf ** 3
        bump = 0.03 * noise.noise(Vector((x * 2.2, s * 2.2, 4)) + off) + 0.01 * noise.noise(Vector((x * 9, s * 8, 5)) + off)
        sag = -0.025 * math.sin(math.pi * (((x - x0) / 0.6) % 1.0)) * math.sin(math.pi * v)
        return thick * (1 - 0.12 * v) + step + bump + sag
    def surf(x, s):
        p = R0 + dn * s; p.x = x; return p + nrm * thk(x, s)
    top = []; bot = []
    for i in range(nu + 1):
        xb = x0 + (x1 - x0) * i / nu; e = ext(xb); rt = []; rb = []
        for j in range(nv + 1):
            v = j / nv; s = v * (sl + e); sb = v * (sl + e - thick * 0.6)
            xt = xb; xbb = xb
            if i == 0: xt = x0 - gext(s, 0); xbb = x0 + thick * 0.35 - gext(s, 0) * 0.5
            if i == nu: xt = x1 + gext(s, 1); xbb = x1 - thick * 0.35 + gext(s, 1) * 0.5
            pt = surf(xt, s); pb = R0 + dn * sb; pb.x = xbb
            rt.append(mb.bm.verts.new(pt)); rb.append(mb.bm.verts.new(pb))
        top.append(rt); bot.append(rb)
    for i in range(nu):
        u0 = x0 + (x1 - x0) * i / nu; u1 = x0 + (x1 - x0) * (i + 1) / nu
        for j in range(nv):
            v0 = j / nv * sl; v1 = (j + 1) / nv * sl
            mb.face((top[i][j], top[i + 1][j], top[i + 1][j + 1], top[i][j + 1]), ((u0, v0), (u1, v0), (u1, v1), (u0, v1)), mi, rnd, True)
            mb.face((bot[i][j + 1], bot[i + 1][j + 1], bot[i + 1][j], bot[i][j]), ((u0, v1), (u1, v1), (u1, v0), (u0, v0)), mi, rnd, True)
        mb.face((top[i][nv], top[i + 1][nv], bot[i + 1][nv], bot[i][nv]), ((u0, 0), (u1, 0), (u1, 0.1), (u0, 0.1)), mi_end, rnd, True)
        mb.face((bot[i][0], bot[i + 1][0], top[i + 1][0], top[i][0]), ((u0, 0), (u1, 0), (u1, 0.1), (u0, 0.1)), mi, rnd, True)
    for ii in (0, nu):
        for j in range(nv):
            q = (top[ii][j], top[ii][j + 1], bot[ii][j + 1], bot[ii][j])
            mb.face(q if ii == nu else tuple(reversed(q)), ((0, j * 0.03), (0, (j + 1) * 0.03), (0.1, (j + 1) * 0.03), (0.1, j * 0.03)), mi_end, rnd, True)
    eave = [(bot[i][nv].co.copy(), top[i][nv].co.copy(), (dn + Vector((0, 0, -0.35))).normalized()) for i in range(nu + 1)]
    g0 = [(bot[0][j].co.copy(), top[0][j].co.copy(), (Vector((-0.8, 0, 0)) + dn * 0.6).normalized()) for j in range(nv + 1)]
    g1 = [(bot[nu][j].co.copy(), top[nu][j].co.copy(), (Vector((0.8, 0, 0)) + dn * 0.6).normalized()) for j in range(nv + 1)]
    return {'eave': eave, 'g0': g0, 'g1': g1, 'surf': surf, 'dn': dn, 'nrm': nrm, 'sl': sl}


def thatch_old_mat(M):
    '''старая солома кровли: темнее и серее свежей, пятна мха и сырости (копия lib_straw)'''
    m = bpy.data.materials.get("lib_thatch_old")
    if m: return m
    m = M["straw"].copy(); m.name = "lib_thatch_old"; nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); src = bs.inputs["Base Color"].links[0].from_socket
    mu = N("ShaderNodeMix"); mu.data_type = 'RGBA'; mu.blend_type = 'MULTIPLY'; mu.inputs[0].default_value = 1.0; L(src, mu.inputs[6]); mu.inputs[7].default_value = (0.6, 0.57, 0.5, 1)
    tc = N("ShaderNodeTexCoord"); n1 = _noise(N, L, tc.outputs["Object"], 2.5, 6)
    mm = N("ShaderNodeMapRange"); mm.inputs[1].default_value = 0.55; mm.inputs[2].default_value = 0.72; L(n1.outputs["Fac"], mm.inputs[0])
    mo = N("ShaderNodeMix"); mo.data_type = 'RGBA'; L(mm.outputs[0], mo.inputs[0]); L(mu.outputs[2], mo.inputs[6]); mo.inputs[7].default_value = (0.05, 0.062, 0.028, 1)
    L(mo.outputs[2], bs.inputs["Base Color"])
    return m


def coop_feather_mat():
    m, nt, bs = _mat_new("lib_feather"); L = nt.links.new; N = nt.nodes.new
    pr = _attr(N, "piece_rnd")
    cr = N("ShaderNodeValToRGB"); e = cr.color_ramp.elements
    e[0].color = (0.55, 0.52, 0.46, 1); e[1].color = (0.08, 0.05, 0.03, 1); x = e.new(0.45); x.color = (0.32, 0.13, 0.04, 1); x2 = e.new(0.7); x2.color = (0.18, 0.1, 0.05, 1)
    L(pr.outputs["Fac"], cr.inputs[0]); L(cr.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.7
    return m


def droppings_mat():
    m, nt, bs = _mat_new("lib_droppings"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); sp = N("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    n = _noise(N, L, tc.outputs["Object"], 300.0, 3)
    mr = N("ShaderNodeMath"); mr.operation = 'MULTIPLY_ADD'; L(n.outputs["Fac"], mr.inputs[0]); mr.inputs[1].default_value = 0.004; L(sp.outputs[2], mr.inputs[2])
    k = N("ShaderNodeMapRange"); k.inputs[1].default_value = 0.008; k.inputs[2].default_value = 0.011; L(mr.outputs[0], k.inputs[0])
    cm = N("ShaderNodeMix"); cm.data_type = 'RGBA'; L(k.outputs[0], cm.inputs[0]); cm.inputs[6].default_value = (0.03, 0.03, 0.018, 1); cm.inputs[7].default_value = (0.42, 0.41, 0.37, 1)
    L(cm.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.6
    return m


def chicken_coop(sc, seed=131, name="lib_chicken_coop"):
    '''плетёный курятник 1.8 x 1.3 м: стены - плетень на кольях (1.05 м), лаз спереди (-y) с плетёной дверкой, прислонённой рядом,
    двускатная соломенная крыша на жердях (конёк 1.55 м), внутри насесты и подстилка; вокруг выклеванная голая земля,
    помёт, перья, кормушка-долблёнка с зерном, кадка Poly Haven. Точка вставки - центр на земле.'''
    random.seed(seed); c = new_coll(name, sc); M = mats()
    X, Y, Hw = 0.9, 0.65, 1.05; dx0, dx1 = -0.22, 0.24
    path = [(dx1, -Y), (X, -Y), (X, Y), (-X, Y), (-X, -Y), (dx0, -Y)]
    weave(c, name + "_walls", M, path, Hw, closed=False, step=0.3, z0=0.04, rod_r=(0.008, 0.013), stake_r=(0.022, 0.03), top_extra=(0.0, 0.06), depth=0.3, seed=seed)
    weave(c, name + "_lintel", M, [(dx0 - 0.02, -Y), (dx1 + 0.02, -Y)], Hw, closed=False, step=0.23, z0=0.62, rod_r=(0.008, 0.012), stake_r=(0.022, 0.03), seed=seed + 1, stakes=False, piece_len=(0.6, 0.8))
    fr = MB()
    for x in (dx0 - 0.02, dx1 + 0.02):
        pole(fr, (x, -Y, -0.3), (x + random.uniform(-0.02, 0.02), -Y, Hw + 0.1), 0.035, rnd=0.9, irr=0.7, knots=1)
    pole(fr, (dx0 - 0.08, -Y - 0.03, 0.6), (dx1 + 0.08, -Y - 0.03, 0.61), 0.028, rnd=0.88, irr=0.6, knots=0)
    zr = 1.58; ey = Y + 0.38; ez = Hw - 0.08
    for x in (-X - 0.04, X + 0.04):
        pole(fr, (x, 0.0, -0.3), (x, 0.0, zr + 0.02), 0.04, rnd=0.85, irr=0.7, knots=1)
    pole(fr, (-X - 0.35, 0.0, zr + 0.04), (X + 0.35, 0.0, zr + 0.03), 0.04, rnd=0.86, irr=0.8, knots=2)
    for sy in (-1, 1):
        pole(fr, (-X - 0.3, sy * (Y - 0.02), Hw + 0.02), (X + 0.3, sy * (Y - 0.02), Hw + 0.03), 0.032, rnd=0.9, irr=0.8, knots=1)
        for x in (-X - 0.05, -0.3, 0.3, X + 0.05):
            pole(fr, (x, 0.0, zr + 0.06), (x, sy * ey, ez - 0.02), 0.026, rnd=0.9, irr=0.8, knots=0)
    for z in (0.42, 0.62):
        pole(fr, (-X + 0.05, 0.15 if z < 0.5 else 0.35, z), (X - 0.05, 0.15 if z < 0.5 else 0.35, z + 0.01), 0.024, rnd=0.87, irr=0.6, knots=0, hewn=True)
    fro = fr.obj(name + "_frame", [M["bark"], M["split"], M["end"]], c)
    # соломенная кровля: два ската толщиной 0.2 м, срезанный свес и фронтоны, бахрома, соломенный конёк с прижимными жердями
    # и ромбами из прутьев, по скату - прижимная жердь на шпильках
    th = MB(); frg = MB(); rods = MB(); thick = 0.2; xa, xb = -X - 0.42, X + 0.42; rzz = zr + 0.1
    sides = {}
    for sy in (-1, 1):
        sides[sy] = thatch_roof(th, xa, xb, 0.0, rzz, sy * ey, ez, thick=thick, mi=0, mi_end=1, rnd=0.4 + 0.2 * sy)
        for key in ('eave', 'g0', 'g1'): straw_fringe(frg, sides[sy][key], n_per_m=520, L=(0.012, 0.05), spread=0.09, droop=0.15, inset=0.025)
    dn1 = sides[1]['dn']; Aa = abs(dn1.y); Bb = abs(dn1.z)
    def surf_z(y): return rzz + thick / Aa - (Bb / Aa) * abs(y)
    hw = 0.34; ts0 = 0.11
    def ridge_top(x, y):
        w = min(1.0, abs(y) / hw)
        return surf_z(y) + ts0 * max(0.0, 1 - w * w) ** 0.6 + 0.04 + 0.012 * noise.noise(Vector((x * 4, y * 4, 7.0)))
    nx_ = int((xb - xa + 0.04) / 0.03); ny_ = 30; rt = []; rb = []
    for i in range(nx_ + 1):
        x = xa - 0.02 + (xb - xa + 0.04) * i / nx_; t_ = []; b_ = []
        for j in range(ny_ + 1):
            y = -hw + 2 * hw * j / ny_; xe = x
            if i == 0: xe = x - 0.03 * noise.noise(Vector((y * 9, 1.0, 2.0)))
            if i == nx_: xe = x + 0.03 * noise.noise(Vector((y * 9, 2.0, 2.0)))
            t_.append(th.bm.verts.new((xe, y, ridge_top(x, y)))); b_.append(th.bm.verts.new((xe + (0.06 if i == 0 else (-0.06 if i == nx_ else 0)), y * 0.85, surf_z(y * 0.85) - 0.03)))
        rt.append(t_); rb.append(b_)
    for i in range(nx_):
        for j in range(ny_):
            th.face((rt[i][j], rt[i + 1][j], rt[i + 1][j + 1], rt[i][j + 1]), ((rt[i][j].co.x, j * 0.03), (rt[i + 1][j].co.x, j * 0.03), (rt[i + 1][j].co.x, (j + 1) * 0.03), (rt[i][j].co.x, (j + 1) * 0.03)), 0, 0.5, True)
            th.face((rb[i][j + 1], rb[i + 1][j + 1], rb[i + 1][j], rb[i][j]), ((0, 0), (0.03, 0), (0.03, 0.03), (0, 0.03)), 0, 0.5, True)
        for j in (0, ny_):
            q = (rt[i][j], rt[i + 1][j], rb[i + 1][j], rb[i][j])
            th.face(q if j == 0 else tuple(reversed(q)), ((0, 0), (0.03, 0), (0.03, 0.05), (0, 0.05)), 1, 0.5, True)
    for i in (0, nx_):
        for j in range(ny_):
            q = (rt[i][j], rt[i][j + 1], rb[i][j + 1], rb[i][j])
            th.face(q if i == nx_ else tuple(reversed(q)), ((0, 0), (0.03, 0), (0.03, 0.05), (0, 0.05)), 1, 0.5, True)
    for sy in (-1, 1):
        edge = [(rb[i][0 if sy < 0 else ny_].co.copy(), rt[i][0 if sy < 0 else ny_].co.copy(), (sides[sy]['dn'] + Vector((0, 0, -0.2))).normalized()) for i in range(nx_ + 1)]
        straw_fringe(frg, edge, n_per_m=300, L=(0.01, 0.035), droop=0.2, spread=0.1, inset=0.02)
    # прижимные жерди по коньку и ромбы из прутьев
    def on_ridge(x, y, r): return Vector((x, y, ridge_top(x, y) + r * 0.8))
    for sy in (-1, 1):
        for yy in (sy * (hw - 0.05), sy * hw * 0.36):
            tube(rods, [on_ridge(xa + (xb - xa) * k / 30, yy + 0.006 * math.sin(k), 0.011) for k in range(31)], 0.011, 10, 0, cap=True, jitter=0.08, seed=yy)
        xk = xa + 0.12
        while xk < xb - 0.3:
            for (ya, yb) in ((sy * (hw - 0.05), sy * hw * 0.36), (sy * hw * 0.36, sy * (hw - 0.05))):
                pts = [on_ridge(xk + 0.24 * t, ya + (yb - ya) * t, 0.007) + Vector((0, 0, 0.004 * math.sin(math.pi * t))) for t in [k / 8 for k in range(9)]]
                tube(rods, pts, 0.0065, 7, 0, cap=True)
            xk += 0.24
        # жердь вдоль ската на шпильках
        sd = sides[sy]; s_l = sd['sl'] * 0.5
        pts = [sd['surf'](xa + 0.1 + (xb - xa - 0.2) * k / 40, s_l) + sd['nrm'] * 0.012 for k in range(41)]
        tube(rods, pts, 0.012, 10, 0, cap=True, jitter=0.08, seed=sy * 3.0)
        for k in range(2, 40, 6):
            p = pts[k]; dn_ = sd['dn']; nr = sd['nrm']
            tube(rods, [p - dn_ * 0.035 - nr * 0.03, p - dn_ * 0.012 + nr * 0.018, p + dn_ * 0.012 + nr * 0.018, p + dn_ * 0.035 - nr * 0.03], 0.004, 6, 0, cap=True)
    th.obj(name + "_thatch", [thatch_old_mat(M), straw_ends_mat()], c)
    frg.obj(name + "_thatch_fringe", [straw_strand_mat()], c)
    rods.obj(name + "_liggers", [M["rod"]], c)
    # дверка: плетёный щит, прислонён к стене справа от лаза
    dc = new_coll(name + "_door_tmp", sc)
    so, ro = weave(dc, name + "_door", M, [(-0.25, 0), (0.25, 0)], 0.62, closed=False, step=0.12, z0=0.02, rod_r=(0.006, 0.009), stake_r=(0.014, 0.018),
                   top_extra=(0.0, 0.02), depth=0.0, seed=seed + 2, piece_len=(0.55, 0.6))
    T = Matrix.Translation((dx1 + 0.42, -Y - 0.17, 0.0)) @ Matrix.Rotation(0.12, 4, 'Z') @ Matrix.Rotation(-0.22, 4, 'X')
    for o in (so, ro):
        o.data.transform(T); dc.objects.unlink(o); c.objects.link(o)
    bpy.data.collections.remove(dc)
    # подстилка внутри, помёт и перья снаружи, кормушка
    hy = MB(); _straws(hy, (0.0, 0.0), (0.45, 0.3), 700, 0.012, 0, lmin=0.04, lmax=0.2); _straws(hy, (0.0, -0.75), (0.25, 0.1), 120, 0.008, 0)
    hy.obj(name + "_litter", [hay_loose_mat()], c)
    dp = MB()
    for _ in range(90):
        x = random.uniform(-1.6, 1.6); y = random.uniform(-1.5, 1.2)
        if abs(x) < X - 0.05 and abs(y) < Y - 0.05 and random.random() < 0.4: pass
        s = random.uniform(0.008, 0.016)
        stone(dp, (x, y, 0.005), (s * 1.3, s, s * 0.9), random.uniform(0, 6.3), 0, rough=0.4, roundness=0.6, cuts=1)
    dp.obj(name + "_droppings", [droppings_mat()], c)
    fe = MB()
    for _ in range(45):
        x = random.uniform(-1.7, 1.7); y = random.uniform(-1.6, 1.3); a = random.uniform(0, 6.3); L_ = random.uniform(0.03, 0.09); W_ = L_ * random.uniform(0.25, 0.4)
        outl = [(math.sin(math.pi * t) * W_ / 2 * (1 if t < 0.95 else 0.3), t * L_) for t in [k / 7 for k in range(8)]] + [(-math.sin(math.pi * t) * W_ / 2, t * L_) for t in [k / 7 for k in range(7, 0, -1)]]
        d = Vector((math.cos(a), math.sin(a), 0)); sd = Vector((-d.y, d.x, random.uniform(-0.2, 0.2)))
        plate(fe, (x, y, 0.004), sd, d + Vector((0, 0, random.uniform(0.0, 0.25))), outl, 0.0008, 0, rnd=random.random())
    fe.obj(name + "_feathers", [coop_feather_mat()], c)
    tr_log, top_, bot_, cut_ = hollow_log(c, name + "_feeder", M, 0.7, 0.1, 0.05, (0.56, 0.12), 0.06, M["timber"], seed + 5, detail=3, rings=24, knots=1, rnd=0.92, groove=0.008)
    swap_mat(tr_log, M["end"], end_weathered_mat(M))
    tr_log.location = (0.85, -1.05, 0.0); tr_log.rotation_euler = (0, 0, 0.3)
    gr = MB()
    for _ in range(160):
        x = random.uniform(-0.25, 0.25); y = random.uniform(-0.04, 0.04); s = 0.004
        p = Matrix.Rotation(0.3, 3, 'Z') @ Vector((x, y, 0)) + Vector((0.85, -1.05, bot_ + 0.012 + random.uniform(0, 0.01)))
        stone(gr, p, (s * 1.8, s, s), random.uniform(0, 6.3), 0, rough=0.1, roundness=0.8, cuts=1)
    for _ in range(60):
        a = random.uniform(0, 6.3); r = random.uniform(0.15, 0.5); s = 0.004
        stone(gr, (0.85 + math.cos(a) * r, -1.05 + math.sin(a) * r * 0.6, 0.004), (s * 1.8, s, s), random.uniform(0, 6.3), 0, rough=0.1, roundness=0.8, cuts=1)
    gro = gr.obj(name + "_grain", [hay_loose_mat()], c)
    bpy.data.objects.remove(cut_)
    _inst(c, name + "_water", "lib_ph_wooden_bucket_02", (-1.25, -0.95, 0.0), (0, 0, 0.8))
    # земля: выклевана, пыльная, следы ног у лаза
    prints = [(random.uniform(-0.4, 0.6), random.uniform(-1.6, -0.85), math.pi / 2 + random.uniform(-0.5, 0.5)) for _ in range(8)]
    site_pad(c, name + "_ground", 4.0, 3.6, seed + 7, center=(0.0, -0.15), prints=prints, dust=[(0.0, -0.9, 0.9, 0.5), (0.85, -1.05, 0.5, 0.6)],
             wet=[(-1.25, -0.95, 0.35, 0.5)], step=0.03)
    return c


# ================= ЯБЛОНЯ =================
APPLE = dict(H=(4.3, 5.0), stems=(1, 1), lean=(0.06, 0.16), r=0.036, flare=0.22, crown=0.5,
             trunk=dict(len=0.3, seg=0.2, crook=0.4, up=0.35, droop=0.0, end=0.7, k=22),
             lv=(dict(n=(5, 7), start=0.78, ang=(52, 80), len=0.64, shape='flat', seg=0.24, crook=0.55, up=0.08, droop=0.14, rr=0.62, end=0.3, k=15),
                 dict(n=(7, 10), start=0.15, ang=(38, 75), len=0.52, seg=0.2, crook=0.6, up=0.0, droop=0.32, rr=0.55, end=0.3, k=9),
                 dict(n=(6, 9), start=0.2, ang=(30, 70), len=0.48, seg=0.14, crook=0.6, up=0.0, droop=0.42, rr=0.5, end=0.3, k=6)),
             leaf=dict(n=46000, size=0.1, asp=0.55, lv=(1, 2, 3), up=0.3, droop=0.35, **{'from': {1: 0.5, 2: 0.15}}), bark='lib_bark_apple', leaf_mat='lib_leaf_apple')


def _tree_lib():
    import importlib, tree_lib
    importlib.reload(tree_lib)
    tree_lib.SPECIES['apple'] = APPLE
    return tree_lib


def apple_mat():
    '''яблоко: жёлто-зелёное с красным румянцем полосками; piece_rnd - доля румянца, > 0.88 - гнилое (бурое, с пятнами)'''
    m, nt, bs = _mat_new("lib_apple"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); pr = _attr(N, "piece_rnd")
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (90.0, 90.0, 18.0); L(tc.outputs["Object"], mp.inputs[0])
    st = _noise(N, L, mp.outputs[0], 1.0, 3)
    bl = N("ShaderNodeMath"); bl.operation = 'MULTIPLY_ADD'; L(pr.outputs["Fac"], bl.inputs[0]); bl.inputs[1].default_value = 1.5; bl.inputs[2].default_value = -0.45
    bl2 = N("ShaderNodeMath"); bl2.operation = 'ADD'; L(bl.outputs[0], bl2.inputs[0]); L(st.outputs["Fac"], bl2.inputs[1])
    bl3 = N("ShaderNodeMapRange"); bl3.inputs[1].default_value = 0.5; bl3.inputs[2].default_value = 0.85; L(bl2.outputs[0], bl3.inputs[0])
    c1 = N("ShaderNodeMix"); c1.data_type = 'RGBA'; L(bl3.outputs[0], c1.inputs[0]); c1.inputs[6].default_value = (0.26, 0.24, 0.06, 1); c1.inputs[7].default_value = (0.17, 0.03, 0.02, 1)
    rt = N("ShaderNodeMapRange"); rt.inputs[1].default_value = 0.88; rt.inputs[2].default_value = 0.9; L(pr.outputs["Fac"], rt.inputs[0])
    sp = _noise(N, L, tc.outputs["Object"], 60.0, 4)
    rc = _ramp(N, (0.05, 0.03, 0.012), (0.16, 0.12, 0.06)); L(sp.outputs["Fac"], rc.inputs[0])
    c2 = N("ShaderNodeMix"); c2.data_type = 'RGBA'; L(rt.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[6]); L(rc.outputs[0], c2.inputs[7])
    L(c2.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.32; rg.inputs[4].default_value = 0.85; L(rt.outputs[0], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    return m


def apple(mb, c, r, rnd, down=(0, 0, -1)):
    '''яблоко: сфероид с ямками у черешка и чашечки, черешок'''
    C = Vector(c); Dn = Vector(down).normalized(); X = _perp(Dn); Y = Dn.cross(X)
    rings, segs = 12, 18; vs = []
    for i in range(rings + 1):
        th = math.pi * i / rings; row = []
        for k in range(segs):
            ph = 2 * math.pi * k / segs
            rr = r * (1 - 0.18 * math.exp(-(th / 0.35) ** 2) - 0.12 * math.exp(-((math.pi - th) / 0.35) ** 2)) * (1 + 0.04 * math.sin(ph * 5 + rnd * 9))
            p = C + (X * math.cos(ph) + Y * math.sin(ph)) * math.sin(th) * rr - Dn * math.cos(th) * r * 0.9
            if i == 0 or i == rings: p = C - Dn * math.cos(th) * r * 0.78
            row.append(mb.bm.verts.new(p))
        vs.append(row)
    for i in range(rings):
        for k in range(segs):
            k2 = (k + 1) % segs
            mb.face((vs[i][k], vs[i][k2], vs[i + 1][k2], vs[i + 1][k]), ((k / segs, i / rings), ((k + 1) / segs, i / rings), ((k + 1) / segs, (i + 1) / rings), (k / segs, (i + 1) / rings)), 0, rnd, True)


def apple_tree(sc, seed=141, name="lib_apple_tree", tseed=11):
    '''старая яблоня (своя порода в tree_lib, H ~5 м, ствол с наклоном, низкие скелетные ветви вразлёт), ранняя осень:
    ~200 яблок на ветвях, падалица под кроной (часть гнилая), опавшие листья, рогатая подпорка под тяжёлой ветвью,
    корзина Poly Haven с яблоками; под деревом некошеная трава, к стволу примята. Точка вставки - основание ствола.'''
    random.seed(seed); c = new_coll(name, sc); M = mats(); TL = _tree_lib()
    bark = TL.barkmat("lib_bark_apple", (0.15, 0.13, 0.11), (0.04, 0.035, 0.03), su=5.0, sv=1.6, depth=0.75, twig=(0.12, 0.085, 0.055))
    leaf = TL.plantmat("lib_leaf_apple", ((0.0, (0.04, 0.065, 0.02)), (0.6, (0.065, 0.085, 0.025)), (0.8, (0.15, 0.14, 0.035)), (0.93, (0.3, 0.22, 0.05)), (1.0, (0.22, 0.1, 0.03))))
    tree = TL.make('apple', tseed, name + "_tree", [bark, leaf]); c.objects.link(tree)
    H, br = TL.skeleton('apple', tseed)
    import numpy as np
    # яблоки на ветвях 2-3 уровня
    cand = [(P, D, Rr, l) for P, D, Rr, l, g in br if l >= 2 or (l == 1 and False)]
    w = np.array([np.linalg.norm(np.diff(P, axis=0), axis=1).sum() for P, D, Rr, l in cand]); w = w / w.sum()
    ap = MB(); rng = np.random.default_rng(seed)
    idx = rng.choice(len(cand), size=300, p=w)
    for q in idx:
        P, D, Rr, l = cand[q]; t = rng.uniform(0.35, 1.0); s_ = t * (len(P) - 1); i = min(int(s_), len(P) - 2); f = s_ - i
        p = Vector(P[i] * (1 - f) + P[i + 1] * f); rr = random.uniform(0.028, 0.04)
        hang = Vector((random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3), -1.0)).normalized()
        cc = p + hang * (rr + 0.025)
        tube(ap, [p, cc - hang * rr * 0.8], 0.0018, 4, 0, cap=False, rnd=0.5)
        apple(ap, cc, rr, random.uniform(0.0, 0.85), down=hang)
    tips = np.array([b[0][-1] for b in br if b[3] >= 2])
    crR = float(np.percentile(np.hypot(tips[:, 0], tips[:, 1]), 85)); cx_, cy_ = float(tips[:, 0].mean()), float(tips[:, 1].mean())
    for _ in range(55):
        a = random.uniform(0, 6.3); r = crR * math.sqrt(random.random()) * 0.95; rr = random.uniform(0.026, 0.04)
        rnd = random.uniform(0.3, 1.0) if random.random() < 0.6 else random.uniform(0.9, 1.0)
        apple(ap, (cx_ + math.cos(a) * r, cy_ + math.sin(a) * r, rr * 0.75), rr, rnd, down=(random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
    apo = ap.obj(name + "_apples", [apple_mat()], c)
    # опавшие листья
    lv = MB()
    for _ in range(260):
        a = random.uniform(0, 6.3); r = crR * 1.1 * math.sqrt(random.random()); x, y = cx_ + math.cos(a) * r, cy_ + math.sin(a) * r
        b = random.uniform(0, 6.3); ll = random.uniform(0.05, 0.08); ww = ll * random.uniform(0.45, 0.6); z0 = 0.006 + random.uniform(0, 0.01); vs_ = []
        for k in range(12):
            tt = 2 * math.pi * k / 12; u = math.cos(tt) * ll / 2; w_ = math.sin(tt) * ww / 2 * (1 - 0.35 * math.cos(tt))
            vs_.append(lv.bm.verts.new((x + u * math.cos(b) - w_ * math.sin(b), y + u * math.sin(b) + w_ * math.cos(b), z0 + 0.005 * abs(math.sin(tt)) * random.random())))
        lv.face(vs_, [(math.cos(2 * math.pi * k / 12), math.sin(2 * math.pi * k / 12)) for k in range(12)], 0, random.random(), True)
    lv.obj(name + "_fallen_leaves", [A.leaf_dry_mat()], c, recalc=False)
    # подпорка под самой низкой длинной скелетной ветвью
    best = None
    for P, D, Rr, l, g in br:
        if l != 1: continue
        Lb = np.linalg.norm(np.diff(P, axis=0), axis=1).sum(); i = int(len(P) * 0.62); p = P[i]
        if 1.2 < p[2] < 2.6 and (best is None or Lb > best[0]): best = (Lb, Vector(p), float(Rr[i]))
    fr = MB()
    if best:
        _, p, rb = best; dxy = Vector((p.x, p.y, 0)).normalized()
        foot = Vector((p.x, p.y, -0.1)) + dxy * 0.25; top = p - Vector((0, 0, rb + 0.02))
        pole(fr, foot, top, 0.035, rnd=0.85, irr=0.7, knots=1)
        sd = Vector((-dxy.y, dxy.x, 0))
        for sg in (-1, 1):
            pole(fr, top - (top - foot).normalized() * 0.05, top + sd * sg * 0.09 + Vector((0, 0, 0.12)), 0.018, rnd=0.85, irr=0.6, knots=0)
    if fr.bm.verts: fr.obj(name + "_prop", [M["bark"], M["split"], M["end"]], c)
    else: fr.bm.free()
    # трава и земля
    GM = grass_mat(); gm = MB()
    for _ in range(520):
        a = random.uniform(0, 6.3); r = 3.0 * math.sqrt(random.random())
        if r < 0.45 and random.random() < 0.8: continue
        x, y = math.cos(a) * r, math.sin(a) * r
        grass_tuft(gm, (x, y, 0.0), n=random.randint(8, 16), H=random.uniform(0.12, 0.4) * (0.6 if r < 1.0 else 1.0), spread=0.05, dry=0.4)
    gm.obj(name + "_grass", [GM], c)
    site_pad(c, name + "_ground", 6.6, 6.6, seed + 2, step=0.035, prints=[(random.uniform(-1.2, 1.2), random.uniform(-1.8, -0.6), math.pi / 2 + random.uniform(-0.6, 0.6)) for _ in range(8)])
    bx, by = crR * 0.6 + 0.3, -crR * 0.5
    e = _inst(c, name + "_basket", "lib_ph_wicker_basket_01", (bx, by, 0.0), (0, 0, 0.5))
    src = bpy.data.collections.get("lib_ph_wicker_basket_01")
    if src:
        pts = [o.matrix_world @ Vector(v) for o in src.all_objects if o.type == 'MESH' for v in o.bound_box]
        mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))); mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
        ba = MB(); Rb = Matrix.Rotation(0.5, 3, 'Z')
        for _ in range(22):
            q = Vector((random.uniform(mn.x * 0.65, mx.x * 0.65), random.uniform(mn.y * 0.65, mx.y * 0.65), mx.z - 0.035 + random.uniform(-0.01, 0.02)))
            apple(ba, Vector((bx, by, 0)) + Rb @ q, random.uniform(0.03, 0.038), random.uniform(0.2, 0.85), down=(random.uniform(-1, 1), random.uniform(-1, 1), random.uniform(-1, 1)))
        ba.obj(name + "_basket_apples", [apple_mat()], c)
    tree["H"] = round(H, 2)
    return c


# ================= СБОРКА ГРУППЫ «ЦВИНГЕР» =================
GARDEN = [
    ("lib_garden_beds", garden_beds, "Огород: три гряды 3.2 x 1 м в плетёных бортах - капуста (два кочана срезаны), лук (полёг, часть выдернута), вскопанная с сухим укропом и лопатой; сорная трава у бортов, солома на тропах, корзина с кочанами. ~4.6 x 4.8 м с землёй.",
     ["цвингер", "огород", "грядки", "капуста", "лук", "плетень"], (0.9, -1.3, 1.0)),
    ("lib_log_hives", log_hives, "Пасека: три колоды-улья стоймя на камнях (должея на клиньях, обручи из прутьев, леток; крышки - горбыль с камнем, соломенная шапка, плита) и соломенная сапетка на пне. Летки к -y.",
     ["цвингер", "пасека", "улей", "колода", "сапетка"], (0.6, -1.3, 0.7)),
    ("lib_chicken_coop", chicken_coop, "Плетёный курятник 1.8 x 1.3 м: стены-плетень, соломенная двускатная крыша, лаз к -y с плетёной дверкой, насесты, подстилка; вокруг помёт, перья, кормушка-долблёнка с зерном, кадка.",
     ["цвингер", "курятник", "плетень", "солома", "двор"], (1.0, -1.3, 0.8)),
    ("lib_apple_tree", apple_tree, "Старая яблоня ~5 м, ранняя осень: яблоки на ветвях, падалица (часть гнилая), опавшие листья, подпорка под тяжёлой ветвью, корзина с яблоками, трава. Точка - основание ствола.",
     ["цвингер", "сад", "яблоня", "дерево", "яблоки"], (1.0, -1.3, 0.55)),
]


def build_garden(sc, previews=True, only=None):
    M = mats()
    for k in ("bark", "split", "end", "iron"): add_lime(M[k])
    out = []
    for (nm, fn, desc, tags, view) in GARDEN:
        if only and nm not in only: continue
        c = fn(sc)
        for o in list(c.objects):
            if o.name.endswith("_cutter"): bpy.data.objects.remove(o)
        mark(c, "Реквизит/Хозяйство", desc, tags)
        out.append(c)
    vl = sc.view_layers[0]
    for lc in vl.layer_collection.children: lc.exclude = True
    if previews:
        for c in out:
            view = next(v for (nm, fn, d, t, v) in GARDEN if nm == c.name)
            preview_ground_holes(sc, [])
            preview(sc, c, os.path.join(A.LIB_DIR, "build", "previews", c.name + ".png"), view=view)
    return out

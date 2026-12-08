'''assetlib_repair - группа «Стройка / ремонт» библиотеки Сенешаля (05.12.2026).
Ассеты: lib_mortar_trough (корыто для раствора), lib_lime_pit (известковая яма), lib_handbarrow (носилки),
lib_stonepile (тёсаный камень, бут, щебень), lib_hewing (козлы с бревном для тёски).
Общие куски: материалы стройки (раствор, известь, известковое тесто, песок, тёсаный камень, земля стройплощадки),
site_pad - пятно земли (бугры, ямы, следы ног, брызги извести, пыль, песок, мокрота),
riven_plank - колотая плаха, hollow_log - долблёная колода, add_lime - известковые брызги по атрибуту lime.
Загрузка: sys.path += build; import assetlib_repair as R; R.load_library(sc) ... R.write_library().'''
import bpy, bmesh, math, random, os, shutil
from mathutils import Vector, Matrix, noise
import assetlib as A
from assetlib import MB, tube, beam, helix, stone, piece, slab, mats, new_coll, axe, add_worn, _mat_new, _straws, hay_loose_mat, img_mat, _perp


def _smooth(e0, e1, x):
    t = min(1.0, max(0.0, (x - e0) / (e1 - e0))) if e1 != e0 else (1.0 if x >= e0 else 0.0)
    return t * t * (3 - 2 * t)


# ================= МАТЕРИАЛЫ СТРОЙКИ =================
def add_lime(m, attr="lime"):
    '''подмешать в материал засохшие брызги и мазки извести по атрибуту точек lime (0..1); нет атрибута - нет брызг.
    lime 1 - сплошная корка, 0.5 - редкие брызги, 0 - ничего'''
    nt = m.node_tree
    if nt.nodes.get("lime_mix"): return m
    L = nt.links.new; N = nt.nodes.new
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
    at = N("ShaderNodeAttribute"); at.attribute_type = 'GEOMETRY'; at.attribute_name = attr
    tc = N("ShaderNodeTexCoord")
    nb = N("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 30.0; nb.inputs["Detail"].default_value = 8; nb.inputs["Roughness"].default_value = 0.7
    L(tc.outputs["Object"], nb.inputs[0])
    ns = N("ShaderNodeTexNoise"); ns.inputs["Scale"].default_value = 140.0; ns.inputs["Detail"].default_value = 3; L(tc.outputs["Object"], ns.inputs[0])
    mxn = N("ShaderNodeMix"); mxn.data_type = 'FLOAT'; mxn.inputs[0].default_value = 0.35; L(nb.outputs["Fac"], mxn.inputs[2]); L(ns.outputs["Fac"], mxn.inputs[3])
    a1 = N("ShaderNodeMath"); a1.operation = 'MULTIPLY_ADD'; L(at.outputs["Fac"], a1.inputs[0]); a1.inputs[1].default_value = 1.1; L(mxn.outputs[0], a1.inputs[2])
    a2 = N("ShaderNodeMath"); a2.operation = 'SUBTRACT'; L(a1.outputs[0], a2.inputs[0]); a2.inputs[1].default_value = 1.22
    a3 = N("ShaderNodeMath"); a3.operation = 'MULTIPLY'; a3.use_clamp = True; L(a2.outputs[0], a3.inputs[0]); a3.inputs[1].default_value = 9.0
    a3.name = "lime_cov"
    n2 = N("ShaderNodeTexNoise"); n2.inputs["Scale"].default_value = 70.0; n2.inputs["Detail"].default_value = 4; L(tc.outputs["Object"], n2.inputs[0])
    lc = N("ShaderNodeValToRGB"); lc.color_ramp.elements[0].color = (0.22, 0.21, 0.19, 1); lc.color_ramp.elements[1].color = (0.34, 0.33, 0.3, 1)
    L(n2.outputs["Fac"], lc.inputs[0])
    mx = N("ShaderNodeMix"); mx.name = "lime_mix"; mx.data_type = 'RGBA'; L(a3.outputs[0], mx.inputs[0])
    if bs.inputs["Base Color"].is_linked:
        L(bs.inputs["Base Color"].links[0].from_socket, mx.inputs[6])
    else:
        mx.inputs[6].default_value = bs.inputs["Base Color"].default_value
    L(lc.outputs[0], mx.inputs[7]); L(mx.outputs[2], bs.inputs["Base Color"])
    mr = N("ShaderNodeMix"); mr.data_type = 'FLOAT'; L(a3.outputs[0], mr.inputs[0])
    if bs.inputs["Roughness"].is_linked:
        L(bs.inputs["Roughness"].links[0].from_socket, mr.inputs[2])
    else:
        mr.inputs[2].default_value = bs.inputs["Roughness"].default_value
    mr.inputs[3].default_value = 0.93; L(mr.outputs[0], bs.inputs["Roughness"])
    return m


def strip_lime(m):
    '''убрать известь из материала (вернуть как было до add_lime) - для перенастройки'''
    nt = m.node_tree; lm = nt.nodes.get("lime_mix")
    if lm is None: return m
    for n in list(nt.nodes):
        if n.type != 'MIX' or not n.inputs[0].is_linked or n.inputs[0].links[0].from_node.name != "lime_cov": continue
        a, o = (6, 2) if n.data_type == 'RGBA' else (2, 0)
        src = n.inputs[a].links[0].from_socket if n.inputs[a].is_linked else None
        for l in list(n.outputs[o].links):
            to = l.to_socket
            if src: nt.links.new(src, to)
            else: nt.links.remove(l); to.default_value = n.inputs[a].default_value
    out = next(n for n in nt.nodes if n.type == 'OUTPUT_MATERIAL'); keep = set(); stack = [out]
    while stack:
        n = stack.pop()
        if n.name in keep: continue
        keep.add(n.name)
        for i in n.inputs:
            for l in i.links: stack.append(l.from_node)
    for n in list(nt.nodes):
        if n.name not in keep: nt.nodes.remove(n)
    return m


def _attr(N, name):
    a = N("ShaderNodeAttribute"); a.attribute_type = 'GEOMETRY'; a.attribute_name = name; return a


def _ramp(N, c0, c1, pos=(0.0, 1.0)):
    r = N("ShaderNodeValToRGB"); e = r.color_ramp.elements
    e[0].color = tuple(c0) + (1,); e[1].color = tuple(c1) + (1,); e[0].position = pos[0]; e[1].position = pos[1]
    return r


def _noise(N, L, src, scale, detail=6, rough=0.55):
    n = N("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
    n.inputs["Roughness"].default_value = rough; L(src, n.inputs[0]); return n


def mortar_wet_mat():
    '''известковый раствор с песком: мокрый (тёмный, блестит) / подсохший (светлый, матовый) по атрибуту wet'''
    m, nt, bs = _mat_new("lib_mortar_wet"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]; wet = _attr(N, "wet")
    n1 = _noise(N, L, co, 12.0, 8); gr = _noise(N, L, co, 420.0, 2); n3 = _noise(N, L, co, 3.0, 3)
    base = _ramp(N, (0.17, 0.158, 0.135), (0.27, 0.255, 0.22)); L(n1.outputs["Fac"], base.inputs[0])
    tint = N("ShaderNodeMix"); tint.data_type = 'RGBA'; L(n3.outputs["Fac"], tint.inputs[0]); L(base.outputs[0], tint.inputs[6]); tint.inputs[7].default_value = (0.24, 0.21, 0.155, 1)
    gm = N("ShaderNodeMapRange"); gm.inputs[1].default_value = 0.6; gm.inputs[2].default_value = 0.74; L(gr.outputs["Fac"], gm.inputs[0])
    sc = N("ShaderNodeMix"); sc.data_type = 'RGBA'; L(gm.outputs[0], sc.inputs[0]); L(tint.outputs[2], sc.inputs[6]); sc.inputs[7].default_value = (0.15, 0.115, 0.07, 1)
    dk = N("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], dk.inputs[0]); L(sc.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (0.62, 0.62, 0.6, 1)
    L(dk.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.9; rg.inputs[4].default_value = 0.25; L(wet.outputs["Fac"], rg.inputs[0])
    rn = N("ShaderNodeMath"); rn.operation = 'MULTIPLY_ADD'; L(n1.outputs["Fac"], rn.inputs[0]); rn.inputs[1].default_value = 0.3; L(rg.outputs[0], rn.inputs[2])
    L(rn.outputs[0], bs.inputs["Roughness"])
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(gr.outputs["Fac"], bh.inputs[0]); bh.inputs[1].default_value = 0.3; L(n1.outputs["Fac"], bh.inputs[2])
    bk = N("ShaderNodeMapRange"); bk.inputs[3].default_value = 0.5; bk.inputs[4].default_value = 0.18; L(wet.outputs["Fac"], bk.inputs[0])
    bp = N("ShaderNodeBump"); bp.inputs["Distance"].default_value = 0.003; L(bk.outputs[0], bp.inputs["Strength"]); L(bh.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def mortar_inner_mat():
    '''выемка корыта: дерево под коркой засохшего раствора (корка гуще ниже и пятнами)'''
    m, nt, bs = _mat_new("lib_mortar_trough_inner"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    mp = N("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (3.0, 60.0, 60.0); L(co, mp.inputs[0])
    fib = _noise(N, L, mp.outputs[0], 1.0, 10)
    wood = _ramp(N, (0.05, 0.044, 0.035), (0.13, 0.115, 0.09)); L(fib.outputs["Fac"], wood.inputs[0])
    blot = _noise(N, L, co, 9.0, 6, 0.6)
    sp = N("ShaderNodeSeparateXYZ"); L(co, sp.inputs[0])
    cv = N("ShaderNodeMath"); cv.operation = 'MULTIPLY_ADD'; L(sp.outputs[2], cv.inputs[0]); cv.inputs[1].default_value = -3.0; L(blot.outputs["Fac"], cv.inputs[2])
    cm = N("ShaderNodeMapRange"); cm.inputs[1].default_value = 0.42; cm.inputs[2].default_value = 0.5; L(cv.outputs[0], cm.inputs[0])
    n2 = _noise(N, L, co, 45.0, 6)
    crust = _ramp(N, (0.29, 0.28, 0.25), (0.47, 0.455, 0.41)); L(n2.outputs["Fac"], crust.inputs[0])
    mx = N("ShaderNodeMix"); mx.data_type = 'RGBA'; L(cm.outputs[0], mx.inputs[0]); L(wood.outputs[0], mx.inputs[6]); L(crust.outputs[0], mx.inputs[7])
    L(mx.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(cm.outputs[0], bh.inputs[0]); bh.inputs[1].default_value = 0.6; L(n2.outputs["Fac"], bh.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.003; L(bh.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    add_lime(m)
    return m


def lime_putty_mat():
    '''известковое тесто в яме: сливочно-белое, мокрое местами, корка с трещинами по атрибуту crust'''
    m, nt, bs = _mat_new("lib_lime_putty"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]; wet = _attr(N, "wet"); cr = _attr(N, "crust"); dirt = _attr(N, "dirt")
    n1 = _noise(N, L, co, 5.0, 6)
    base = _ramp(N, (0.39, 0.38, 0.35), (0.5, 0.49, 0.455)); L(n1.outputs["Fac"], base.inputs[0])
    dn = _noise(N, L, co, 3.0, 4)
    dv = N("ShaderNodeMath"); dv.operation = 'MULTIPLY'; dv.use_clamp = True; L(dirt.outputs["Fac"], dv.inputs[0]); L(dn.outputs["Fac"], dv.inputs[1])
    dv2 = N("ShaderNodeMath"); dv2.operation = 'MULTIPLY'; dv2.use_clamp = True; L(dv.outputs[0], dv2.inputs[0]); dv2.inputs[1].default_value = 1.8
    dc = N("ShaderNodeMix"); dc.data_type = 'RGBA'; L(dv2.outputs[0], dc.inputs[0]); L(base.outputs[0], dc.inputs[6]); dc.inputs[7].default_value = (0.25, 0.215, 0.165, 1)
    # трещины корки: Вороной (до края) с искажением
    dis = _noise(N, L, co, 14.0, 3)
    vm = N("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'; L(dis.outputs["Color"], vm.inputs[0]); vm.inputs[1].default_value = (0.035, 0.035, 0.035); L(co, vm.inputs[2])
    vo = N("ShaderNodeTexVoronoi"); vo.feature = 'DISTANCE_TO_EDGE'; vo.inputs["Scale"].default_value = 8.5; L(vm.outputs[0], vo.inputs["Vector"])
    ck = N("ShaderNodeMapRange"); ck.inputs[1].default_value = 0.0; ck.inputs[2].default_value = 0.02; ck.inputs[3].default_value = 1.0; ck.inputs[4].default_value = 0.0
    L(vo.outputs["Distance"], ck.inputs[0])
    ck2 = N("ShaderNodeMath"); ck2.operation = 'MULTIPLY'; L(ck.outputs[0], ck2.inputs[0]); L(cr.outputs["Fac"], ck2.inputs[1])
    cc = N("ShaderNodeMix"); cc.data_type = 'RGBA'; L(ck2.outputs[0], cc.inputs[0]); L(dc.outputs[2], cc.inputs[6]); cc.inputs[7].default_value = (0.27, 0.26, 0.235, 1)
    wk = N("ShaderNodeMix"); wk.data_type = 'RGBA'; wk.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], wk.inputs[0]); L(cc.outputs[2], wk.inputs[6]); wk.inputs[7].default_value = (0.82, 0.82, 0.8, 1)
    L(wk.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.85; rg.inputs[4].default_value = 0.1; L(wet.outputs["Fac"], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(ck2.outputs[0], bh.inputs[0]); bh.inputs[1].default_value = -1.0; L(n1.outputs["Fac"], bh.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.5; bp.inputs["Distance"].default_value = 0.004; L(bh.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def lime_water_mat():
    '''известковая вода в луже: молочная, гладкая'''
    m, nt, bs = _mat_new("lib_water_lime")
    bs.inputs["Base Color"].default_value = (0.3, 0.3, 0.28, 1); bs.inputs["Roughness"].default_value = 0.04
    return m


def sand_mat():
    '''песок: зерно, мелкие камешки, сырость по атрибуту wet, рваный край по атрибуту mask'''
    m, nt, bs = _mat_new("lib_sand"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]; wet = _attr(N, "wet"); msk = _attr(N, "mask")
    n1 = _noise(N, L, co, 7.0, 6); gr = _noise(N, L, co, 900.0, 2); n3 = _noise(N, L, co, 2.0, 3)
    base = _ramp(N, (0.17, 0.135, 0.085), (0.25, 0.2, 0.125)); L(n1.outputs["Fac"], base.inputs[0])
    t2 = N("ShaderNodeMix"); t2.data_type = 'RGBA'; t2.inputs[0].default_value = 0.0; L(n3.outputs["Fac"], t2.inputs[0]); L(base.outputs[0], t2.inputs[6]); t2.inputs[7].default_value = (0.2, 0.18, 0.14, 1)
    gv = N("ShaderNodeMapRange"); gv.inputs[3].default_value = 0.7; gv.inputs[4].default_value = 1.2; L(gr.outputs["Fac"], gv.inputs[0])
    gc = N("ShaderNodeMix"); gc.data_type = 'RGBA'; gc.blend_type = 'MULTIPLY'; gc.inputs[0].default_value = 1.0; L(t2.outputs[2], gc.inputs[6]); L(gv.outputs[0], gc.inputs[7])
    vo = N("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 160.0; L(co, vo.inputs["Vector"])
    pk = N("ShaderNodeMapRange"); pk.inputs[1].default_value = 0.12; pk.inputs[2].default_value = 0.06; L(vo.outputs["Distance"], pk.inputs[0])
    pr = N("ShaderNodeMath"); pr.operation = 'GREATER_THAN'; L(vo.outputs["Color"], pr.inputs[0]); pr.inputs[1].default_value = 0.82
    pm = N("ShaderNodeMath"); pm.operation = 'MULTIPLY'; L(pk.outputs[0], pm.inputs[0]); L(pr.outputs[0], pm.inputs[1])
    pc = N("ShaderNodeMix"); pc.data_type = 'RGBA'; L(pm.outputs[0], pc.inputs[0]); L(gc.outputs[2], pc.inputs[6]); pc.inputs[7].default_value = (0.09, 0.08, 0.065, 1)
    dk = N("ShaderNodeMix"); dk.data_type = 'RGBA'; dk.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], dk.inputs[0]); L(pc.outputs[2], dk.inputs[6]); dk.inputs[7].default_value = (0.55, 0.55, 0.55, 1)
    L(dk.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.95; rg.inputs[4].default_value = 0.6; L(wet.outputs["Fac"], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(pm.outputs[0], bh.inputs[0]); bh.inputs[1].default_value = 0.8; L(gr.outputs["Fac"], bh.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.45; bp.inputs["Distance"].default_value = 0.002; L(bh.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    L(msk.outputs["Fac"], bs.inputs["Alpha"])
    return m


def quicklime_mat():
    '''комья негашёной извести: меловые, серовато-белые'''
    m, nt, bs = _mat_new("lib_quicklime"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    n1 = _noise(N, L, co, 18.0, 8, 0.62)
    base = _ramp(N, (0.24, 0.235, 0.215), (0.38, 0.37, 0.345)); L(n1.outputs["Fac"], base.inputs[0])
    L(base.outputs[0], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.96
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.6; bp.inputs["Distance"].default_value = 0.003; L(n1.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def stone_hewn_mat():
    '''свежетёсаный известняк: светлее бута; на тёсаных гранях (атрибут dressed) рисунок камня приглушён, косые борозды
    от тёски в своих координатах камня (атрибут lco); на рваных гранях и сколах - фактура скалы'''
    m = img_mat("lib_stone_hewn", "rock_face_03", (0.26, 0.23, 0.182), 0.55, coord='OBJECT', nor=0.35, val_var=0.12, hue_var=0.012, sat=0.5, rebuild=True)
    nt = m.node_tree; L = nt.links.new; N = nt.nodes.new
    bs = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'); nm = next(n for n in nt.nodes if n.type == 'NORMAL_MAP')
    lco = _attr(N, "lco"); dr = _attr(N, "dressed"); rn = _attr(N, "piece_rnd")
    dis = _noise(N, L, lco.outputs["Vector"], 9.0, 3)
    vm = N("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'; L(dis.outputs["Color"], vm.inputs[0]); vm.inputs[1].default_value = (0.012, 0.012, 0.012); L(lco.outputs["Vector"], vm.inputs[2])
    wv = N("ShaderNodeTexWave"); wv.wave_type = 'BANDS'; wv.bands_direction = 'DIAGONAL'; wv.wave_profile = 'SAW'
    wv.inputs["Scale"].default_value = 34.0; wv.inputs["Distortion"].default_value = 0.8; wv.inputs["Detail"].default_value = 1.5
    L(vm.outputs[0], wv.inputs["Vector"]); L(rn.outputs["Fac"], wv.inputs["Phase Offset"])
    br = _noise(N, L, lco.outputs["Vector"], 22.0, 2)
    bm_ = N("ShaderNodeMapRange"); bm_.inputs[1].default_value = 0.25; bm_.inputs[2].default_value = 0.75; bm_.inputs[3].default_value = 0.55; L(br.outputs["Fac"], bm_.inputs[0])
    hm = N("ShaderNodeMath"); hm.operation = 'MULTIPLY'; L(wv.outputs["Fac"], hm.inputs[0]); L(dr.outputs["Fac"], hm.inputs[1])
    hm2 = N("ShaderNodeMath"); hm2.operation = 'MULTIPLY'; L(hm.outputs[0], hm2.inputs[0]); L(bm_.outputs[0], hm2.inputs[1])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 1.0; bp.inputs["Distance"].default_value = 0.008
    L(hm2.outputs[0], bp.inputs["Height"]); L(nm.outputs[0], bp.inputs["Normal"]); L(bp.outputs[0], bs.inputs["Normal"])
    ns = N("ShaderNodeMapRange"); ns.inputs[3].default_value = 0.55; ns.inputs[4].default_value = 0.1; L(dr.outputs["Fac"], ns.inputs[0]); L(ns.outputs[0], nm.inputs["Strength"])
    src = bs.inputs["Base Color"].links[0].from_socket
    fm = N("ShaderNodeMath"); fm.operation = 'MULTIPLY'; L(dr.outputs["Fac"], fm.inputs[0]); fm.inputs[1].default_value = 0.5
    fl = N("ShaderNodeMix"); fl.data_type = 'RGBA'; L(fm.outputs[0], fl.inputs[0]); L(src, fl.inputs[6]); fl.inputs[7].default_value = (0.25, 0.222, 0.176, 1)
    lt = N("ShaderNodeMix"); lt.data_type = 'RGBA'; lt.blend_type = 'SCREEN'; L(dr.outputs["Fac"], lt.inputs[0]); L(fl.outputs[2], lt.inputs[6]); lt.inputs[7].default_value = (0.05, 0.045, 0.038, 1)
    gk = N("ShaderNodeMath"); gk.operation = 'MULTIPLY'; L(hm2.outputs[0], gk.inputs[0]); gk.inputs[1].default_value = 0.16
    gd = N("ShaderNodeMix"); gd.data_type = 'RGBA'; gd.blend_type = 'MULTIPLY'; L(gk.outputs[0], gd.inputs[0]); L(lt.outputs[2], gd.inputs[6]); gd.inputs[7].default_value = (0.55, 0.55, 0.55, 1)
    L(gd.outputs[2], bs.inputs["Base Color"])
    return m


def site_ground_mat():
    '''земля стройплощадки: вытоптанная, атрибуты точек wet, mask (рваный край), print (следы), dust (каменная пыль), sand (песок), lime (известь)'''
    m, nt, bs = _mat_new("lib_site_ground"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    wet = _attr(N, "wet"); msk = _attr(N, "mask"); prt = _attr(N, "print"); dst = _attr(N, "dust"); snd = _attr(N, "sand")
    n1 = _noise(N, L, co, 9.0, 10); n2 = _noise(N, L, co, 60.0, 6); n3 = _noise(N, L, co, 3.5, 4); gr = _noise(N, L, co, 700.0, 2)
    earth = _ramp(N, (0.045, 0.036, 0.025), (0.095, 0.076, 0.052)); L(n1.outputs["Fac"], earth.inputs[0])
    # пыль: пятнами, светлая серо-бежевая
    dcol = _ramp(N, (0.15, 0.138, 0.115), (0.25, 0.232, 0.195)); L(n2.outputs["Fac"], dcol.inputs[0])
    dm = N("ShaderNodeMath"); dm.operation = 'MULTIPLY_ADD'; L(n3.outputs["Fac"], dm.inputs[0]); dm.inputs[1].default_value = 0.9; dm.inputs[2].default_value = -0.45
    dm2 = N("ShaderNodeMath"); dm2.operation = 'ADD'; dm2.use_clamp = True; L(dst.outputs["Fac"], dm2.inputs[0]); L(dm.outputs[0], dm2.inputs[1])
    dm3 = N("ShaderNodeMath"); dm3.operation = 'MULTIPLY'; dm3.use_clamp = True; L(dm2.outputs[0], dm3.inputs[0]); L(dst.outputs["Fac"], dm3.inputs[1])
    dm4 = N("ShaderNodeMath"); dm4.operation = 'POWER'; L(dm3.outputs[0], dm4.inputs[0]); dm4.inputs[1].default_value = 0.6
    c1 = N("ShaderNodeMix"); c1.data_type = 'RGBA'; L(dm4.outputs[0], c1.inputs[0]); L(earth.outputs[0], c1.inputs[6]); L(dcol.outputs[0], c1.inputs[7])
    # песок
    scol = _ramp(N, (0.22, 0.17, 0.10), (0.32, 0.25, 0.155)); L(n2.outputs["Fac"], scol.inputs[0])
    sm = N("ShaderNodeMath"); sm.operation = 'MULTIPLY'; sm.use_clamp = True; L(snd.outputs["Fac"], sm.inputs[0]); sm.inputs[1].default_value = 1.1
    c2 = N("ShaderNodeMix"); c2.data_type = 'RGBA'; L(sm.outputs[0], c2.inputs[0]); L(c1.outputs[2], c2.inputs[6]); L(scol.outputs[0], c2.inputs[7])
    # следы - примятая темнее
    pm = N("ShaderNodeMath"); pm.operation = 'MULTIPLY'; pm.inputs[1].default_value = 0.35; L(prt.outputs["Fac"], pm.inputs[0])
    c3 = N("ShaderNodeMix"); c3.data_type = 'RGBA'; c3.blend_type = 'MULTIPLY'; L(pm.outputs[0], c3.inputs[0]); L(c2.outputs[2], c3.inputs[6]); c3.inputs[7].default_value = (0.6, 0.6, 0.6, 1)
    c4 = N("ShaderNodeMix"); c4.data_type = 'RGBA'; c4.blend_type = 'MULTIPLY'; L(wet.outputs["Fac"], c4.inputs[0]); L(c3.outputs[2], c4.inputs[6]); c4.inputs[7].default_value = (0.45, 0.45, 0.45, 1)
    L(c4.outputs[2], bs.inputs["Base Color"])
    rg = N("ShaderNodeMapRange"); rg.inputs[3].default_value = 0.93; rg.inputs[4].default_value = 0.18; L(wet.outputs["Fac"], rg.inputs[0]); L(rg.outputs[0], bs.inputs["Roughness"])
    L(msk.outputs["Fac"], bs.inputs["Alpha"])
    bh = N("ShaderNodeMath"); bh.operation = 'MULTIPLY_ADD'; L(n2.outputs["Fac"], bh.inputs[0]); bh.inputs[1].default_value = 0.6; L(n1.outputs["Fac"], bh.inputs[2])
    bh2 = N("ShaderNodeMath"); bh2.operation = 'MULTIPLY_ADD'; L(gr.outputs["Fac"], bh2.inputs[0]); L(sm.outputs[0], bh2.inputs[1]); L(bh.outputs[0], bh2.inputs[2])
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.35; bp.inputs["Distance"].default_value = 0.004; L(bh2.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    add_lime(m)
    return m


# ================= ОБЩИЕ КУСКИ =================
def site_pad(c, name, W, D, seed=0, center=(0.0, 0.0), step=0.025, holes=(), mounds=(), prints=(),
             lime=(), dust=(), sand=(), wet=(), lime_k=0.0, dust_k=0.0, sand_k=0.0, edge=3.2, base_h=0.006, mat=None, lime_prints=()):
    '''пятно земли W x D вокруг center: holes - прямоугольники без земли [(x0, y0, x1, y1)];
    mounds - бугры [(x, y, rx, ry, h)]; prints - следы ног [(x, y, угол)] (носок по +u);
    lime/dust/sand/wet - пятна [(x, y, r, сила)]; lime_prints - номера следов, на которых известь (белые следы).
    Атрибуты точек: wet, mask, print, dust, sand, lime. Материал lib_site_ground.'''
    random.seed(seed)
    cx0, cy0 = center; off = Vector((random.uniform(0, 40), random.uniform(0, 40), 2.0))
    nx, ny = int(W / step) + 1, int(D / step) + 1
    bm = bmesh.new(); lay = {k: bm.verts.layers.float.new(k) for k in ("wet", "mask", "print", "lime", "dust", "sand")}
    lp = {i: k for i, k in lime_prints} if lime_prints and isinstance(lime_prints[0], tuple) else {i: 0.8 for i in lime_prints}
    def spots(lst, x, y, p2, base):
        v = base
        for (sx, sy, r, k) in lst:
            d = math.hypot(x - sx, y - sy) + noise.noise(p2 * 7 + off) * r * 0.35
            v = max(v, k * min(1.0, max(0.0, (r - d) / (r * 0.45))))
        return v
    grid = []
    for j in range(ny):
        row = []
        for i in range(nx):
            x = cx0 - W / 2 + i * step; y = cy0 - D / 2 + j * step; p2 = Vector((x, y, 0))
            h = base_h + noise.noise(p2 * 3 + off) * 0.003 + noise.noise(p2 * 14 + off) * 0.0012
            mnd = 0.0
            for (mx, my, rx, ry, mh) in mounds:
                d = math.hypot((x - mx) / rx, (y - my) / ry) + noise.noise(p2 * 2.5 + off) * 0.12
                if d < 1:
                    g = (1 - d * d) ** 1.5; mnd = max(mnd, g)
                    h += mh * g * (1 + 0.15 * noise.noise(p2 * 6 + off)) + g * 0.012 * noise.noise(p2 * 9 + off)
            dep = 0.0; rim = 0.0; plime = 0.0
            for k_, (px, py, ang) in enumerate(prints):
                u = (x - px) * math.cos(ang) + (y - py) * math.sin(ang); v = -(x - px) * math.sin(ang) + (y - py) * math.cos(ang)
                if abs(u) > 0.2 or abs(v) > 0.1: continue
                hw = 0.048 * (1 - 0.22 * math.exp(-((u + 0.01) / 0.04) ** 2)) * (1.08 if u > 0.03 else 1.0)
                r = math.hypot(u / 0.132, v / hw)
                if r < 1.4:
                    g = max(0.0, 1 - r ** 6)
                    dep = max(dep, g * 0.006 * (1.0 if u > -0.06 else 0.85))
                    rim = max(rim, math.exp(-((r - 1.1) / 0.15) ** 2) * 0.0018)
                    if k_ in lp: plime = max(plime, g * lp[k_])
            h = h - dep + rim
            vv = bm.verts.new((x, y, max(0.0008, h)))
            vv[lay["print"]] = min(1.0, dep / 0.005)
            vv[lay["wet"]] = spots(wet, x, y, p2, 0.0)
            vv[lay["lime"]] = min(1.0, max(spots(lime, x, y, p2, lime_k), plime * 1.1))
            vv[lay["dust"]] = spots(dust, x, y, p2, dust_k)
            vv[lay["sand"]] = spots(sand, x, y, p2, sand_k)
            rr = math.hypot((x - cx0) / (W / 2), (y - cy0) / (D / 2))
            vv[lay["mask"]] = min(1.0, max(0.0, (1 - rr) * edge + noise.noise(p2 * 2.2 + off) * 0.9, mnd * 1.5))
            row.append(vv)
        grid.append(row)
    for j in range(ny - 1):
        for i in range(nx - 1):
            xc = cx0 - W / 2 + (i + 0.5) * step; yc = cy0 - D / 2 + (j + 0.5) * step
            if any(x0 < xc < x1 and y0 < yc < y1 for (x0, y0, x1, y1) in holes): continue
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])); f.smooth = True
    loose = [v for v in bm.verts if not v.link_faces]
    if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat or site_ground_mat())
    o = bpy.data.objects.new(name, me); c.objects.link(o)
    return o


def riven_plank(mb, a, b, up, w=0.26, t=0.05, mis=(1, 1, 2), rnd=None, wedge=0.4, twist=0.05, irr=1.0, nw=10, ntk=3,
                rings=None, hewn=True, bark_edge=False, bark_mi=0, bow=1.0):
    '''колотая плаха от a до b (ось по центру сечения), up - нормаль к пласти. Сечение - неровный клин, толще к краю +s
    (там была кора, bark_edge - остался обзол). Пласти волнистые (раскол по волокну), кромки гуляют, плаха чуть скручена,
    торцы рубленые. mis = (пласть, кромка, торец). UV: U по обводу, V вдоль (метры).'''
    a = Vector(a); b = Vector(b); Y = b - a; Ln = Y.length; Y.normalize()
    U = Vector(up); U = (U - Y * U.dot(Y)).normalized(); S = Y.cross(U)
    rnd = random.random() if rnd is None else rnd; seed = rnd * 37.0
    m = rings or max(8, int(Ln / 0.035))
    def th(x): return t * (1 - wedge * (0.5 - x / w))
    prof = []
    for i in range(nw + 1): prof.append((-w / 2 + w * i / nw, -1, 'face' if i < nw else 'thick'))
    for i in range(1, ntk): prof.append((w / 2, -1 + 2 * i / ntk, 'thick'))
    for i in range(nw + 1): prof.append((w / 2 - w * i / nw, 1, 'face' if i < nw else 'thin'))
    for i in range(1, ntk): prof.append((-w / 2, 1 - 2 * i / ntk, 'thin'))
    np_ = len(prof)
    if hewn:
        def _fac(): return [(random.uniform(-0.45, 0.45), random.uniform(-0.6, 0.6), random.uniform(0.0, 0.02)) for _ in range(random.randint(2, 4))]
        F0, F1 = _fac(), _fac()
    def dcut(F, x, z): return max(0.0, max(cc + aa * x + bb * z for aa, bb, cc in F))
    wb = random.uniform(-1, 1); tw0 = random.uniform(-1, 1) * twist * irr
    bowz = random.uniform(-1, 1) * 0.012 * Ln * irr * bow; bows = random.uniform(-1, 1) * 0.006 * Ln * irr * bow
    rings_v = []
    for j in range(m):
        tt = j / (m - 1); y = (tt - 0.5) * Ln
        wv = 1 + 0.07 * irr * noise.noise(Vector((tt * 3.1, seed, 0.0)))
        sh = 0.012 * irr * noise.noise(Vector((tt * 2.3, seed, 5.0)))
        ang = tw0 * (tt - 0.5) * 2
        ca, sa = math.cos(ang), math.sin(ang)
        off = Vector((bows * math.sin(math.pi * tt), 0.0, bowz * math.sin(math.pi * tt)))
        ring = []
        for (xp, side, typ) in prof:
            x = xp * wv + sh
            z = side * th(xp) / 2
            if abs(side) == 1:
                z += side * irr * (0.0055 * noise.noise(Vector((xp * 4.0, y * 1.6, seed))) + 0.0016 * noise.noise(Vector((xp * 28.0, y * 11.0, seed + 2.0))))
                z += irr * 0.004 * noise.noise(Vector((xp * 2.0, y * 0.8, seed + 7.0)))
            else:
                x += irr * 0.004 * noise.noise(Vector((z * 40.0, y * 5.0, seed + 3.0)))
            xr, zr = x * ca - z * sa, x * sa + z * ca
            yy = y
            if hewn:
                s1 = Ln / 2 - dcut(F1, xp, side * t / 2); s0 = -Ln / 2 + dcut(F0, xp, side * t / 2)
                if yy > s1: yy = s1
                if yy < s0: yy = s0
            p = a + Y * (Ln / 2) + S * (xr + off.x) + Y * yy + U * (zr + off.z)
            ring.append(mb.bm.verts.new(p))
        rings_v.append((ring, y))
    perim = [0.0]
    for i in range(np_):
        p0 = prof[i]; p1 = prof[(i + 1) % np_]
        perim.append(perim[-1] + math.hypot(p1[0] - p0[0], (p1[1] - p0[1]) * t / 2))
    ou = rnd * 5.0; old_r = mb.cur_r; mb.cur_r = 10.0
    for j in range(m - 1):
        (r0, y0), (r1, y1) = rings_v[j], rings_v[j + 1]
        for i in range(np_):
            k = (i + 1) % np_; typ = prof[i][2]
            mi = mis[0] if typ == 'face' else (bark_mi if (typ == 'thick' and bark_edge) else mis[1])
            mb.face((r0[i], r0[k], r1[k], r1[i]), ((ou + perim[i], y0), (ou + perim[i + 1], y0), (ou + perim[i + 1], y1), (ou + perim[i], y1)), mi, rnd, True)
    core = w / 2 + random.uniform(0.12, 0.3)
    for idx in (0, m - 1):
        ring = rings_v[idx][0]
        cen = sum((v.co for v in ring), Vector()) / len(ring)
        inner = [mb.bm.verts.new(cen + (v.co - cen) * 0.55 + Y * ((0.003 if idx == 0 else -0.003))) for v in ring]
        uv0 = [(core + xp, side * t / 2) for (xp, side, _) in prof]
        uv1 = [(core + xp * 0.55, side * t / 2 * 0.55) for (xp, side, _) in prof]
        for i in range(np_):
            k = (i + 1) % np_
            if idx == 0: mb.face((ring[k], ring[i], inner[i], inner[k]), (uv0[k], uv0[i], uv1[i], uv1[k]), mis[2], rnd, False)
            else: mb.face((ring[i], ring[k], inner[k], inner[i]), (uv0[i], uv0[k], uv1[k], uv1[i]), mis[2], rnd, False)
        cv = mb.bm.verts.new(cen)
        for i in range(np_):
            k = (i + 1) % np_
            if idx == 0: mb.face((inner[k], inner[i], cv), (uv1[k], uv1[i], (core, 0)), mis[2], rnd, False)
            else: mb.face((inner[i], inner[k], cv), (uv1[i], uv1[k], (core, 0)), mis[2], rnd, False)
    mb.cur_r = old_r


def end_weathered_mat(M):
    '''торец старой колоды: как lib_firewood_end, но кольца бледнее и мельче рельеф (для больших рубленых торцов)'''
    m = bpy.data.materials.get("lib_end_weathered")
    if m: return m
    m = M["end"].copy(); m.name = "lib_end_weathered"
    for n in m.node_tree.nodes:
        if n.type == 'BUMP': n.inputs["Strength"].default_value = 0.1
        if n.type == 'VALTORGB' and abs(n.color_ramp.elements[0].color[0] - 0.125) < 0.002:
            n.color_ramp.elements[0].color = (0.118, 0.102, 0.083, 1); n.color_ramp.elements[1].color = (0.098, 0.084, 0.068, 1)
    return m


def swap_mat(o, old, new):
    me = o.data; names = [mm.name if mm else "" for mm in me.materials]
    if old.name not in names: return
    oi = names.index(old.name); me.materials.append(new); ni = len(me.materials) - 1
    for pl in me.polygons:
        if pl.material_index == oi: pl.material_index = ni


def hollow_log(c, name, M, L, R, f, cut, depth, inner, seed=0, detail=7, rings=88, knots=5, rnd=0.93, groove=0.016, top_inner=True):
    '''долблёная колода (часть бревна корой вниз, торцы рубленые), выемка выбрана теслом: cut = (длина, ширина),
    depth - глубина от верха. Возвращает (объект, z верха, z дна, резец) - резец не удалён (для пересечения с содержимым).'''
    random.seed(seed)
    mb = MB()
    slab(mb, (-L / 2, 0, 0.0), (L / 2, 0, 0.0), (0, 0, 1), R=R, f=f, bark_up=False, rnd=rnd, detail=detail, rings=rings, knots=knots, hewn=True)
    log = mb.obj(name, [M["bark"], M["split"], M["end"]], c)
    bpy.context.view_layer.update()
    top = max(v.co.z for v in log.data.vertices)
    cm = MB(); tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=30, use_grid_fill=True)
    sx, sy = cut; zc = top + 0.04; sz = 2 * (depth + 0.04); ctr = Vector((0, 0, zc))
    off = Vector((random.uniform(0, 50), random.uniform(0, 50), 2.0))
    for v in tmp.verts:
        p = v.co.copy(); linf = max(abs(p.x), abs(p.y), abs(p.z)); l2 = p.length
        if l2 > 0: p = p * ((linf / l2) ** 0.6)
        q = Vector((p.x * sx, p.y * sy, p.z * sz))
        nn = Vector((p.x / sx, p.y / sy, p.z / sz)); nn = nn.normalized() if nn.length else Vector((0, 0, -1))
        q.x += noise.noise(p * 2.0 + off) * 0.05 * abs(p.x) * 2
        q.y += noise.noise(p * 1.7 + off * 1.3) * 0.018
        q.z += noise.noise(p * 1.9 + off * 0.7) * 0.02 * (0.5 - p.z)
        dd, _pts = noise.voronoi(Vector((q.x * 9.0, q.y * 16.0, q.z * 16.0)) + off)
        q += nn * (dd[0] ** 1.6) * groove
        q += nn * noise.noise(q * 45 + off) * 0.0018
        v.co = ctr + q
    vm = {v: cm.bm.verts.new(v.co) for v in tmp.verts}
    for fc in tmp.faces:
        vs_ = [vm[v] for v in fc.verts]; cm.face(vs_, [(vv.co.x, vv.co.y) for vv in vs_], 0, 0.97, False)
    tmp.free()
    cutter = cm.obj(name + "_cutter", [inner], c)
    mod = log.modifiers.new("hollow", 'BOOLEAN'); mod.operation = 'DIFFERENCE'; mod.object = cutter; mod.solver = 'EXACT'
    try: mod.material_mode = 'TRANSFER'
    except Exception: pass
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(log.evaluated_get(dg))
    log.modifiers.clear(); old = log.data; log.data = me; bpy.data.meshes.remove(old); me.name = name
    names = [mm.name if mm else "" for mm in me.materials]
    ii = names.index(inner.name); si = names.index(M["split"].name)
    for pl in me.polygons:
        if top_inner and pl.material_index == si and pl.normal.z > 0.6: pl.material_index = ii
        if pl.material_index == ii: pl.use_smooth = True
    cutter.hide_render = True; cutter.hide_viewport = True
    bot = top - depth
    return log, top, bot, cutter


def heightfield_solid(name, x0, x1, y0, y1, step, zfun, zbot, mats_, coll, attrs=None):
    '''замкнутое тело: верх - поверхность z = zfun(x, y), низ - плоскость zbot. attrs - {имя: функция(x, y)} атрибуты точек.'''
    nx = int((x1 - x0) / step) + 1; ny = int((y1 - y0) / step) + 1
    bm = bmesh.new(); lays = {k: bm.verts.layers.float.new(k) for k in (attrs or {})}
    top = []; bot = []
    for j in range(ny):
        rt = []; rb = []
        for i in range(nx):
            x = x0 + (x1 - x0) * i / (nx - 1); y = y0 + (y1 - y0) * j / (ny - 1)
            v = bm.verts.new((x, y, zfun(x, y)))
            for k, fn in (attrs or {}).items(): v[lays[k]] = fn(x, y)
            rt.append(v)
            if i in (0, nx - 1) or j in (0, ny - 1): rb.append(bm.verts.new((x, y, zbot)))
            else: rb.append(None)
        top.append(rt); bot.append(rb)
    for j in range(ny - 1):
        for i in range(nx - 1):
            f = bm.faces.new((top[j][i], top[j][i + 1], top[j + 1][i + 1], top[j + 1][i])); f.smooth = True
    ring_t = [top[0][i] for i in range(nx)] + [top[j][nx - 1] for j in range(1, ny)] + [top[ny - 1][i] for i in range(nx - 2, -1, -1)] + [top[j][0] for j in range(ny - 2, 0, -1)]
    ring_b = [bot[0][i] for i in range(nx)] + [bot[j][nx - 1] for j in range(1, ny)] + [bot[ny - 1][i] for i in range(nx - 2, -1, -1)] + [bot[j][0] for j in range(ny - 2, 0, -1)]
    n = len(ring_t)
    for k in range(n):
        k2 = (k + 1) % n
        bm.faces.new((ring_t[k2], ring_t[k], ring_b[k], ring_b[k2]))
    bm.faces.new(list(reversed(ring_b)))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mm in mats_: me.materials.append(mm)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def heightfield_open(name, ctr, R, step, zfun, mats_, coll, cut=0.004):
    '''открытая поверхность z = zfun(x, y) в квадрате 2R вокруг ctr; грани, где все вершины ниже cut, выброшены (круглый край)'''
    nx = int(2 * R / step) + 1
    bm = bmesh.new(); g = []
    for j in range(nx):
        row = []
        for i in range(nx):
            x = ctr[0] - R + 2 * R * i / (nx - 1); y = ctr[1] - R + 2 * R * j / (nx - 1)
            row.append(bm.verts.new((x, y, zfun(x, y))))
        g.append(row)
    for j in range(nx - 1):
        for i in range(nx - 1):
            q = (g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])
            if max(v.co.z for v in q) <= cut: continue
            f = bm.faces.new(q); f.smooth = True
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    for mm in mats_: me.materials.append(mm)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    return o


def bool_apply(o, cutter, op='INTERSECT'):
    mod = o.modifiers.new("b", 'BOOLEAN'); mod.operation = op; mod.object = cutter; mod.solver = 'EXACT'
    try: mod.material_mode = 'INDEX'
    except Exception: pass
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
    o.modifiers.clear(); old = o.data; o.data = me; nm = old.name; bpy.data.meshes.remove(old); me.name = nm
    return o


def set_point_attr(o, name, fn):
    '''атрибут точек по функции от координат (в системе объекта)'''
    me = o.data
    a = me.attributes.get(name) or me.attributes.new(name, 'FLOAT', 'POINT')
    a.data.foreach_set("value", [fn(v.co) for v in me.vertices])


def plate(mb, center, X, Y, outline, t, mi, rnd=None, taper=None):
    '''пластина по контуру outline [(u, v)] в осях X, Y (нормаль X x Y), толщина t (taper(u, v) - множитель толщины)'''
    C = Vector(center); X = Vector(X).normalized(); Y = Vector(Y).normalized(); Nn = X.cross(Y)
    rnd = random.random() if rnd is None else rnd
    def P(u, v, s):
        k = taper(u, v) if taper else 1.0
        return C + X * u + Y * v + Nn * (s * t / 2 * k)
    fr = [mb.bm.verts.new(P(u, v, 1)) for u, v in outline]
    bk = [mb.bm.verts.new(P(u, v, -1)) for u, v in outline]
    cu = sum(u for u, v in outline) / len(outline); cv_ = sum(v for u, v in outline) / len(outline)
    cf = mb.bm.verts.new(P(cu, cv_, 1)); cb = mb.bm.verts.new(P(cu, cv_, -1))
    n = len(outline)
    for i in range(n):
        k = (i + 1) % n; (u0, v0), (u1, v1) = outline[i], outline[k]
        mb.face((fr[i], fr[k], cf), ((u0, v0), (u1, v1), (cu, cv_)), mi, rnd, True)
        mb.face((bk[k], bk[i], cb), ((u1, v1), (u0, v0), (cu, cv_)), mi, rnd, True)
        mb.face((fr[k], fr[i], bk[i], bk[k]), ((u1, 0), (u0, 0), (u0, t), (u1, t)), mi, rnd, False)


# ================= БИБЛИОТЕКА: загрузка, превью, запись =================
BACKUP_DIR = r"C:\Seneshal\Assets_backup"


def load_library(sc):
    '''подгрузить все коллекции lib_* из библиотеки (копией, не ссылкой) и показать их в сцене sc (исключёнными)'''
    with bpy.data.libraries.load(A.LIB_FILE, link=False) as (df, dt):
        dt.collections = [n for n in df.collections if bpy.data.collections.get(n) is None]
    got = [c for c in dt.collections if c]
    for c in got:
        if c.name not in sc.collection.children: sc.collection.children.link(c)
    return got


def preview_ground_holes(sc, holes=(), size=30.0):
    '''земля превью с прямоугольными дырами (для ям): holes = [(x0, y0, x1, y1)]'''
    g = A.preview_ground(sc, size)
    bm = bmesh.new(); h = size / 2
    xs = sorted(set([-h, h] + [v for (x0, y0, x1, y1) in holes for v in (x0, x1)]))
    ys = sorted(set([-h, h] + [v for (x0, y0, x1, y1) in holes for v in (y0, y1)]))
    vv = {(x, y): bm.verts.new((x, y, 0)) for x in xs for y in ys}
    for i in range(len(xs) - 1):
        for j in range(len(ys) - 1):
            cx = (xs[i] + xs[i + 1]) / 2; cy = (ys[j] + ys[j + 1]) / 2
            if any(x0 < cx < x1 and y0 < cy < y1 for (x0, y0, x1, y1) in holes): continue
            bm.faces.new((vv[(xs[i], ys[j])], vv[(xs[i + 1], ys[j])], vv[(xs[i + 1], ys[j + 1])], vv[(xs[i], ys[j + 1])]))
    bm.to_mesh(g.data); bm.free()
    return g


def lib_collections():
    return [c for c in bpy.data.collections if c.name.startswith("lib_") and c.asset_data is not None]


def mark(c, catalog, desc, tags):
    c.asset_mark(); ad = c.asset_data
    ad.catalog_id = A.CATS[catalog]; ad.description = desc
    for t in list(ad.tags): ad.tags.remove(t)
    for t in tags: ad.tags.new(t, skip_if_exists=True)
    ad.author = "Сенешаль (Claude)"
    ad.license = "Свои модели; текстуры Poly Haven CC0"


def preview(sc, c, path, view=(1.0, -1.25, 0.95), size=320, samples=48, lens=50.0, pad=1.0):
    '''миниатюра 320 px: видна только коллекция c и земля превью, камера с направления view'''
    win = bpy.context.window; prev_scene = win.scene; win.scene = sc
    vl = sc.view_layers[0]
    states = {}
    for lc in vl.layer_collection.children:
        states[lc.name] = lc.exclude; lc.exclude = (lc.name != c.name)
    g = A.preview_ground(sc, 20.0); g.hide_render = False
    bpy.context.view_layer.update()
    pts = []
    dg = bpy.context.evaluated_depsgraph_get()
    for o in c.all_objects:
        if o.hide_render or o.name.endswith(("_ground", "_earth")): continue
        if o.type == 'MESH':
            mw = o.matrix_world; bb = [mw @ Vector(v) for v in o.bound_box]; pts += bb
        elif o.type == 'EMPTY' and o.instance_collection:
            for oo in o.instance_collection.all_objects:
                if oo.type == 'MESH': pts += [o.matrix_world @ oo.matrix_world @ Vector(v) for v in oo.bound_box]
    mn = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
    mx = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
    ctr = (mn + mx) / 2; rad = max((p - ctr).length for p in pts) * pad
    cam_d = bpy.data.cameras.new("LIB_prev_cam"); cam_d.lens = lens
    cam = bpy.data.objects.new("LIB_prev_cam", cam_d); sc.collection.objects.link(cam)
    d = Vector(view).normalized(); fov = 2 * math.atan(18.0 / lens); dist = rad / math.sin(fov / 2)
    cam.location = ctr + d * dist
    cam.rotation_euler = (ctr - cam.location).to_track_quat('-Z', 'Y').to_euler()
    old = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples, sc.render.filepath, sc.render.image_settings.file_format)
    sc.camera = cam; sc.render.resolution_x = size; sc.render.resolution_y = size; sc.render.resolution_percentage = 100
    sc.cycles.samples = samples; sc.cycles.use_denoising = True; sc.render.filepath = path; sc.render.image_settings.file_format = 'PNG'
    try:
        bpy.ops.render.render(write_still=True, scene=sc.name)
    finally:
        sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage, sc.cycles.samples, sc.render.filepath, sc.render.image_settings.file_format = old
        bpy.data.objects.remove(cam); bpy.data.cameras.remove(cam_d)
        for lc in vl.layer_collection.children:
            if lc.name in states: lc.exclude = states[lc.name]
        win.scene = prev_scene
    with bpy.context.temp_override(id=c):
        bpy.ops.ed.lib_id_load_custom_preview(filepath=path)
    return path


def write_library(colls=None, backup=True):
    '''записать библиотеку целиком (все помеченные коллекции lib_*), со сжатием; прежняя - копией в BACKUP_DIR
    (папка вне Assets, чтобы Asset Browser не видел копии)'''
    import time
    colls = colls or lib_collections()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if backup and os.path.exists(A.LIB_FILE):
        shutil.copy2(A.LIB_FILE, os.path.join(BACKUP_DIR, "seneshal_assets_" + time.strftime("%Y-%m-%d_%H%M") + ".blend"))
    bpy.data.libraries.write(A.LIB_FILE, set(colls), path_remap='RELATIVE_ALL', fake_user=True, compress=True)
    return [c.name for c in colls]



# ================= РЕМОНТ: КОРЫТО ДЛЯ РАСТВОРА =================
def wooden_shovel(mbw, mbi, base, axis, side, M_unused=None, rnd=0.8):
    '''деревянная лопата-цельник с железной оковкой по кромке: base - середина нижней кромки, axis - вдоль черенка (вверх), side - поперёк'''
    Ax = Vector(axis).normalized(); S = Vector(side); S = (S - Ax * S.dot(Ax)).normalized()
    Lb, Wb = 0.34, 0.22
    out = []
    for i in range(9):   # низ: от левого к правому, чуть скруглён
        u = -Wb / 2 + Wb * i / 8; out.append((u * 0.97, 0.006 * (1 - (2 * u / Wb) ** 2)))
    for i in range(1, 7):  # правый бок вверх, сужение к плечу
        f = i / 6; out.append((Wb / 2 * (1 - 0.08 * f) - 0.03 * max(0.0, f - 0.75) * 4, Lb * f))
    for i in range(1, 6):  # плечо к черенку
        a = math.pi * i / 6; out.append((math.cos(a) * Wb / 2 * 0.72, Lb + math.sin(a) * 0.05))
    for i in range(6, 0, -1):
        f = i / 6; out.append((-(Wb / 2 * (1 - 0.08 * f) - 0.03 * max(0.0, f - 0.75) * 4), Lb * f))
    ctr = Vector(base)
    plate(mbw, ctr, S, Ax, out, 0.026, 1, rnd=rnd, taper=lambda u, v: 0.45 + 0.55 * min(1.0, v / Lb))
    tube(mbi, [ctr + S * (-Wb / 2 * 0.97 + 0.004) + Ax * 0.012] + [ctr + S * (u * 0.97) + Ax * (0.006 * (1 - (2 * u / Wb) ** 2) + 0.003) for u in [-Wb / 2 + Wb * i / 12 for i in range(1, 12)]] + [ctr + S * (Wb / 2 * 0.97 - 0.004) + Ax * 0.012],
         0.0055, 6, 0, cap=True)
    top = ctr + Ax * (Lb + 0.05)
    tube(mbw, [top - Ax * 0.06, top + Ax * 0.05], lambda t: 0.03 - 0.011 * t, 10, 1, cap=False, rnd=rnd)
    rot = Matrix((S, Ax, S.cross(Ax))).transposed()
    piece(mbw, top + Ax * 0.55, 0.0185, 1.05, 1, rot, (1, 1, 2), tilt=0.0, rnd=rnd, detail=3, irr=0.5, rings_n=40, hewn=True)
    return top + Ax * 1.07


def mortar_trough(sc, seed=61, name="lib_mortar_trough", L=2.3, R=0.37):
    '''корыто для раствора: долблёная колода (полбревна корой вниз, торцы рубленые, выемка теслом), в колоде известковый
    раствор, подтянутый гребком к одному концу (борозды, мокрый, у стенок подсох), корка и брызги извести по краям и снаружи;
    железный гребок в растворе, черенок на борту; куча песка с деревянной лопатой; вёдра Poly Haven;
    вокруг вытоптанная земля: брызги и комки раствора, белые следы, просыпанный песок, мокрые пятна.
    Работник стоит со стороны -y.'''
    random.seed(seed); c = new_coll(name, sc); M = mats()
    for k in ("bark", "split", "end", "iron"): add_lime(M[k])
    add_worn(M["split"])
    inner = mortar_inner_mat()
    cut_l, cut_w, depth = L - 0.36, 0.54, 0.19
    log, top, bot, cutter = hollow_log(c, name + "_log", M, L, R, 0.1, (cut_l, cut_w), depth, inner, seed, detail=6, rings=80, knots=4, rnd=0.9)
    swap_mat(log, M["end"], end_weathered_mat(M))
    dz = -0.03
    log.data.transform(Matrix.Translation((0, 0, dz))); cutter.data.transform(Matrix.Translation((0, 0, dz))); top += dz; bot += dz
    off = Vector((random.uniform(0, 30), random.uniform(0, 30), 4.0))
    def lime_log(co):
        h = max(0.0, top - co.z)
        edge = max(_smooth(cut_w / 2 + 0.07, cut_w / 2 - 0.01, abs(co.y)) * _smooth(cut_l / 2 + 0.1, cut_l / 2 - 0.1, abs(co.x)),
                   _smooth(cut_l / 2 + 0.07, cut_l / 2 - 0.01, abs(co.x)) * _smooth(cut_w / 2 + 0.06, cut_w / 2 - 0.06, abs(co.y)))
        v = 0.95 * edge * math.exp(-h / 0.03) + 0.55 * math.exp(-h / 0.12) * max(0.0, noise.noise(Vector((co.x * 2.5, co.y * 2.5, 7.7)) + off))
        v *= 1.0 + 0.35 * _smooth(0.3, -0.8, co.x)
        return min(1.0, v * (0.7 + 0.3 * noise.noise(co * 9 + off)))
    set_point_attr(log, "lime", lime_log)
    # раствор
    def zm(x, y):
        full = top - 0.075; thin = bot + 0.012
        k = _smooth(0.55, -0.25, x + 0.18 * noise.noise(Vector((y * 6, 0.5, 9)) + off))
        z = thin + (full - thin) * k + 0.009 * math.exp(-((k - 0.06) / 0.05) ** 2)
        z += 0.022 * k * math.exp(-((x + 0.45) / 0.35) ** 2)
        ph = noise.noise(Vector((x * 1.5, y * 2, 1)) + off) * 3.0
        fr = 0.6 * math.sin(y * 2 * math.pi / 0.05 + ph) + 0.4 * math.sin(y * 2 * math.pi / 0.021 + ph * 1.7)
        am = max(0.0, 0.35 + noise.noise(Vector((x * 3.0, y * 1.5, 5)) + off))
        z += 0.0035 * fr * am * k * _smooth(-0.95, -0.25, x)
        z += 0.011 * noise.noise(Vector((x * 7, y * 7, 0)) + off) + 0.007 * (abs(noise.noise(Vector((x * 16, y * 16, 2)) + off)) - 0.3) + 0.002 * noise.noise(Vector((x * 45, y * 45, 0)) + off)
        z += 0.012 * max(0.0, noise.noise(Vector((x * 4, y * 9, 6)) + off) - 0.25) * k
        z += 0.03 * _smooth(cut_w / 2 - 0.08, cut_w / 2, abs(y)) * k
        return z
    def wet_fn(x, y):
        return min(1.0, max(0.0, 0.95 - 0.6 * _smooth(cut_w / 2 - 0.1, cut_w / 2, abs(y)) - 0.4 * max(0.0, noise.noise(Vector((x * 5, y * 5, 3)) + off)) - 0.3 * _smooth(0.2, 0.7, x)))
    mort = heightfield_solid(name + "_mortar", -cut_l / 2 - 0.05, cut_l / 2 + 0.05, -cut_w / 2 - 0.04, cut_w / 2 + 0.04, 0.01, zm, bot - 0.06, [mortar_wet_mat()], c, attrs={"wet": wet_fn})
    bool_apply(mort, cutter, 'INTERSECT')
    bpy.data.objects.remove(cutter)
    # гребок: железная лопасть в растворе, черенок лежит на борту (сторона -y) и уходит наружу
    hd = Vector((0.3, -0.75, 0.6)).normalized(); Zw = Vector((0, 0, 1)); S = hd.cross(Zw).normalized()
    Z = (Zw - hd * Zw.dot(hd)).normalized()
    bx, by = -0.42, -0.02
    Bt = Vector((bx, by, top - 0.03))
    hi = MB(); hw = MB()
    out = [(-0.13 + 0.26 * i / 10, -0.12 + 0.004 * math.sin(math.pi * i / 10)) for i in range(11)] + [(0.13, -0.02), (0.11, 0.0), (-0.11, 0.0), (-0.13, -0.02)]
    plate(hi, Bt, S, Z, out, 0.006, 0, rnd=0.3)
    tube(hi, [Bt - hd * 0.004, Bt + hd * 0.095], lambda t: 0.021 - 0.004 * t, 12, 0, cap=True)
    rot = Matrix((S, hd, S.cross(hd))).transposed()
    piece(hw, Bt + hd * (0.09 + 0.78), 0.0175, 1.56, 1, rot, (1, 1, 2), tilt=0.0, rnd=0.86, detail=3, irr=0.5, rings_n=60, hewn=True)
    hoe_i = hi.obj(name + "_hoe_iron", [M["iron"]], c); hoe_w = hw.obj(name + "_hoe_handle", [M["bark"], M["split"], M["end"]], c)
    set_point_attr(hoe_i, "lime", lambda co: min(1.0, 0.4 + 0.35 * _smooth(top + 0.03, top - 0.02, co.z) + 0.45 * noise.noise(co * 30 + off)))
    def hl(co):
        d = (co - Bt).dot(hd)
        return min(1.0, 0.9 * math.exp(-d / 0.18) * (0.5 + 0.5 * noise.noise(co * 25 + off)) + 0.4 * max(0.0, noise.noise(co * 12 + off) - 0.25))
    set_point_attr(hoe_w, "lime", hl)
    set_point_attr(hoe_w, "worn", lambda co: _smooth(0.9, 1.25, (co - Bt).dot(hd)) * 0.85 + _smooth(0.35, 0.5, (co - Bt).dot(hd)) * _smooth(0.65, 0.5, (co - Bt).dot(hd)) * 0.7)
    # куча песка
    hc = Vector((0.4, 1.25, 0.0)); hr = 0.82; hh = 0.44
    sc_c = hc + Vector((-0.02, -0.42, 0))
    scoops = [(sc_c, 0.26, 0.11), (hc + Vector((0.3, -0.3, 0)), 0.2, 0.05), (hc + Vector((-0.38, -0.12, 0)), 0.18, 0.04)]
    def zs(x, y):
        p = Vector((x, y, 0)); d = (p - hc).length / hr + noise.noise(p * 2.2 + off) * 0.09
        z = hh * max(0.0, 1 - d) ** 1.25 * (1 - 0.25 * max(0.0, 1 - d) ** 6)
        z += 0.012 * noise.noise(p * 6 + off) * min(1.0, z * 10) + 0.003 * noise.noise(p * 25 + off)
        for (q, rr_, dd_) in scoops:
            r = (p - q).length
            if r < rr_: z -= dd_ * (1 - (r / rr_) ** 2) * min(1.0, z * 6)
        z += 0.005 * max(0.0, noise.noise(p * 22 + off) - 0.2) * min(1.0, z * 20)
        return max(0.003, z + 0.004)
    def sand_mask(x, y):
        p = Vector((x, y, 0)); d = (p - hc).length / hr + noise.noise(p * 3.1 + off) * 0.12
        return min(1.0, max(0.0, (1.12 - d) * 5))
    def sand_wet(x, y):
        p = Vector((x, y, 0)); r = (p - sc_c).length
        return min(1.0, 0.6 * max(0.0, 1 - r / 0.24) + 0.25 * max(0.0, noise.noise(p * 4 + off)) * (1 - min(1.0, zs(x, y) / hh)))
    bm = bmesh.new(); lw = bm.verts.layers.float.new("wet"); lm = bm.verts.layers.float.new("mask")
    st = 0.015; n = int(2 * hr * 1.2 / st); grid = []
    for j in range(n + 1):
        row = []
        for i in range(n + 1):
            x = hc.x - hr * 1.2 + i * st; y = hc.y - hr * 1.2 + j * st
            v = bm.verts.new((x, y, zs(x, y))); v[lw] = sand_wet(x, y); v[lm] = sand_mask(x, y); row.append(v)
        grid.append(row)
    for j in range(n):
        for i in range(n):
            if min(grid[j][i][lm], grid[j][i + 1][lm], grid[j + 1][i][lm], grid[j + 1][i + 1][lm]) <= 0.0: continue
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])); f.smooth = True
    loose = [v for v in bm.verts if not v.link_faces]
    bmesh.ops.delete(bm, geom=loose, context='VERTS')
    me = bpy.data.meshes.new(name + "_sand"); bm.to_mesh(me); bm.free(); me.materials.append(sand_mat())
    so = bpy.data.objects.new(name + "_sand", me); c.objects.link(so)
    # лопата в песке
    sw = MB(); si = MB()
    ax = Vector((0.25, -0.12, 1.0)).normalized(); sd = Vector((1.0, 0.35, 0.0))
    sb = Vector((hc.x - 0.12, hc.y + 0.12, 0.0)); sb.z = zs(sb.x, sb.y) - 0.16
    wooden_shovel(sw, si, sb, ax, sd, rnd=0.82)
    sh_w = sw.obj(name + "_shovel", [M["bark"], M["split"], M["end"]], c); si.obj(name + "_shovel_iron", [M["iron"]], c)
    set_point_attr(sh_w, "worn", lambda co: _smooth(0.85, 1.2, (co - sb).dot(ax)) * 0.8)
    # комки раствора на земле
    bl = MB()
    for _ in range(34):
        side = random.choice([-1, -1, -1, 1])
        x = random.uniform(-1.2, 1.1); y = side * random.uniform(0.42, 0.95)
        if side < 0 and random.random() < 0.4: x = random.uniform(-0.9, -0.1)
        s = random.uniform(0.02, 0.06)
        stone(bl, (x, y, 0.003 + s * 0.04), (s * random.uniform(1.0, 1.9), s * random.uniform(0.8, 1.3), s * 0.22), random.uniform(0, 6.3), 0, rough=0.9, roundness=0.75, cuts=3)
    blobs = bl.obj(name + "_blobs", [mortar_wet_mat()], c)
    set_point_attr(blobs, "wet", lambda co: 0.45 + 0.2 * noise.noise(co * 20 + off))
    # земля
    prints = []
    for _ in range(16):
        x = random.uniform(-1.4, 1.2); y = random.uniform(-1.45, -0.55)
        prints.append((x, y, math.pi / 2 + random.uniform(-0.6, 0.6)))
    for _ in range(6):
        x = random.uniform(-0.5, 1.1); y = random.uniform(0.5, 0.85)
        prints.append((x, y, random.uniform(0, 6.3)))
    for k in range(5):   # уходят к стене, белые
        prints.append((-1.5 - k * 0.34 + random.uniform(-0.03, 0.03), -0.75 + (0.09 if k % 2 else -0.09), math.pi + random.uniform(-0.2, 0.2)))
    lime_prints = [(i, random.uniform(0.25, 0.5)) for i in range(16) if random.random() < 0.45] + [(22 + k, 0.5 - k * 0.08) for k in range(5)]
    lime = [(random.uniform(-1.2, 1.2), random.choice([-1, 1]) * random.uniform(0.4, 0.6), random.uniform(0.08, 0.2), random.uniform(0.35, 0.6)) for _ in range(14)]
    lime += [(-0.6, -0.55, 0.35, 0.55), (-1.2, 0.0, 0.25, 0.5), (0.2, -0.5, 0.22, 0.4)]
    sand = [(0.4, 1.25, 1.0, 1.0), (0.3, 0.6, 0.25, 0.8), (0.15, 0.45, 0.16, 0.6), (-0.1, 0.55, 0.12, 0.5), (0.7, 0.45, 0.14, 0.5)]
    wet = [(1.5, -0.65, 0.32, 0.6), (-1.05, -0.45, 0.22, 0.45), (-1.55, 0.65, 0.3, 0.5), (0.0, -0.45, 0.15, 0.4)]
    site_pad(c, name + "_ground", 5.0, 4.0, seed + 3, center=(0.0, 0.25), prints=prints, lime=lime, sand=sand, wet=wet, lime_prints=lime_prints, dust_k=0.0)
    # вёдра Poly Haven
    for (cn, loc, rot) in (("lib_ph_wooden_bucket_01", (1.5, -0.65, 0.0), (0, 0, 0.6)),
                           ("lib_ph_wooden_bucket_02", (-1.55, 0.7, 0.0), (0, 0, 1.9))):
        src = bpy.data.collections.get(cn)
        if src is None: continue
        e = bpy.data.objects.new(name + "_" + cn.replace("lib_ph_", ""), None)
        e.instance_type = 'COLLECTION'; e.instance_collection = src; e.location = loc; e.rotation_euler = rot; e.empty_display_size = 0.2
        c.objects.link(e)
    return c



# ================= РЕМОНТ: ИЗВЕСТКОВАЯ ЯМА =================
def lime_pit(sc, seed=71, name="lib_lime_pit", X=1.0, Y=0.7, zl=-0.3):
    '''известковая яма 2 x 1.4 м: стенки обшиты колотыми плахами (по два ряда), колья изнутри, рубленые верхушки;
    внутри известковое тесто ~30 см ниже земли - корка с трещинами, у стенок налёт земли, выбранная лопатой ямка (мокрое тесто),
    лужица известковой воды в углу; половина ямы прикрыта горбылём корой вверх, на нём камень-гнёт; в яме мешалка
    (жердь с лопастью), черенок лежит на борту (-y). Рядом куча комьев негашёной извести, ведро Poly Haven,
    отвал земли вдоль +y и у -x, вокруг вытоптано, брызги и белые следы. Точка вставки - центр ямы на земле.'''
    random.seed(seed); c = new_coll(name, sc); M = mats()
    for k in ("bark", "split", "end", "iron"): add_lime(M[k])
    off = Vector((random.uniform(0, 30), random.uniform(0, 30), 6.0))
    # земляные стенки за обшивкой (чтобы в щелях не было пустоты)
    bm = bmesh.new(); lm = bm.verts.layers.float.new("mask")
    ex, ey, zb = X + 0.07, Y + 0.07, -0.75
    cs = [(-ex, -ey), (ex, -ey), (ex, ey), (-ex, ey)]
    top = [bm.verts.new((x, y, 0.004)) for x, y in cs]; bot = [bm.verts.new((x, y, zb)) for x, y in cs]
    for v in top + bot: v[lm] = 1.0
    for i in range(4):
        k = (i + 1) % 4; bm.faces.new((top[i], top[k], bot[k], bot[i]))
    bm.faces.new(bot)
    me = bpy.data.meshes.new(name + "_earth"); bm.to_mesh(me); bm.free(); me.materials.append(site_ground_mat())
    eo = bpy.data.objects.new(name + "_earth", me); c.objects.link(eo)
    # обшивка: колотые плахи, по два ряда на стенку
    pk = MB(); t = 0.05
    rows = [(-0.035, 0.2), (-0.225, 0.2), (-0.41, 0.2)]
    for sy in (-1, 1):
        for zc, w in rows:
            x0 = -X - 0.12 + random.uniform(-0.08, 0.03); x1 = X + 0.12 + random.uniform(-0.03, 0.08)
            yy = sy * (Y + t / 2 + 0.004); dz0 = random.uniform(-0.025, 0.02); dz1 = random.uniform(-0.025, 0.02)
            riven_plank(pk, (x0, yy, zc + dz0), (x1, yy, zc + dz1), (0, -sy, 0), w=w * random.uniform(0.85, 1.12), t=t * random.uniform(0.85, 1.15),
                        mis=(1, 1, 2), rnd=random.uniform(0.78, 1.0), wedge=0.5, twist=0.09, irr=1.6, bark_edge=random.random() < 0.45, bark_mi=0, rings=64)
    for sx in (-1, 1):
        for zc, w in rows:
            xx = sx * (X + t / 2 + 0.004)
            riven_plank(pk, (xx, -Y + 0.01, zc + random.uniform(-0.025, 0.02)), (xx, Y - 0.01, zc + random.uniform(-0.025, 0.02)), (-sx, 0, 0), w=w * random.uniform(0.85, 1.12), t=t * random.uniform(0.85, 1.15),
                        mis=(1, 1, 2), rnd=random.uniform(0.78, 1.0), wedge=0.5, twist=0.09, irr=1.6, bark_edge=random.random() < 0.35, bark_mi=0, rings=46)
    planks = pk.obj(name + "_planks", [M["bark"], M["split"], M["end"]], c)
    # колья изнутри
    st = MB(); up = Matrix.Rotation(math.pi / 2, 3, 'X')
    for (x, y) in ((-X + 0.05, -Y + 0.05), (X - 0.05, -Y + 0.05), (X - 0.05, Y - 0.05), (-X + 0.05, Y - 0.05), (0.05, -Y + 0.047), (-0.1, Y - 0.047)):
        h = random.uniform(0.12, 0.32); Ls = 1.1 + h
        piece(st, (x, y, h - Ls / 2), random.uniform(0.04, 0.052), Ls, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (0, 1, 2),
              tilt=0.05, detail=3, irr=0.9, knots=random.randint(1, 2), rings_n=30, hewn=True, rnd=random.uniform(0.8, 1.0))
    stakes = st.obj(name + "_stakes", [M["bark"], M["split"], M["end"]], c)
    def lime_wood(co):
        h = co.z - zl
        v = 0.95 * _smooth(0.1, 0.03, h) + 0.45 * _smooth(0.0, -0.06, co.z) * _smooth(-0.32, -0.2, co.z)
        v += 0.5 * _smooth(0.0, 0.05, co.z) * max(0.0, noise.noise(co * 6 + off))
        return min(1.0, v * (0.65 + 0.35 * noise.noise(co * 14 + off)))
    set_point_attr(planks, "lime", lime_wood); set_point_attr(stakes, "lime", lime_wood)
    # известковое тесто
    scoop = Vector((-0.45, 0.12, 0)); pud = Vector((0.55, -0.36, 0))
    def zf(x, y):
        p = Vector((x, y, 0))
        z = zl + 0.01 * noise.noise(p * 2 + off) + 0.003 * noise.noise(p * 9 + off)
        dw = min(X - abs(x), Y - abs(y))
        z += 0.012 * _smooth(0.12, 0.0, dw)
        r = (p - scoop).length
        if r < 0.34: z -= 0.07 * (1 - (r / 0.34) ** 2) ** 1.5
        z += 0.012 * _smooth(0.42, 0.34, r) * _smooth(0.28, 0.34, r)
        r2 = (p - pud).length + 0.06 * noise.noise(p * 5 + off)
        if r2 < 0.34: z -= 0.014 * (1 - (r2 / 0.34) ** 2)
        return z
    def wet_f(x, y):
        p = Vector((x, y, 0))
        return min(1.0, max(_smooth(0.36, 0.22, (p - scoop).length), _smooth(0.5, 0.3, (p - pud).length) * 0.8, 0.0))
    def crust_f(x, y): return max(0.0, 1.0 - wet_f(x, y) * 1.3) * min(1.0, max(0.0, 0.45 + 0.9 * noise.noise(Vector((x * 2.5, y * 2.5, 2)) + off)))
    def dirt_f(x, y):
        dw = min(X - abs(x), Y - abs(y))
        return min(1.0, 0.9 * _smooth(0.15, 0.0, dw) + 0.6 * max(0.0, noise.noise(Vector((x * 3, y * 3, 8)) + off) - 0.15)) * (1 - wet_f(x, y))
    bm = bmesh.new(); lays = {k: bm.verts.layers.float.new(k) for k in ("wet", "crust", "dirt")}
    stp = 0.015; nx = int(2 * (X + 0.03) / stp); ny = int(2 * (Y + 0.03) / stp); grid = []
    for j in range(ny + 1):
        row = []
        for i in range(nx + 1):
            x = -X - 0.03 + i * stp; y = -Y - 0.03 + j * stp
            v = bm.verts.new((x, y, zf(x, y))); v[lays["wet"]] = wet_f(x, y); v[lays["crust"]] = crust_f(x, y); v[lays["dirt"]] = dirt_f(x, y); row.append(v)
        grid.append(row)
    for j in range(ny):
        for i in range(nx):
            f = bm.faces.new((grid[j][i], grid[j][i + 1], grid[j + 1][i + 1], grid[j + 1][i])); f.smooth = True
    me = bpy.data.meshes.new(name + "_putty"); bm.to_mesh(me); bm.free(); me.materials.append(lime_putty_mat())
    po = bpy.data.objects.new(name + "_putty", me); c.objects.link(po)
    wm = MB(); stone(wm, (pud.x, pud.y, zl - 0.004), (0.66, 0.6, 0.002), 0.3, 0, rough=0.0, roundness=0.7, cuts=8)
    wm.obj(name + "_water", [lime_water_mat()], c)
    # сор на тесте: соломины, сухие листья, комья земли у стенок
    fs = MB()
    for _ in range(45):
        x = random.uniform(-X + 0.05, X - 0.05); y = random.uniform(-Y + 0.05, Y - 0.05)
        _straws(fs, (x, y), (0.01, 0.01), 1, zf(x, y) + 0.0015, 0, lmin=0.04, lmax=0.16)
    fs.obj(name + "_straw", [hay_loose_mat()], c)
    lv = MB()
    for _ in range(14):
        x = random.uniform(-X + 0.08, X - 0.08); y = random.uniform(-Y + 0.08, Y - 0.08); a = random.uniform(0, 6.3); z0 = zf(x, y) + 0.002
        ll = random.uniform(0.035, 0.07); ww = ll * random.uniform(0.45, 0.6); vs_ = []
        for k in range(14):
            tt = 2 * math.pi * k / 14; u = math.cos(tt) * ll / 2; w_ = math.sin(tt) * ww / 2 * (1 - 0.35 * math.cos(tt))
            vs_.append(lv.bm.verts.new((x + u * math.cos(a) - w_ * math.sin(a), y + u * math.sin(a) + w_ * math.cos(a), z0 + 0.004 * abs(math.sin(tt)) * random.random())))
        lv.face(vs_, [(math.cos(2 * math.pi * k / 14), math.sin(2 * math.pi * k / 14)) for k in range(14)], 0, random.random(), True)
    lv.obj(name + "_leaves", [A.leaf_dry_mat()], c, recalc=False)
    cl = MB()
    for _ in range(26):
        side = random.randint(0, 3)
        if side < 2: x = random.uniform(-X + 0.03, X - 0.03); y = (Y - random.uniform(0.02, 0.12)) * (1 if side else -1)
        else: y = random.uniform(-Y + 0.03, Y - 0.03); x = (X - random.uniform(0.02, 0.12)) * (1 if side == 3 else -1)
        s = random.uniform(0.015, 0.045)
        stone(cl, (x, y, zf(x, y) + s * 0.2), (s * 1.3, s, s * 0.6), random.uniform(0, 6.3), 0, rough=0.5, roundness=0.5, cuts=2)
    clods = cl.obj(name + "_clods", [site_ground_mat()], c)
    set_point_attr(clods, "mask", lambda co: 1.0)
    # горбыль поверх половины ямы, корой вверх; камень-гнёт
    sl = MB(); xs = [0.12 + 0.235 * i + random.uniform(-0.02, 0.02) for i in range(4)]
    for i, x in enumerate(xs):
        dx = random.uniform(-0.05, 0.05); zz = 0.06 + (0.02 if i % 2 else 0.0)
        slab(sl, (x - dx, -Y - 0.25 + random.uniform(-0.08, 0.05), zz), (x + dx, Y + 0.25 + random.uniform(-0.05, 0.1), zz + random.uniform(-0.01, 0.015)), (0, 0, 1),
             R=random.uniform(0.15, 0.2), f=random.uniform(0.6, 0.72), bark_up=True, detail=3, rings=40, hewn=True, rnd=random.uniform(0.8, 1.0))
    slabs = sl.obj(name + "_cover", [M["bark"], M["split"], M["end"]], c)
    set_point_attr(slabs, "lime", lambda co: 0.55 * max(0.0, noise.noise(co * 4 + off)) + 0.4 * _smooth(0.3, 0.1, co.x))
    sto = MB(); stone(sto, (0.5, 0.25, 0.21), (0.34, 0.27, 0.2), 0.7, 0, rough=0.25, roundness=0.4, cuts=6)
    sto.obj(name + "_weight", [M["stone"]], c)
    # мешалка: лопасть в тесте у ямки, жердь лежит на борту -y и торчит вверх
    a = Vector((scoop.x + 0.12, scoop.y - 0.06, zl - 0.03)); rim = Vector((scoop.x + 0.28, -Y - 0.02, 0.085))
    d = (rim - a).normalized(); Lp = 2.3
    pw = MB(); rot = Matrix((d.cross(Vector((0, 0, 1))).normalized(), d, d.cross(Vector((0, 0, 1))).normalized().cross(d))).transposed()
    piece(pw, a + d * (Lp / 2), 0.024, Lp, 1, rot, (1, 1, 2), tilt=0.0, rnd=0.9, detail=3, irr=0.7, rings_n=70, knots=2, hewn=True)
    Sx = d.cross(Vector((0, 0, 1))).normalized(); Zb = Sx.cross(d).normalized()
    riven_plank(pw, a - Sx * 0.17 - d * 0.02, a + Sx * 0.17 - d * 0.02, d, w=0.13, t=0.028, mis=(1, 1, 2), rnd=0.9, wedge=0.3, rings=14)
    paddle = pw.obj(name + "_paddle", [M["bark"], M["split"], M["end"]], c)
    set_point_attr(paddle, "lime", lambda co: min(1.0, 1.0 * _smooth(0.45, 0.2, (co - a).dot(d)) + 0.35 * max(0.0, noise.noise(co * 12 + off))))
    set_point_attr(paddle, "worn", lambda co: 0.8 * _smooth(1.7, 2.0, (co - a).dot(d)))
    # куча комьев негашёной извести
    ql = MB(); qc = Vector((-1.75, -0.9, 0)); qr = 0.42
    for i in range(70):
        ang = random.uniform(0, 6.3); r = qr * math.sqrt(random.random())
        hgt = 0.24 * max(0.0, 1 - (r / qr) ** 2)
        s = random.uniform(0.035, 0.11)
        stone(ql, (qc.x + math.cos(ang) * r, qc.y + math.sin(ang) * r * 0.85, hgt + s * 0.3), (s * random.uniform(0.9, 1.4), s * random.uniform(0.8, 1.2), s * random.uniform(0.6, 0.9)),
              random.uniform(0, 6.3), 0, rough=0.55, roundness=0.4, cuts=3, rot=Matrix.Rotation(random.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(random.uniform(-0.6, 0.6), 3, 'X'))
    for i in range(25):
        ang = random.uniform(0, 6.3); r = qr + abs(random.gauss(0, 0.35)); s = random.uniform(0.02, 0.05)
        stone(ql, (qc.x + math.cos(ang) * r, qc.y + math.sin(ang) * r, s * 0.3), (s, s * 0.9, s * 0.7), random.uniform(0, 6.3), 0, rough=0.35, roundness=0.25, cuts=1)
    ql.obj(name + "_quicklime", [quicklime_mat()], c)
    # земля: отвал, следы, брызги
    prints = []
    for _ in range(18):
        x = random.uniform(-1.3, 1.1); y = random.uniform(-1.5, -0.85)
        prints.append((x, y, math.pi / 2 + random.uniform(-0.7, 0.7)))
    for _ in range(6):
        prints.append((random.uniform(-1.6, -1.15), random.uniform(-0.5, 0.6), random.uniform(-0.6, 0.6)))
    for k in range(5):
        prints.append((1.3 + k * 0.33, -1.0 + (0.09 if k % 2 else -0.09), random.uniform(-0.2, 0.2)))
    lime_prints = [(i, random.uniform(0.25, 0.5)) for i in range(24) if random.random() < 0.4] + [(24 + k, 0.5 - k * 0.08) for k in range(5)]
    lime = [(random.uniform(-1.1, 1.1), -Y - random.uniform(0.08, 0.35), random.uniform(0.06, 0.18), random.uniform(0.35, 0.6)) for _ in range(12)]
    lime += [(-X - random.uniform(0.08, 0.3), random.uniform(-0.6, 0.6), random.uniform(0.06, 0.15), random.uniform(0.35, 0.55)) for _ in range(5)]
    lime += [(qc.x, qc.y, 0.62, 0.75), (-1.35, -0.85, 0.3, 0.5)]
    dust = [(qc.x, qc.y, 0.75, 0.6)]
    mounds = [(0.0, Y + 0.7, X + 0.35, 0.45, 0.22), (-X - 0.7, Y * 0.4, 0.38, 0.7, 0.15)]
    wet = [(1.4, -1.0, 0.25, 0.4), (0.3, -0.85, 0.2, 0.35)]
    site_pad(c, name + "_ground", 5.6, 4.6, seed + 5, center=(-0.15, 0.1), holes=[(-X - 0.035, -Y - 0.035, X + 0.035, Y + 0.035)], mounds=mounds,
             prints=prints, lime=lime, dust=dust, wet=wet, lime_prints=lime_prints)
    for (cn, loc, rot) in (("lib_ph_wooden_bucket_01", (1.45, -1.15, 0.0), (0, 0, 2.2)),):
        src = bpy.data.collections.get(cn)
        if src is None: continue
        e = bpy.data.objects.new(name + "_" + cn.replace("lib_ph_", ""), None)
        e.instance_type = 'COLLECTION'; e.instance_collection = src; e.location = loc; e.rotation_euler = rot; e.empty_display_size = 0.2
        c.objects.link(e)
    return c



# ================= РЕМОНТ: ТЁСАНЫЙ КАМЕНЬ, НОСИЛКИ =================
def hewn_block(mb, center, size, rot, rough=(), chips=None, r_edge=(0.004, 0.014), mi=0, rnd=None, res=0.022):
    '''тёсаный камень: грани ровные (следы тёски - в материале lib_stone_hewn по атрибутам dressed и lco), рёбра скруглены
    неровно, сколы по рёбрам; rough - номера граней, оставленных в рваном сколе (0 +x, 1 -x, 2 +y, 3 -y, 4 +z, 5 -z)'''
    sx, sy, sz = size; S = Vector(size); C = Vector(center); Rm = rot
    rnd = random.random() if rnd is None else rnd; off = Vector((rnd * 41.0, rnd * 17.0, rnd * 29.0))
    lay_d = mb.bm.verts.layers.float.get("dressed") or mb.bm.verts.layers.float.new("dressed")
    lay_l = mb.bm.verts.layers.float_vector.get("lco") or mb.bm.verts.layers.float_vector.new("lco")
    tmp = bmesh.new(); bmesh.ops.create_cube(tmp, size=1.0)
    bmesh.ops.subdivide_edges(tmp, edges=tmp.edges[:], cuts=max(4, int(max(size) / res)), use_grid_fill=True)
    nchip = random.randint(2, 5) if chips is None else chips
    chs = []
    for _ in range(nchip):
        k3 = random.randint(0, 2); k1, k2 = [k for k in range(3) if k != k3]
        s1, s2 = random.choice((-1, 1)), random.choice((-1, 1))
        cc = Vector((0.0, 0.0, 0.0)); cc[k1] = s1 * S[k1] / 2; cc[k2] = s2 * S[k2] / 2; cc[k3] = random.uniform(-0.4, 0.4) * S[k3]
        n = Vector((0.0, 0.0, 0.0)); n[k1] = s1 * random.uniform(0.6, 1.4); n[k2] = s2 * random.uniform(0.6, 1.4); n[k3] = random.uniform(-0.4, 0.4); n.normalize()
        chs.append((cc, n, random.uniform(0.008, 0.026), random.uniform(0.03, 0.09), k3))
    roughset = set(rough); dres_ = {}
    for v in tmp.verts:
        p = v.co.copy()
        q = Vector((p.x * sx, p.y * sy, p.z * sz))
        faces = [(k, 1 if p[k] > 0 else -1) for k in range(3) if abs(abs(p[k]) - 0.5) < 1e-4]
        r = r_edge[0] + (r_edge[1] - r_edge[0]) * (0.5 + 0.5 * noise.noise(q * 6 + off))
        h = S / 2 - Vector((r, r, r))
        cl = Vector([max(-h[i], min(h[i], q[i])) for i in range(3)])
        dv = q - cl
        if dv.length > 1e-9: q = cl + dv.normalized() * r
        dres = 1.0
        for (cc, n, dep, rho, k3) in chs:
            s = (q - cc).dot(n) + dep
            if s > 0:
                w = _smooth(rho, rho * 0.55, abs(q[k3] - cc[k3]))
                if w > 0: q -= n * s * w; dres = min(dres, 1 - w)
        disp = Vector((0.0, 0.0, 0.0))
        for (k, sg) in faces:
            fid = k * 2 + (0 if sg > 0 else 1); nn = Vector((0.0, 0.0, 0.0)); nn[k] = sg
            if fid in roughset:
                bd = min(S[j] / 2 - abs(q[j]) for j in range(3) if j != k)
                d = (noise.noise(q * 7 + off) * 0.012 - abs(noise.noise(q * 18 + off)) * 0.008 - abs(noise.noise(q * 45 + off)) * 0.0025) * _smooth(0.0, 0.035, bd)
                dres = 0.0
            else:
                d = noise.noise(q * 5 + off) * 0.0015 + noise.noise(q * 30 + off) * 0.0005
            disp += nn * d
        v.co = q + disp; dres_[v] = dres
    vm = {}
    for v in tmp.verts:
        nv = mb.bm.verts.new(C + Rm @ v.co); nv[lay_d] = dres_[v]; nv[lay_l] = v.co; vm[v] = nv
    for f in tmp.faces:
        k = max(range(3), key=lambda i: abs(f.normal[i])); a_, b_ = [i for i in range(3) if i != k]
        vs = [vm[v] for v in f.verts]
        mb.face(vs, [(v.co[a_], v.co[b_]) for v in f.verts], mi, rnd, False)
    tmp.free()


def handbarrow(sc, seed=81, name="lib_handbarrow"):
    '''носилки для камня и раствора: две жерди без коры (ручки залоснились), колотые поперечины на деревянных нагелях,
    короткие ножки; на носилках тёсаный камень и два бутовых, каменная крошка; вокруг примятая земля с пылью.
    Длина вдоль x (ручки), точка вставки - центр на земле.'''
    random.seed(seed); c = new_coll(name, sc); M = mats()
    for k in ("bark", "split", "end", "iron"): add_lime(M[k])
    add_worn(M["split"])
    mb = MB(); Lp = 2.05; yp = 0.27; zp = 0.17; Rp = 0.028
    for sy in (-1, 1):
        piece(mb, (random.uniform(-0.03, 0.03), sy * yp, zp), Rp, Lp, 1, Matrix.Rotation(-math.pi / 2, 3, 'Z') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (1, 1, 2),
              tilt=0.04, detail=3, irr=0.45, knots=random.randint(0, 1), bendk=(0.4, 1.0), rings_n=100, hewn=True, rnd=random.uniform(0.82, 0.95))
    up = Matrix.Rotation(math.pi / 2, 3, 'X'); hl = zp - Rp + 0.012
    for sx in (-1, 1):
        for sy in (-1, 1):
            piece(mb, (sx * 0.42 + random.uniform(-0.02, 0.02), sy * yp, hl / 2), 0.024, hl, 1, up @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (1, 1, 2),
                  tilt=0.03, detail=3, irr=0.7, rings_n=10, hewn=True, rnd=0.9)
    zs = zp + Rp + 0.011
    xs_ = [-0.45 + 0.9 * i / 6 + random.uniform(-0.015, 0.015) for i in range(7)]
    for x in xs_:
        riven_plank(mb, (x, -0.37 + random.uniform(-0.02, 0.02), zs), (x + random.uniform(-0.02, 0.02), 0.37 + random.uniform(-0.02, 0.02), zs + random.uniform(-0.004, 0.004)), (0, 0, 1),
                    w=random.uniform(0.075, 0.1), t=random.uniform(0.02, 0.026), mis=(1, 1, 2), rnd=random.uniform(0.8, 1.0), wedge=0.35, irr=1.0, nw=6, rings=24)
        for sy in (-1, 1):
            tube(mb, [(x, sy * yp, zs + 0.017), (x, sy * yp, zs - 0.04)], 0.0065, 8, 1, cap=True, rnd=0.92)
    wood = mb.obj(name + "_wood", [M["bark"], M["split"], M["end"]], c)
    off = Vector((random.uniform(0, 30), random.uniform(0, 30), 7.0))
    set_point_attr(wood, "worn", lambda co: 0.85 * _smooth(0.6, 0.8, abs(co.x)))
    set_point_attr(wood, "lime", lambda co: 0.5 * max(0.0, noise.noise(co * 5 + off)) * _smooth(0.55, 0.45, abs(co.x)))
    # груз: тёсаный камень и два бутовых, крошка
    hs = MB(); hewn_block(hs, (0.03, -0.01, zs + 0.012 + 0.13), (0.56, 0.33, 0.26), Matrix.Rotation(0.07, 3, 'Z'), rough=(3,), rnd=0.37)
    for _ in range(18):
        s = random.uniform(0.008, 0.025)
        stone(hs, (random.uniform(-0.45, 0.45), random.uniform(-0.32, 0.32), zs + 0.012 + s * 0.25), (s * 1.5, s, s * 0.5), random.uniform(0, 6.3), 0, rough=0.4, roundness=0.1, cuts=1, smooth=False)
    ho = hs.obj(name + "_hewn", [stone_hewn_mat()], c)
    rb = MB()
    for (x, y, s) in ((-0.33, 0.13, (0.24, 0.2, 0.17)), (0.38, -0.12, (0.2, 0.18, 0.15))):
        stone(rb, (x, y, zs + 0.012 + s[2] * 0.45), s, random.uniform(0, 6.3), 0, rough=0.25, roundness=0.35, cuts=6)
    rb.obj(name + "_rubble", [M["stone"]], c)
    # земля: примята, следы двоих (у ручек), пыль под носилками
    prints = []
    for sx in (-1, 1):
        for k in range(5):
            prints.append((sx * random.uniform(1.0, 1.45), random.uniform(-0.35, 0.35), (0.0 if sx < 0 else math.pi) + random.uniform(-0.5, 0.5)))
    dust = [(0.0, 0.0, 0.55, 0.55), (0.6, 0.2, 0.25, 0.4)]
    site_pad(c, name + "_ground", 3.4, 1.8, seed + 2, prints=prints, dust=dust, lime=[(-0.2, -0.2, 0.2, 0.3)])
    return c



# ================= РЕМОНТ: ТЁСАНЫЙ КАМЕНЬ, БУТ, ЩЕБЕНЬ =================
def gravel_mat():
    '''щебень и каменная мелочь под крупными камнями: пёстрые серо-охристые крупинки, тени между ними'''
    m, nt, bs = _mat_new("lib_gravel"); L = nt.links.new; N = nt.nodes.new
    tc = N("ShaderNodeTexCoord"); co = tc.outputs["Object"]
    dis = _noise(N, L, co, 18.0, 3)
    vm = N("ShaderNodeVectorMath"); vm.operation = 'MULTIPLY_ADD'; L(dis.outputs["Color"], vm.inputs[0]); vm.inputs[1].default_value = (0.01, 0.01, 0.01); L(co, vm.inputs[2])
    vo = N("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 55.0; L(vm.outputs[0], vo.inputs["Vector"])
    ve = N("ShaderNodeTexVoronoi"); ve.feature = 'DISTANCE_TO_EDGE'; ve.inputs["Scale"].default_value = 55.0; L(vm.outputs[0], ve.inputs["Vector"])
    cr = _ramp(N, (0.1, 0.09, 0.072), (0.24, 0.215, 0.17)); L(vo.outputs["Color"], cr.inputs[0])
    gap = N("ShaderNodeMapRange"); gap.inputs[1].default_value = 0.0; gap.inputs[2].default_value = 0.2; gap.inputs[3].default_value = 0.45; L(ve.outputs["Distance"], gap.inputs[0])
    gm = N("ShaderNodeMix"); gm.data_type = 'RGBA'; gm.blend_type = 'MULTIPLY'; gm.inputs[0].default_value = 1.0; L(cr.outputs[0], gm.inputs[6]); L(gap.outputs[0], gm.inputs[7])
    n2 = _noise(N, L, co, 120.0, 4)
    nb = N("ShaderNodeMath"); nb.operation = 'MULTIPLY_ADD'; L(n2.outputs["Fac"], nb.inputs[0]); nb.inputs[1].default_value = 0.15; L(gap.outputs[0], nb.inputs[2])
    L(gm.outputs[2], bs.inputs["Base Color"]); bs.inputs["Roughness"].default_value = 0.9
    bp = N("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.8; bp.inputs["Distance"].default_value = 0.01; L(nb.outputs[0], bp.inputs["Height"]); L(bp.outputs[0], bs.inputs["Normal"])
    return m


def mallet(mb, center, axis, up, mi_wood=1, mi_end=2, rnd=0.7):
    '''киянка каменщика: круглая колотушка и рукоять; center - середина колотушки, axis - вдоль рукояти'''
    Ax = Vector(axis).normalized(); U = Vector(up); U = (U - Ax * U.dot(Ax)).normalized(); C = Vector(center)
    tube(mb, [C - U * 0.085, C - U * 0.03, C + U * 0.03, C + U * 0.085], lambda t: 0.052 - 0.006 * abs(t - 0.5) * 2, 18, mi_wood, cap=True, rnd=rnd, jitter=0.05, seed=rnd * 9)
    tube(mb, [C, C + Ax * 0.12, C + Ax * 0.26, C + Ax * 0.33], lambda t: 0.017 - 0.003 * t + (0.003 if t > 0.92 else 0.0), 10, mi_wood, cap=True, rnd=rnd)


def chisel(mb, tip, d, mi=0, L=0.22):
    '''скарпель: четырёхгранный пруток, к лезвию расплющен, бойковый конец расклёпан'''
    D = Vector(d).normalized(); s = _perp(D); u = D.cross(s); T = Vector(tip)
    for i in range(12):
        f0, f1 = i / 12, (i + 1) / 12
        def sec(f):
            wv = 0.009 + (0.012 if f < 0.12 else 0.0) * (1 - f / 0.12) + (0.004 if f > 0.94 else 0.0)
            hv = 0.008 * (0.25 + 0.75 * min(1.0, f / 0.15)) + (0.003 if f > 0.94 else 0.0)
            return wv, hv
        w0, h0 = sec(f0); w1, h1 = sec(f1)
        beam(mb, T + D * L * f0, T + D * L * f1, (w0 + w1), (h0 + h1), mi, up=u)


def stonepile(sc, seed=91, name="lib_stonepile"):
    '''склад камня для ремонта: штабель тёсаных камней на подкладках (два ряда), несколько камней россыпью, камень в работе
    (одна грань ещё рваная) с киянкой и скарпелями, вокруг отсечки и каменная пыль; куча бута; куча щебня.
    Точка вставки - центр площадки на земле, ~5 x 4 м.'''
    random.seed(seed); c = new_coll(name, sc); M = mats()
    off = Vector((random.uniform(0, 30), random.uniform(0, 30), 8.0))
    hs = stone_hewn_mat()
    # подкладки под штабель
    sl = MB(); sx0 = -0.9
    for y in (-0.2, 0.22):
        piece(sl, (sx0, y, 0.04), 0.045, 2.1, 1, Matrix.Rotation(-math.pi / 2, 3, 'Z') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (0, 1, 2),
              tilt=0.04, detail=3, irr=0.8, knots=2, bendk=(0.4, 1.0), rings_n=70, hewn=True, rnd=random.uniform(0.8, 1.0))
    sl.obj(name + "_sleepers", [M["bark"], M["split"], M["end"]], c)
    hb = MB(); zt = 0.085
    # первый ряд
    x = sx0 - 0.95; layer1 = []
    while x < sx0 + 0.85:
        L_ = random.uniform(0.48, 0.66); W_ = random.uniform(0.34, 0.42); H_ = random.uniform(0.25, 0.3)
        cx = x + L_ / 2
        hewn_block(hb, (cx, random.uniform(-0.03, 0.03), zt + H_ / 2 + 0.003), (L_, W_, H_), Matrix.Rotation(random.uniform(-0.04, 0.04), 3, 'Z'), rough=(random.choice((2, 3)),))
        layer1.append((cx, L_, H_)); x += L_ + random.uniform(0.02, 0.05)
    # второй ряд: над стыками
    zt2 = zt + max(h for _, _, h in layer1) + 0.006
    for i in range(len(layer1) - 1):
        if random.random() < 0.25: continue
        xa = (layer1[i][0] + layer1[i][1] / 2 + layer1[i + 1][0] - layer1[i + 1][1] / 2) / 2
        L_ = random.uniform(0.48, 0.6); W_ = random.uniform(0.32, 0.4); H_ = random.uniform(0.24, 0.29)
        hewn_block(hb, (xa + random.uniform(-0.05, 0.05), random.uniform(-0.04, 0.04), zt2 + H_ / 2 + 0.003), (L_, W_, H_), Matrix.Rotation(random.uniform(-0.06, 0.06), 3, 'Z'), rough=(random.choice((2, 3)),))
    # россыпью на земле
    for (px, py, rz, rx_) in ((-0.55, -0.75, 0.5, 0.0), (-1.45, -0.8, -0.3, 0.0), (-1.85, 0.55, 1.2, 0.18)):
        L_ = random.uniform(0.5, 0.62); W_ = random.uniform(0.33, 0.4); H_ = random.uniform(0.25, 0.29)
        R_ = Matrix.Rotation(rz, 3, 'Z') @ Matrix.Rotation(rx_, 3, 'X')
        hewn_block(hb, (px, py, H_ / 2 * math.cos(rx_) + W_ / 2 * math.sin(abs(rx_)) - 0.01), (L_, W_, H_), R_, rough=(random.choice((2, 3)),))
    # камень в работе: две грани ещё рваные
    wx, wy = 0.15, -1.05; WL, WW, WH = 0.6, 0.38, 0.28
    hewn_block(hb, (wx, wy, WH / 2 - 0.005), (WL, WW, WH), Matrix.Rotation(0.25, 3, 'Z'), rough=(0, 2), chips=6, rnd=0.61)
    blocks = hb.obj(name + "_hewn", [hs], c)
    # отсечки (свежие сколы) у камня в работе и у штабеля
    ch = MB()
    for i in range(170):
        if i < 120:
            a = random.uniform(0, 6.3); r = 0.32 + abs(random.gauss(0, 0.35)); px, py = wx + math.cos(a) * r * 1.2, wy + math.sin(a) * r
        else:
            px, py = random.uniform(-1.9, 0.0), random.uniform(-0.5, 0.5) + random.choice((-0.35, 0.35))
        s = random.uniform(0.006, 0.025) if random.random() < 0.85 else random.uniform(0.03, 0.06)
        stone(ch, (px, py, s * 0.12 + 0.002), (s * random.uniform(1.0, 1.6), s, s * random.uniform(0.3, 0.5)), 0, 0, rough=0.35, roundness=0.0, cuts=1, smooth=False,
              rot=Matrix.Rotation(random.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(random.uniform(-0.3, 0.3), 3, 'X'))
    chips_o = ch.obj(name + "_chips", [hs], c)
    # инструмент на камне: киянка и два скарпеля
    tl = MB(); ti = MB()
    Rw = Matrix.Rotation(0.25, 3, 'Z'); topz = WH - 0.005
    mallet(tl, Vector((wx, wy, 0)) + Rw @ Vector((0.08, 0.06, 0)) + Vector((0, 0, topz + 0.05)), Rw @ Vector((-0.6, 0.8, -0.06)), Rw @ Vector((0.8, 0.6, 0)), rnd=0.72)
    chisel(ti, Vector((wx, wy, topz + 0.009)) + Rw @ Vector((-0.2, -0.05, 0)), Rw @ Vector((0.9, 0.2, 0.0)))
    chisel(ti, Vector((wx + 0.55, wy - 0.25, 0.009)), (0.3, -1.0, 0.02), L=0.2)
    tl.obj(name + "_mallet", [M["bark"], M["split"], M["end"]], c); ti.obj(name + "_chisels", [M["iron"]], c)
    # куча бута
    rc = Vector((1.3, 0.55, 0)); rr = 0.85; rh = 0.55
    def rz_(x, y):
        r = (Vector((x, y, 0)) - rc).length / rr + noise.noise(Vector((x, y, 0)) * 3 + off) * 0.08
        return rh * max(0.0, 1 - r * r) ** 1.2
    core = heightfield_open(name + "_rubble_core", rc, rr * 1.05, 0.03, lambda x, y: rz_(x, y) * 0.82 - 0.01, [gravel_mat()], c, cut=0.002)
    rb = MB(); placed = []
    for i in range(70):
        a = random.uniform(0, 6.3); r = rr * math.sqrt(random.random()) * 0.97
        x, y = rc.x + math.cos(a) * r, rc.y + math.sin(a) * r
        s = random.uniform(0.12, 0.34) * (1.0 - 0.35 * r / rr)
        sz_ = s * random.uniform(0.5, 0.8)
        stone(rb, (x, y, max(sz_ * 0.35, rz_(x, y) - sz_ * 0.15)), (s * random.uniform(0.9, 1.3), s * random.uniform(0.75, 1.1), sz_), random.uniform(0, 6.3), 0,
              rough=0.26, roundness=0.3, cuts=4, rot=Matrix.Rotation(random.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(random.uniform(-0.35, 0.35), 3, 'X'))
    for i in range(14):   # скатились к подножию
        a = random.uniform(0, 6.3); r = rr * random.uniform(0.95, 1.35); s = random.uniform(0.1, 0.22)
        stone(rb, (rc.x + math.cos(a) * r, rc.y + math.sin(a) * r, s * 0.25), (s, s * 0.85, s * 0.6), random.uniform(0, 6.3), 0, rough=0.26, roundness=0.3, cuts=4)
    rb.obj(name + "_rubble", [M["stone"]], c)
    # куча щебня
    gc = Vector((1.2, -1.15, 0)); gr = 0.62; gh = 0.3
    def gz_(x, y):
        r = (Vector((x, y, 0)) - gc).length / gr + noise.noise(Vector((x, y, 0)) * 4 + off) * 0.07
        return gh * max(0.0, 1 - r) ** 1.1 * (1 - 0.2 * max(0.0, 1 - r) ** 4)
    heightfield_open(name + "_gravel_core", gc, gr * 1.15, 0.02, lambda x, y: max(0.0, gz_(x, y)) + 0.003, [gravel_mat()], c, cut=0.005)
    gv = MB()
    for i in range(800):
        a = random.uniform(0, 6.3); r = gr * 1.08 * math.sqrt(random.random())
        x, y = gc.x + math.cos(a) * r, gc.y + math.sin(a) * r; s = random.uniform(0.02, 0.05)
        stone(gv, (x, y, gz_(x, y) + s * 0.12), (s * random.uniform(0.9, 1.3), s, s * random.uniform(0.65, 0.95)), random.uniform(0, 6.3), 0, rough=0.2, roundness=0.1, cuts=1, smooth=False,
              rot=Matrix.Rotation(random.uniform(0, 6.3), 3, 'Z') @ Matrix.Rotation(random.uniform(-0.5, 0.5), 3, 'Y'))
    gv.obj(name + "_gravel", [M["stone"]], c)
    # земля: пыль у камня в работе и у щебня, следы
    prints = []
    for _ in range(14):
        prints.append((random.uniform(-0.6, 0.9), random.uniform(-1.75, -1.35), math.pi / 2 + random.uniform(-0.7, 0.7)))
    for _ in range(8):
        prints.append((random.uniform(-2.0, 0.2), random.uniform(0.55, 1.0), -math.pi / 2 + random.uniform(-0.7, 0.7)))
    dust = [(wx, wy, 0.85, 0.85), (-0.9, 0.0, 1.3, 0.4), (gc.x, gc.y, 0.85, 0.6), (rc.x, rc.y, 1.0, 0.35)]
    site_pad(c, name + "_ground", 5.6, 4.2, seed + 4, center=(-0.2, -0.15), prints=prints, dust=dust, step=0.03)
    return c



# ================= РЕМОНТ: КОЗЛЫ С БРЕВНОМ ДЛЯ ТЁСКИ =================
def pole(mb, a, b, R, mis=(0, 1, 2), rnd=None, irr=0.8, knots=2, detail=3, rings=None, hewn=True):
    '''жердь/кругляк от a до b (кора, сучки, кривизна, рубленые торцы)'''
    a = Vector(a); b = Vector(b); Y = b - a; Ln = Y.length; Y.normalize()
    X = _perp(Y); Z = X.cross(Y)
    rot = Matrix((X, Y, Z)).transposed()
    piece(mb, (a + b) / 2, R, Ln, 1, rot, mis, tilt=0.05, rnd=rnd, detail=detail, irr=irr, rings_n=rings or max(10, int(Ln / 0.03)), knots=knots, bendk=(0.5, 0.5), hewn=hewn)


def charcoal_mat():
    m, nt, bs = _mat_new("lib_charcoal_line")
    bs.inputs["Base Color"].default_value = (0.012, 0.011, 0.01, 1); bs.inputs["Roughness"].default_value = 0.95
    return m


def wood_fresh_mat(M):
    '''свежая тёска сырого бревна: бледно-соломенная, без оранжевого (копия lib_firewood_split со своими цветами)'''
    m = bpy.data.materials.get("lib_wood_fresh")
    if m: return m
    m = M["split"].copy(); m.name = "lib_wood_fresh"
    for n in m.node_tree.nodes:
        if n.type == 'VALTORGB' and abs(n.color_ramp.elements[0].color[0] - 0.20) < 0.002:
            n.color_ramp.elements[0].color = (0.21, 0.155, 0.085, 1); n.color_ramp.elements[1].color = (0.4, 0.32, 0.2, 1)
    return m


def wood_chip(mb, c, ang, l, w, t, mi, rnd, curl=0.0, tilt=(0.0, 0.0)):
    '''щепа от тёски: клиновидная, чуть изогнутая'''
    d = Vector((math.cos(ang), math.sin(ang), 0.0)); C = Vector(c)
    pts = [C + d * (l * (k / 3 - 0.5)) + Vector((0, 0, curl * ((k / 3 - 0.5) ** 2 - 0.08))) for k in range(4)]
    for k in range(3):
        beam(mb, pts[k], pts[k + 1], w * (1 - 0.3 * k / 3), t * (1 - 0.5 * k / 3), mi, up=(tilt[0], tilt[1], 1.0), rnd=rnd)


def hewing(sc, seed=101, name="lib_hewing", LL=4.6, RL=0.17):
    '''тёска бревна: двое козел крестом из кривых жердей (в каждых - две крестовины и связь, вязки верёвкой),
    на них сырое бревно; бок к -y стёсан в плоскость на 2/3 длины (следы топора), дальше - насечки и отбитые щёки,
    у конца - угольная отбивка линии; в бревно воткнут топор-тесак, бревно прихвачено железной скобой.
    Под стёсанным боком щепа горой и отбитые щёки, по земле кора. Тешут со стороны -y; бревно вдоль x.'''
    random.seed(seed); c = new_coll(name, sc); M = mats(); WF = wood_fresh_mat(M)
    off = Vector((random.uniform(0, 30), random.uniform(0, 30), 9.0))
    zc = 0.62; ys = 0.42; zl = zc + RL / math.sin(math.atan2(ys, zc + 0.05)) + 0.005
    # козлы
    tr = MB(); rp = MB()
    for x0 in (-1.35, 1.35):
        for dx in (-0.22, 0.22):
            x = x0 + dx + random.uniform(-0.02, 0.02)
            for sg in (-1, 1):
                a = Vector((x + random.uniform(-0.03, 0.03), sg * ys, -0.05)); m_ = Vector((x, 0.0, zc)); d = (m_ - a).normalized()
                b = m_ + d * random.uniform(0.4, 0.46)
                pole(tr, a, b, random.uniform(0.036, 0.044), (0, 1, 2), rnd=random.uniform(0.8, 1.0), irr=0.7, knots=random.randint(1, 3), detail=3)
            helix(rp, (x, 0.0, zc), (1, 0, 0), 0.06, 0.1, 5, 0.0065, 0, 6)
        pole(tr, (x0 - 0.38, 0.0, zc - 0.02), (x0 + 0.38, 0.0, zc + 0.01), 0.032, (0, 1, 2), rnd=0.9, irr=0.6, knots=1, detail=3)
    tr.obj(name + "_trestles", [M["bark"], M["split"], M["end"]], c)
    rp.obj(name + "_lashing", [M["rope"]], c)
    # бревно
    lg = MB(); cy, cz = 0.0, zl
    piece(lg, (0.0, cy, cz), RL, LL, 1, Matrix.Rotation(-math.pi / 2, 3, 'Z') @ Matrix.Rotation(random.uniform(0, 6.3), 3, 'Y'), (0, 1, 2),
          tilt=0.04, rnd=0.22, detail=5, irr=0.7, rings_n=300, knots=6, bendk=(0.25, 0.4), hewn=True)
    # зоны по длине: x < x_h - стёсано в плоскость по линии; x_h..x_j - щёки отбиты (рваный раскол чуть не доходя линии),
    # между ними насечки до линии; x_j..x_s - только насечки в коре; дальше кора и угольная отбивка
    d_flat = 0.11; dj = 0.022; x_h = 0.2; x_j = 0.95; x_s = 1.5
    bm = lg.bm
    def bis(co, no):
        bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=co, plane_no=no)
    bis((0, cy - d_flat, 0), (0, 1, 0)); bis((0, cy - d_flat - dj, 0), (0, 1, 0)); bis((x_h, 0, 0), (1, 0, 0)); bis((x_j, 0, 0), (1, 0, 0))
    hz = math.sqrt(RL * RL - d_flat * d_flat); hzj = math.sqrt(max(1e-6, RL * RL - (d_flat + dj) ** 2))
    notches = [x_h + 0.02 + 0.2 * k for k in range(int((x_s - x_h) / 0.2) + 1)]
    eps = 1e-5; cut_v = set()
    for v in bm.verts:
        x, y, z = v.co; ly = y - cy; az = abs(z - cz)
        if x <= x_h + eps and ly < -d_flat + eps:
            ph = (x * 0.75 + (z - cz) * 0.66) / 0.09; kk = math.floor(ph); sc_ = (ph - kk - 0.5) ** 2 * 4
            dd = (0.0035 + 0.0025 * noise.noise(Vector((kk * 1.7, 0.3, 5)) + off)) * sc_ + 0.001 * noise.noise(Vector((x * 30, z * 30, 3)) + off)
            v.co.y = cy - d_flat + max(0.0, dd) * _smooth(hz, hz - 0.025, az); cut_v.add(v)
        elif x_h - eps <= x <= x_j + eps and ly < -d_flat - dj + eps:
            tear = abs(noise.noise(Vector((x * 3.0, z * 22.0, 6)) + off)) * 0.014 + abs(noise.noise(Vector((x * 9.0, z * 60.0, 8)) + off)) * 0.005
            v.co.y = cy - d_flat - dj - tear * _smooth(hzj, hzj - 0.03, az) * _smooth(x_h, x_h + 0.03, x) * _smooth(x_j, x_j - 0.03, x); cut_v.add(v)
    for xn in notches:   # стенки насечек - по плоскостям, чтобы край был чистым
        for sg in (-1, 1):
            fs = [f for f in bm.faces if abs(f.calc_center_median().x - xn) < 0.1 and f.calc_center_median().y - cy < -0.02]
            if not fs: continue
            vs = list({v for f in fs for v in f.verts}); es = list({e for f in fs for e in f.edges})
            bmesh.ops.bisect_plane(bm, geom=vs + es + fs, plane_co=(xn, cy - d_flat - 0.002, cz), plane_no=(sg * 0.75, 1.0, 0.0))
    for v in bm.verts:
        x, y, z = v.co; ly = y - cy
        if x_h - 0.06 < x < x_s + 0.06:
            b = max(-d_flat - 0.002 - 0.75 * abs(x - xn) for xn in notches)
            if ly < b - 1e-5:
                v.co.y = cy + b; cut_v.add(v)
            elif ly < b + 1e-5 and v not in cut_v: cut_v.add(v)
    for f in bm.faces:
        if f.material_index == 0 and all(v in cut_v for v in f.verts): f.material_index = 1
    log = lg.obj(name + "_log", [M["bark"], WF, M["end"]], c)
    # угольная отбивка по неотёсанной части
    zl_ = math.sqrt(max(0.0, RL * RL - d_flat * d_flat)) * 0.97
    ln = MB(); tube(ln, [(x_j - 0.05, cy - d_flat - 0.004, cz + zl_), (LL / 2 - 0.12, cy - d_flat - 0.004, cz + zl_ + 0.004)], 0.0018, 5, 0, cap=True)
    ln.obj(name + "_line", [charcoal_mat()], c)
    # топор-тесак в бревне, скоба на правых козлах
    ax = MB()
    axe(ax, 0, 1, (1.8, cy + 0.02, cz + RL + 0.045), (-0.25, -0.7, 0.62), (0.05, 0.1, 1), scale=1.45, handle_len=0.52)
    ax.obj(name + "_axe", [M["iron"], M["timber"]], c)
    dg = MB(); xd = 1.35 + 0.22
    tube(dg, [(xd, 0.1, cz + 0.135), (xd, 0.125, cz + 0.155), (xd, 0.22, cz + 0.02), (xd, 0.2, zc + 0.12), (xd, 0.15, zc + 0.11)], 0.008, 8, 0, cap=True)
    dg.obj(name + "_dog", [M["iron"]], c)
    # щепа под стёсанным боком, отбитые щёки, кора
    ch = MB()
    for i in range(520):
        x = random.uniform(-LL / 2 + 0.1, x_j + 0.1)
        y = cy - 0.12 - abs(random.gauss(0, 0.28))
        l = random.uniform(0.06, 0.22); w = random.uniform(0.025, 0.07); t = random.uniform(0.008, 0.028)
        z = t / 2 + 0.004 + random.uniform(0, 0.035) * math.exp(-((y + 0.3) / 0.25) ** 2)
        mi = 0 if random.random() < 0.18 else 1
        wood_chip(ch, (x, y, z), random.uniform(0, 6.3), l, w, t, mi, random.uniform(0.05, 0.5) if random.random() < 0.6 else random.uniform(0.62, 0.95), curl=random.uniform(-0.02, 0.02), tilt=(random.uniform(-0.3, 0.3), random.uniform(-0.3, 0.3)))
    for i in range(70):
        x = random.uniform(-LL / 2 - 0.3, LL / 2 + 0.3); y = random.uniform(-1.1, 0.7)
        wood_chip(ch, (x, y, 0.006), random.uniform(0, 6.3), random.uniform(0.04, 0.14), random.uniform(0.02, 0.05), random.uniform(0.004, 0.01), 0 if random.random() < 0.4 else 1, random.uniform(0.6, 0.98))
    for i in range(8):
        x = random.uniform(x_h, x_j + 0.2); y = random.uniform(-0.65, -0.25); a = random.uniform(0, 6.3); Lc = random.uniform(0.15, 0.32)
        d = Vector((math.cos(a), math.sin(a), 0)) * Lc / 2
        slab(ch, Vector((x, y, 0.004)) - d, Vector((x, y, 0.004)) + d, (random.uniform(-0.1, 0.1), random.uniform(-0.1, 0.1), 1), R=RL * random.uniform(0.9, 1.05),
             f=random.uniform(0.72, 0.86), mis=(0, 1, 2), bark_up=random.random() < 0.6, rnd=random.uniform(0.1, 0.45), detail=2, rings=8, knots=0, hewn=True)
    ch.obj(name + "_chips", [M["bark"], WF, M["end"]], c)
    # земля
    prints = []
    for _ in range(22):
        prints.append((random.uniform(-2.2, 1.6), random.uniform(-1.05, -0.55), math.pi / 2 + random.uniform(-0.8, 0.8)))
    site_pad(c, name + "_ground", 6.2, 3.2, seed + 6, center=(0.0, -0.3), prints=prints, wet=[(-1.8, -1.2, 0.3, 0.35)])
    return c



# ================= СБОРКА ГРУППЫ «РЕМОНТ» =================
REPAIR = [
    ("lib_mortar_trough", mortar_trough, "Корыто для раствора: долблёная колода, известковый раствор, гребок, куча песка с деревянной лопатой, вёдра. Работник стоит с -y. ~5 x 4 м с землёй.",
     ["стройка", "ремонт", "раствор", "известь", "корыто", "песок", "лопата"], (1.0, -1.3, 0.9)),
    ("lib_lime_pit", lime_pit, "Известковая яма 2 x 1.4 м: обшивка колотыми плахами, известковое тесто с коркой, лужица, горбыль сверху, мешалка, комья негашёной извести, отвал земли. Точка вставки - центр ямы на земле; ставить на ровное.",
     ["стройка", "ремонт", "известь", "яма", "плахи", "горбыль"], (0.8, -1.3, 1.1)),
    ("lib_handbarrow", handbarrow, "Носилки для камня: жерди без коры, колотые поперечины на нагелях, ножки; на них тёсаный и бутовые камни. Ручки вдоль x.",
     ["стройка", "ремонт", "носилки", "камень"], (1.0, -1.4, 0.9)),
    ("lib_stonepile", stonepile, "Склад камня: штабель тёсаных камней на подкладках, камень в работе с киянкой и скарпелями, отсечки и пыль, куча бута, куча щебня. ~5.6 x 4.2 м.",
     ["стройка", "ремонт", "камень", "тёсаный камень", "бут", "щебень", "каменотёс"], (0.9, -1.3, 0.95)),
    ("lib_hewing", hewing, "Тёска бревна на козлах: козлы крестом из кривых жердей, бревно 4.6 м со стёсанным боком (к -y), отбитые щёки, насечки, угольная отбивка, топор-тесак, скоба, щепа горой.",
     ["стройка", "ремонт", "тёска", "бревно", "козлы", "щепа", "плотник"], (-0.7, -1.4, 0.8)),
]


def build_repair(sc, previews=True):
    '''пересобрать всю группу «ремонт», пометить ассетами (каталог «Стройка»), сделать миниатюры'''
    M = mats()
    for k in ("bark", "split", "end", "iron"): strip_lime(M[k])
    out = []
    vl = sc.view_layers[0]
    for (nm, fn, desc, tags, view) in REPAIR:
        c = fn(sc)
        for o in list(c.objects):
            if o.name.endswith("_cutter"): bpy.data.objects.remove(o)
        mark(c, "Реквизит/Стройка", desc, tags)
        out.append(c)
    for lc in vl.layer_collection.children:
        lc.exclude = True
    if previews:
        for (nm, fn, desc, tags, view) in REPAIR:
            c = bpy.data.collections[nm]
            if nm == "lib_lime_pit": preview_ground_holes(sc, [(-1.06, -0.76, 1.06, 0.76)])
            else: preview_ground_holes(sc, [])
            preview(sc, c, os.path.join(A.LIB_DIR, "build", "previews", nm + ".png"), view=view)
        preview_ground_holes(sc, [])
    return out

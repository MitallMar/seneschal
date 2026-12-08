# Дорожные камешки vp_road_stones.
# Вынесено из road_lib.py файла замка (06.12.2026) для пересборки образцов в C:\Seneshal\Assets\seneshal_flora.blend.
# ГЛАВНАЯ КОПИЯ — этот файл. В файле замка остались старые копии функций; там они остановятся с ошибкой (образцы — ссылкой).
# Запуск — через flora_build.py (см. FLORA.md).

import bpy, math, time
import numpy as np
from mathutils.kdtree import KDTree
from mathutils.bvhtree import BVHTree
from mathutils import Vector


def _mix(nt, kind, fac, a, b, x=0, y=0, blend='MIX'):
    m = nt.nodes.new('ShaderNodeMix'); m.data_type = kind; m.location = (x, y)
    if kind == 'RGBA': m.blend_type = blend
    ia, ib, o = (6, 7, 2) if kind == 'RGBA' else (2, 3, 0)
    for k, (inp, val) in enumerate(((m.inputs[0], fac), (m.inputs[ia], a), (m.inputs[ib], b))):
        if isinstance(val, bpy.types.NodeSocket): nt.links.new(val, inp)
        elif kind == 'RGBA' and k > 0: inp.default_value = (*val, 1.0) if len(val) == 3 else val
        else: inp.default_value = val
    return m.outputs[o]


def _math(nt, op, a, b=None, x=0, y=0, clamp=False):
    m = nt.nodes.new('ShaderNodeMath'); m.operation = op; m.location = (x, y); m.use_clamp = clamp
    for inp, val in ((m.inputs[0], a), (m.inputs[1], b)):
        if val is None: continue
        if isinstance(val, bpy.types.NodeSocket): nt.links.new(val, inp)
        else: inp.default_value = val
    return m.outputs[0]


# камни на дороге (по фото: мелкие серые камни по краю и кое-где посередине): прототипы скриптом, рассев по rd_stone
STONES = dict(coll='vp_road_stones', n=12, size=(0.045, 0.11), dens=7.0, dmin=0.05, scale=(0.55, 1.75), upright=0.25, view=0.05, seed=37,
              col=((0.16, 0.155, 0.145), (0.2, 0.17, 0.125), (0.1, 0.095, 0.088)))


def stone_material():
    m = bpy.data.materials.get('road_stone') or bpy.data.materials.new('road_stone')
    m.use_nodes = True; nt = m.node_tree; nt.nodes.clear(); L = nt.links.new
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (900, 0)
    bs = nt.nodes.new('ShaderNodeBsdfPrincipled'); bs.location = (600, 0)
    oi = nt.nodes.new('ShaderNodeObjectInfo'); oi.location = (-600, 200)
    cr = nt.nodes.new('ShaderNodeValToRGB'); cr.location = (-350, 200); L(oi.outputs['Random'], cr.inputs[0])
    el = cr.color_ramp.elements; el[0].position = 0.0; el[0].color = (*STONES['col'][2], 1); el[1].position = 1.0; el[1].color = (*STONES['col'][1], 1)
    e = el.new(0.45); e.color = (*STONES['col'][0], 1)
    tc = nt.nodes.new('ShaderNodeTexCoord'); tc.location = (-800, -100)
    nz = nt.nodes.new('ShaderNodeTexNoise'); nz.location = (-550, -100); L(tc.outputs['Object'], nz.inputs['Vector'])
    nz.inputs['Scale'].default_value = 40.0; nz.inputs['Detail'].default_value = 6.0
    mr = nt.nodes.new('ShaderNodeMapRange'); mr.location = (-350, -100); L(nz.outputs['Fac'], mr.inputs[0])
    mr.inputs[3].default_value = 0.75; mr.inputs[4].default_value = 1.2
    mx = _mix(nt, 'RGBA', 1.0, cr.outputs['Color'], (1, 1, 1), 0, 100, 'MULTIPLY'); L(mr.outputs[0], mx.node.inputs[7])
    # низ камня - в грунте: темнее и бурее
    sep = nt.nodes.new('ShaderNodeSeparateXYZ'); sep.location = (-550, -350); L(tc.outputs['Generated'], sep.inputs[0])
    lo = _math(nt, 'MULTIPLY', sep.outputs['Z'], 3.0, -350, -350, clamp=True)
    dirt = _mix(nt, 'RGBA', lo, (0.08, 0.06, 0.04), mx, 200, 0)
    L(dirt, bs.inputs['Base Color']); bs.inputs['Roughness'].default_value = 0.88
    bp = nt.nodes.new('ShaderNodeBump'); bp.location = (300, -250); L(nz.outputs['Fac'], bp.inputs['Height'])
    bp.inputs['Strength'].default_value = 0.35; bp.inputs['Distance'].default_value = 0.005; L(bp.outputs['Normal'], bs.inputs['Normal'])
    L(bs.outputs[0], out.inputs['Surface'])
    return m


def stone_protos():
    _flora_guard()
    import bmesh
    from mathutils import noise
    pro = bpy.data.collections['veg_protos']
    col = bpy.data.collections.get(STONES['coll']) or bpy.data.collections.new(STONES['coll'])
    if col.name not in [c.name for c in pro.children]: pro.children.link(col)
    mat = stone_material(); rng = np.random.default_rng(5)
    for k in range(STONES['n']):
        nm = 'rd_stone_%d' % k
        bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1.0)
        sy, sz = rng.uniform(0.6, 0.95), rng.uniform(0.38, 0.7)
        off = Vector(rng.uniform(-50, 50, 3).tolist())
        planes = []
        for _ in range(int(rng.integers(2, 5))):
            d = Vector(rng.normal(size=3).tolist()).normalized(); planes.append((d, rng.uniform(0.55, 0.85)))
        for vx in bm.verts:
            p = vx.co.copy()
            p *= 1 + 0.2 * noise.noise(p * 1.3 + off) + 0.07 * noise.noise(p * 3.3 + off)
            for d, o in planes:                         # сколы
                h = p.dot(d)
                if h > o: p -= d * (h - o)
            vx.co = Vector((p.x, p.y * sy, p.z * sz))
        size = rng.uniform(*STONES['size']) / 2.0
        zs = [vx.co.z for vx in bm.verts]; z0, z1 = min(zs), max(zs)
        for vx in bm.verts:
            vx.co = vx.co * size; vx.co.z -= (z0 + 0.3 * (z1 - z0)) * size      # на треть в грунте
        me = bpy.data.meshes.get(nm) or bpy.data.meshes.new(nm)
        bm.to_mesh(me); bm.free()
        me.materials.clear(); me.materials.append(mat); me.shade_smooth()
        ob = bpy.data.objects.get(nm) or bpy.data.objects.new(nm, me); ob.data = me; ob.location = (0, 0, 0)
        if ob.name not in col.objects: col.objects.link(ob)
    return col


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

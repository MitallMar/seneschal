# Пятна травы vp_patch_tall / vp_patch_short (из травы Poly Haven).
# Вынесено из veg_lib.py файла замка (06.12.2026) для пересборки образцов в C:\Seneshal\Assets\seneshal_flora.blend.
# ГЛАВНАЯ КОПИЯ — этот файл. В файле замка остались старые копии функций; там они остановятся с ошибкой (образцы — ссылкой).
# Запуск — через flora_build.py (см. FLORA.md).

import bpy, math
import numpy as np
from mathutils import Vector, Matrix, Euler


PATCH = dict(seed=3, r=1.25,
             tall=dict(n=120, variants=4, scale=(1.25, 1.85), src=('vp_gm1', ('large', 'mid', 'tall')), src2=('vp_gm2', ('c', 'd', 'e'))),
             short=dict(n=150, variants=3, scale=(0.75, 1.15), src=('vp_gm1', ('small', 'tiny', 'mid')), src2=('vp_gb', ('medium', 'seedling', 'dead', 'flattened'))))


def _coll(name, parent=None):
    c = bpy.data.collections.get(name) or bpy.data.collections.new(name)
    p = parent or bpy.context.scene.collection
    if c.name not in [ch.name for ch in p.children]: p.children.link(c)
    return c


def _merge(name, parts):
    # parts: [(объект, Matrix)] -> одна сетка со всеми материалами (UV первой развёртки)
    mats, V, L, T, U, M = [], [], [], [], [], []
    off = 0
    for ob, mx in parts:
        me = ob.data
        n = len(me.vertices); v = np.empty(n * 3); me.vertices.foreach_get('co', v); v = v.reshape(-1, 3)
        A = np.array(mx)
        V.append(v @ A[:3, :3].T + A[:3, 3])
        li = np.empty(len(me.loops), np.int32); me.loops.foreach_get('vertex_index', li)
        tot = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('loop_total', tot)
        uv = np.empty(len(me.loops) * 2, np.float32); me.uv_layers[0].data.foreach_get('uv', uv)
        pm = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get('material_index', pm)
        rm = []
        for m in me.materials:
            if m not in mats: mats.append(m)
            rm.append(mats.index(m))
        L.append(li + off); T.append(tot); U.append(uv); M.append(np.array(rm, np.int32)[pm]); off += n
    me = bpy.data.meshes.new(name)
    Vv = np.vstack(V); Ll = np.concatenate(L); Tt = np.concatenate(T)
    me.vertices.add(len(Vv)); me.vertices.foreach_set('co', Vv.astype(np.float32).ravel())
    me.loops.add(len(Ll)); me.loops.foreach_set('vertex_index', Ll.astype(np.int32))
    me.polygons.add(len(Tt)); me.polygons.foreach_set('loop_start', np.concatenate([[0], np.cumsum(Tt)[:-1]]).astype(np.int32))
    me.update(calc_edges=True)
    uvl = me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv', np.concatenate(U))
    me.polygons.foreach_set('material_index', np.concatenate(M))
    for m in mats: me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    me.update()
    return me


def _pick(coll, keys):
    obs = [o for o in bpy.data.collections[coll].objects if o.type == 'MESH']
    return [o for o in obs if any(('_' + k + '_') in o.name or o.name.endswith('_' + k) or ('_' + k) in o.name for k in keys)]


def patches():
    # пятна травы ~2.5 м: кустики в круге r (гуще к середине), случайный поворот и наклон до 8 град, масштаб из scale
    _flora_guard()
    P = PATCH; rng = np.random.default_rng(P['seed'])
    root = bpy.data.collections['veg_protos']
    out = {}
    for kind in ('tall', 'short'):
        K = P[kind]
        src = _pick(*K['src']) + _pick(*K['src2'])
        c = _coll('vp_patch_' + kind, root)
        for o in list(c.objects):
            me = o.data; bpy.data.objects.remove(o)
            if me and me.users == 0: bpy.data.meshes.remove(me)
        for v in range(K['variants']):
            parts = []
            for i in range(K['n']):
                ob = src[rng.integers(len(src))]
                r = P['r'] * math.sqrt(rng.random()) ** 1.15; a = rng.uniform(0, 2 * math.pi)
                s = rng.uniform(*K['scale'])
                rot = Euler((rng.normal(0, 0.07), rng.normal(0, 0.07), rng.uniform(0, 2 * math.pi)))
                mx = Matrix.Translation((r * math.cos(a), r * math.sin(a), -0.02)) @ rot.to_matrix().to_4x4() @ Matrix.Diagonal((s, s, s * rng.uniform(0.85, 1.2), 1))
                parts.append((ob, mx))
            nm = 'vp_patch_%s_%d' % (kind, v)
            me = _merge(nm, parts)
            o = bpy.data.objects.new(nm, me); c.objects.link(o)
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

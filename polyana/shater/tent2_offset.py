# Палатка со смещённой вершиной (09.12.2026, замечание пользователя): шест и вершина — на 1/3 длины от входа,
# ложа головой ко входу, ноги в глубину. Над сидящим — высокая часть, вход выше и круче.
# Запуск (Blender в фоне, НЕ в рабочей сессии):
#   blender -b --factory-startup --python tent2_offset.py
# Вход: C:/Polyana/Export/Tent2 (наши FBX после tent2_prep.py и tent2_frame_v2.py). Выход: C:/Polyana/Export/Tent2_offset.
#
# Что делаем:
#  1. Скос (сдвиг по Y пропорционально высоте): y' = y + A * max(z, 0) / H. Низ и углы на месте, вершина уезжает к входу
#     (вход в −Y Blender). Скос аффинный: плоские скаты остаются плоскими, боковые скаты (z зависит только от x) не меняются
#     по высоте, только перекашиваются в своей плоскости. Метки закреплений и створок — тем же скосом.
#  2. UV0 (выкройки, 1 = 12 м) пересчитываем: задний скат стал длиннее, передний короче, боковые перекошены. Каждая выкройка
#     разворачивается заново изометрично в своей плоскости и ставится на прежнее место в UV по нижнему краю (поворот — как у
#     старой выкройки). Отрисовочная сетка получает UV0 барицентрически из физической — одна функция (правило ткани).
#  3. Каркас: шест художника переносится под новую вершину (вертикально), колья и оттяжки углов — как в v2, от новых углов.
#     Новое: две оттяжки от вершины вперёд-вбок (в живой палатке длинный задний скат тянет вершину назад) к кольям перед
#     входом, ось входа свободна.
import sys, os, json, math
import bpy
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform

SRC = r'C:\Polyana\Export\Tent2'
OUT = r'C:\Polyana\Export\Tent2_offset'
os.makedirs(OUT, exist_ok=True)

H = 1.65                     # вершина, м
L2 = 1.40                    # половина длины по низу (вход −Y, зад +Y)
A = -L2 + 2 * L2 / 3         # −0,4667: вершина на 1/3 длины от входа
APEX_OLD = np.array([0.0, 0.0, H])
APEX_NEW = np.array([0.0, A, H])
REP = {'A_m': A}


def shear(P):
    P = np.array(P, float).copy()
    P[:, 1] += A * np.clip(P[:, 2], 0, None) / H
    return P


def load(name):
    bpy.ops.wm.read_homefile(use_empty=True)
    bpy.ops.import_scene.fbx(filepath=os.path.join(SRC, name + '.fbx'), use_custom_normals=False)
    obs = [o for o in bpy.context.scene.objects if o.type == 'MESH']
    assert len(obs) == 1, (name, len(obs))
    return obs[0]


def get_co(ob):
    M = np.array(ob.matrix_world)
    c = np.zeros(len(ob.data.vertices) * 3); ob.data.vertices.foreach_get('co', c); c = c.reshape(-1, 3)
    return c @ M[:3, :3].T + M[:3, 3], M


def set_co(ob, Wc, M):
    Mi = np.linalg.inv(M)
    Lc = Wc @ Mi[:3, :3].T + Mi[:3, 3]
    ob.data.vertices.foreach_set('co', Lc.reshape(-1)); ob.data.update()


def get_uv(me, i):
    u = np.zeros(len(me.loops) * 2); me.uv_layers[i].data.foreach_get('uv', u); return u.reshape(-1, 2)


def set_uv(me, i, uv):
    me.uv_layers[i].data.foreach_set('uv', np.asarray(uv, np.float64).reshape(-1)); me.update()


def export(ob, path, colors=False):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE',
                             add_leaf_bones=False, bake_anim=False, colors_type='SRGB' if colors else 'NONE',
                             use_mesh_modifiers=True)


def islands(me, uv):
    """Острова UV: грани, соседние по ребру с одинаковыми UV на обоих концах."""
    lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
    par = list(range(len(me.polygons)))
    def f(a):
        while par[a] != a:
            par[a] = par[par[a]]; a = par[a]
        return a
    edge = {}
    for p in me.polygons:
        L = list(p.loop_indices); n = len(L)
        for k in range(n):
            a, b = L[k], L[(k + 1) % n]; va, vb = lv[a], lv[b]
            ua, ub = tuple(np.round(uv[a], 6)), tuple(np.round(uv[b], 6))
            if va > vb: ua, ub = ub, ua
            key = (min(va, vb), max(va, vb))
            if key in edge:
                q, uu = edge[key]
                if uu == (ua, ub): par[f(p.index)] = f(q)
            else:
                edge[key] = (p.index, (ua, ub))
    lab = np.array([f(p.index) for p in me.polygons])
    _, lab = np.unique(lab, return_inverse=True)
    return lab, lv


def plane_frame(P, n_ref=None):
    c = P.mean(0); _, _, vt = np.linalg.svd(P - c); n = vt[2]
    if n_ref is not None and n @ n_ref < 0: n = -n
    e1 = np.cross([0, 0, 1.0], n); e1 /= np.linalg.norm(e1); e2 = np.cross(n, e1)
    return n, e1, e2, float(np.abs((P - c) @ n).max())


# ===================================================== 1. физическая сетка
sim_ob = load('SM_Tent2_Sim')
sme = sim_ob.data
co_old, Msim = get_co(sim_ob)
co_new = shear(co_old)
uv_old = get_uv(sme, 0)
lab, lv = islands(sme, uv_old)
poly_loops = np.array([list(p.loop_indices) for p in sme.polygons])     # треугольники
assert poly_loops.shape[1] == 3
loop_isl = np.zeros(len(sme.loops), np.int64)
for pi, ls in enumerate(poly_loops): loop_isl[ls] = lab[pi]
uv_new = np.zeros_like(uv_old)
isl_rep = []
for k in range(lab.max() + 1):
    ls = np.where(loop_isl == k)[0]
    vs, first = np.unique(lv[ls], return_index=True)
    U0 = uv_old[ls[first]] * 12.0                     # м
    P0, P1 = co_old[vs], co_new[vs]
    n0, a0, b0, r0 = plane_frame(P0)
    n1, a1, b1, r1 = plane_frame(P1, n0)
    I0 = np.c_[P0 @ a0, P0 @ b0]; I1 = np.c_[P1 @ a1, P1 @ b1]
    # поворот/отражение старой изометрии в старые UV (Прокруст)
    Xc, Yc = I0 - I0.mean(0), U0 - U0.mean(0)
    u, s, vt = np.linalg.svd(Xc.T @ Yc); R = u @ vt
    res_old = np.abs(Xc @ R - Yc).max()
    # новая выкройка: тот же поворот, нижний край — на прежнем месте
    zlow = P0[:, 2] < max(0.05, np.percentile(P0[:, 2], 8))
    t = (U0[zlow] - I1[zlow] @ R).mean(0)
    U1 = I1 @ R + t
    m = {v: U1[i] / 12.0 for i, v in enumerate(vs)}
    for l in ls: uv_new[l] = m[lv[l]]
    isl_rep.append({'island': int(k), 'verts': int(len(vs)), 'centroid_old': np.round(P0.mean(0), 3).tolist(),
                    'planar_cm': [round(r0 * 100, 2), round(r1 * 100, 2)], 'procrustes_old_cm': round(float(res_old) * 100, 2),
                    'uv_old_box': np.round([U0.min(0) / 12, U0.max(0) / 12], 4).tolist(),
                    'uv_new_box': np.round([U1.min(0) / 12, U1.max(0) / 12], 4).tolist()})
REP['islands'] = isl_rep
# перекрытия UV-коробок
boxes = [np.array(r['uv_new_box']) for r in isl_rep]
ov = []
for i in range(len(boxes)):
    for j in range(i + 1, len(boxes)):
        a, b = boxes[i], boxes[j]
        if (a[0] < b[1]).all() and (b[0] < a[1]).all(): ov.append((i, j))
REP['uv_box_overlaps'] = ov
REP['uv_new_range'] = [np.round(uv_new.min(0), 4).tolist(), np.round(uv_new.max(0), 4).tolist()]
# искажение выкроек: длины рёбер в 3D против UV×12
def strain(co, uv):
    e = []
    for ls in poly_loops:
        for i in range(3):
            a, b = ls[i], ls[(i + 1) % 3]
            d3 = np.linalg.norm(co[lv[a]] - co[lv[b]]); d2 = np.linalg.norm(uv[a] - uv[b]) * 12
            e.append(d2 / d3 - 1)
    e = np.abs(np.array(e)); return [round(float(np.mean(e)) * 100, 2), round(float(np.percentile(e, 99)) * 100, 2), round(float(e.max()) * 100, 2)]
REP['strain_pct_mean_p99_max'] = {'old_geom_old_uv': strain(co_old, uv_old), 'new_geom_old_uv': strain(co_new, uv_old),
                                  'new_geom_new_uv': strain(co_new, uv_new)}
top = co_new[:, 2] > H - 0.03
REP['apex_new_verts'] = np.round(co_new[top], 3).tolist()
REP['bbox_new'] = [np.round(co_new.min(0), 3).tolist(), np.round(co_new.max(0), 3).tolist()]
for suffix in ('', '_srgbfix'):
    ob = load('SM_Tent2_Sim' + suffix)
    c, M = get_co(ob)
    assert np.abs(c - co_old).max() < 1e-5, 'сетки Sim и Sim_srgbfix разные'
    set_co(ob, co_new, M); set_uv(ob.data, 0, uv_new)
    export(ob, os.path.join(OUT, 'SM_Tent2_Sim%s.fbx' % suffix), colors=True)

# ===================================================== 2. отрисовочная сетка
rob = load('SM_Tent2_Render')
rme = rob.data
rco, Mr = get_co(rob)
assert [l.name for l in rme.uv_layers][:2] == ['UV0', 'UV1'], [l.name for l in rme.uv_layers]
ruv = get_uv(rme, 0)
# BVH по треугольникам физики в старых UV
tri_v = [Vector((u, v, 0.0)) for u, v in uv_old]
bvh = BVHTree.FromPolygons(tri_v, [tuple(int(x) for x in ls) for ls in poly_loops], all_triangles=True)
key = np.round(ruv, 7)
uniq, inv = np.unique(key, axis=0, return_inverse=True)
inv = inv.reshape(-1)
new_u = np.zeros((len(uniq), 2)); dmax = 0.0
for i, (u, v) in enumerate(uniq):
    p = Vector((u, v, 0.0))
    loc, nrm, fi, d = bvh.find_nearest(p)
    dmax = max(dmax, d)
    la, lb, lc = poly_loops[fi]
    q = barycentric_transform(p, tri_v[la], tri_v[lb], tri_v[lc],
                              Vector((*uv_new[la], 0)), Vector((*uv_new[lb], 0)), Vector((*uv_new[lc], 0)))
    new_u[i] = (q.x, q.y)
ruv_new = new_u[inv]
REP['render'] = {'verts': len(rco), 'loops': len(ruv), 'uv_unique': len(uniq), 'uv_lookup_max_dist': float(dmax)}
rco_new = shear(rco)
set_co(rob, rco_new, Mr); set_uv(rme, 0, ruv_new)
# проверка «одна функция»: UV0 отрисовки в вершинах, совпадающих с вершинами физики
from mathutils.kdtree import KDTree
kd = KDTree(len(co_new))
for i, p in enumerate(co_new): kd.insert(Vector(p), i)
kd.balance()
rlv = np.zeros(len(rme.loops), np.int64); rme.loops.foreach_get('vertex_index', rlv)
worst = 0.0
for l in range(0, len(rlv), 7):
    p, i, d = kd.find(Vector(rco_new[rlv[l]]))
    if d < 1e-5:
        # тот же остров: ближайшая UV среди петель физики этой вершины
        cand = uv_new[lv == i]
        worst = max(worst, float(np.min(np.linalg.norm(cand - ruv_new[l], axis=1))))
REP['render']['uv_match_at_sim_verts_max'] = worst
export(rob, os.path.join(OUT, 'SM_Tent2_Render.fbx'))

# ===================================================== 3. метки
for nm in ('SM_Tent2_PinMarker', 'SM_Tent2_FreeMarker', 'SM_Tent2_DoorMarker', 'SM_Tent2_NoDoorMarker'):
    ob = load(nm); c, M = get_co(ob); set_co(ob, shear(c), M)
    export(ob, os.path.join(OUT, nm + '.fbx'))
    REP[nm] = len(c)

# ===================================================== 4. каркас v3
fr = load('SM_Tent2_Frame')
fco, Mf = get_co(fr)
fme = fr.data
pole_ids = np.arange(20)
pole = fco[pole_ids]
REP['pole_old'] = {'xy_max_cm': round(float(np.abs(pole[:, :2]).max()) * 100, 2), 'z_cm': [round(float(pole[:, 2].min()) * 100, 1), round(float(pole[:, 2].max()) * 100, 1)]}
assert np.abs(pole[:, :2]).max() < 0.05, 'первые 20 вершин каркаса — не шест'
fuv = get_uv(fme, 0)
pole_faces, pole_loops = [], []
for p in fme.polygons:
    if all(v < 20 for v in p.vertices):
        pole_faces.append(tuple(p.vertices)); pole_loops.append([tuple(fuv[l]) for l in p.loop_indices])
pole_new = pole + np.array([0.0, A, 0.0])          # шест вертикально под новой вершиной

V, F, UV, MAT = [], [], [], []
def add_face(idx, uvs, m):
    F.append(idx); UV.append(uvs); MAT.append(m)

def tube(pts, rad, seg, m, vscale, cap_end=False):
    pts = np.asarray(pts, float); n = len(pts)
    rad = np.broadcast_to(np.asarray(rad, float), (n,))
    rings = []; up = np.array([0, 0, 1.0]); L = 0.0
    for i in range(n):
        t = pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]; t /= np.linalg.norm(t)
        ref = up if abs(t @ up) < 0.9 else np.array([1.0, 0, 0])
        x = np.cross(t, ref); x /= np.linalg.norm(x); y = np.cross(t, x)
        if i: L += np.linalg.norm(pts[i] - pts[i - 1])
        ring = []
        for k in range(seg + 1):
            ang = 2 * math.pi * k / seg
            V.append(pts[i] + rad[i] * (math.cos(ang) * x + math.sin(ang) * y)); ring.append((len(V) - 1, k / seg, L / vscale))
        rings.append(ring)
    for i in range(n - 1):
        for k in range(seg):
            a0, b0, c0, d0 = rings[i][k], rings[i][k + 1], rings[i + 1][k + 1], rings[i + 1][k]
            add_face([a0[0], b0[0], c0[0], d0[0]], [(a0[1], a0[2]), (b0[1], b0[2]), (c0[1], c0[2]), (d0[1], d0[2])], m)
    if cap_end:
        c = len(V); V.append(pts[-1]); r = rings[-1]
        for k in range(seg):
            a1, a2 = 2 * math.pi * k / seg, 2 * math.pi * (k + 1) / seg
            add_face([r[k][0], r[k + 1][0], c], [(0.5 + 0.5 * math.cos(a1), 0.5 + 0.5 * math.sin(a1)),
                                                (0.5 + 0.5 * math.cos(a2), 0.5 + 0.5 * math.sin(a2)), (0.5, 0.5)], m)

pv0 = len(V)
for p in pole_new: V.append(p)
for f, uvs in zip(pole_faces, pole_loops): add_face([pv0 + v for v in f], uvs, 0)

STAKE_LEN, STAKE_ABOVE = 0.30, 0.15
LEAN = math.radians(18)

def stake(base_xy, d):
    """Кол: d — горизонталь от палатки (наклон наружу). Возвращает верх и ось."""
    base = np.array([base_xy[0], base_xy[1], 0.0])
    axis = np.array([d[0] * math.sin(LEAN), d[1] * math.sin(LEAN), math.cos(LEAN)])
    bottom = base - axis * (STAKE_LEN - STAKE_ABOVE); top = base + axis * STAKE_ABOVE
    pts = [bottom + (top - bottom) * i / 6 for i in range(7)]
    tube(pts, [0.006, 0.011, 0.015, 0.016, 0.016, 0.016, 0.015], 12, 0, 0.35, cap_end=True)
    return top, axis

def rope(a0, notch, sag, m=16, rad=0.0045):
    pts = []
    for i in range(m + 1):
        s = i / m; p = a0 + (notch - a0) * s; p = p.copy(); p[2] -= sag * math.sin(math.pi * s); pts.append(p)
    tube(pts, rad, 8, 1, 0.08)
    return pts

def stake_loop(notch, d):
    ring = [notch + 0.019 * np.array([math.cos(t) * d[0] - math.sin(t) * d[1], math.cos(t) * d[1] + math.sin(t) * d[0], 0])
            for t in np.linspace(0, 2 * math.pi, 17)]
    tube(ring, 0.0045, 8, 1, 0.08)

# --- углы: как v2, от новых углов и новой вершины
tips = []
for sx in (-1, 1):
    for sy in (-1, 1):
        q = co_new[(np.sign(co_new[:, 0]) == sx) & (np.sign(co_new[:, 1]) == sy) & (co_new[:, 2] < 0.1)]
        tips.append(q[np.argmax(np.abs(q[:, 0]) + np.abs(q[:, 1]))])
tips = np.array(tips)
corner = []
for tip in tips:
    d = np.array([tip[0], tip[1], 0.0]); d /= np.linalg.norm(d)
    top, axis = stake(np.array(tip[:2]) + d[:2] * 0.42, d)
    hz = 0.14
    a0 = tip + (APEX_NEW - tip) * ((hz - tip[2]) / (APEX_NEW[2] - tip[2])) + d * 0.012
    notch = top - axis * 0.04 - d * 0.012
    rope(a0, notch, 0.015); stake_loop(notch, d)
    corner.append({'tip_cm': np.round(tip * 100, 1).tolist(), 'stake_top_cm': np.round(top * 100, 1).tolist()})
REP['corner'] = corner

# --- оттяжки вершины: вперёд-вбок под ~40° к земле, разведены на ±35° от оси входа (ось входа свободна)
ELEV, SPLAY = math.radians(40), math.radians(35)
D = H / math.tan(ELEV)
pole_top_z = float(pole_new[:, 2].max())
apex_guys = []
# петля-кольцо на вершине снаружи полотна
# петля вокруг кончика шеста над полотном: шест у верха r 2,4 см (верх шеста 168 см, полотно сходится к 165)
RING_R = 0.029
ring_c = APEX_NEW + np.array([0, 0, -0.002])
ring = [ring_c + np.array([RING_R * math.cos(t), RING_R * math.sin(t), 0.0]) for t in np.linspace(0, 2 * math.pi, 21)]
tube(ring, 0.0045, 8, 1, 0.08)
for sx in (-1, 1):
    dirh = np.array([sx * math.sin(SPLAY), -math.cos(SPLAY), 0.0])     # вход — −Y
    sxy = APEX_NEW[:2] + dirh[:2] * D
    top, axis = stake(sxy, dirh)
    a0 = ring_c + dirh * RING_R
    notch = top - axis * 0.04 - dirh * 0.012
    L = float(np.linalg.norm(notch - a0))
    pts = rope(a0, notch, 0.012 * L, m=28)
    stake_loop(notch, dirh)
    # верёвка должна идти над тканью: высота ската под верёвкой (минимум плоскостей пирамиды)
    clear = []
    for p in pts[1:-1]:
        x, y, z = p
        planes = [H * (1 - abs(x) / 1.2), H * (y + L2) / (A + L2) if y < A else 9, H * (L2 - y) / (L2 - A) if y >= A else 9]
        hs = min(planes)
        if abs(x) < 1.2 and abs(y) < L2: clear.append(z - hs)
    apex_guys.append({'stake_xy_cm': np.round(sxy * 100, 1).tolist(), 'stake_top_cm': np.round(top * 100, 1).tolist(),
                      'rope_len_cm': round(L * 100, 1), 'min_clear_over_cloth_cm': round(min(clear) * 100, 1) if clear else None})
REP['apex_guys'] = apex_guys
REP['pole_top_z_cm'] = round(pole_top_z * 100, 1)

bpy.ops.wm.read_homefile(use_empty=True)
me = bpy.data.meshes.new('SM_Tent2_Frame')
me.from_pydata([tuple(v) for v in V], [], F)
uvl = me.uv_layers.new(name='UVMap')
for poly, uvs in zip(me.polygons, UV):
    for li, uv in zip(poly.loop_indices, uvs): uvl.data[li].uv = uv
for nm in ('Tent2_Timber', 'Tent2_Hemp'): me.materials.append(bpy.data.materials.get(nm) or bpy.data.materials.new(nm))
me.polygons.foreach_set('material_index', MAT)
for p in me.polygons: p.use_smooth = True
ob = bpy.data.objects.new('SM_Tent2_Frame', me); bpy.context.scene.collection.objects.link(ob)
export(ob, os.path.join(OUT, 'SM_Tent2_Frame.fbx'))
REP['frame'] = {'verts': len(V), 'faces': len(F)}

# геометрия для ответа: высоты, скаты
REP['slopes_deg'] = {'front': round(math.degrees(math.atan2(H, A + L2)), 1), 'back': round(math.degrees(math.atan2(H, L2 - A)), 1),
                     'side': round(math.degrees(math.atan2(H, 1.2)), 1)}
REP['slant_m'] = {'front': round(math.hypot(H, A + L2), 3), 'back': round(math.hypot(H, L2 - A), 3)}
json.dump(REP, open(os.path.join(OUT, 'tent2_offset_report.json'), 'w'), ensure_ascii=False, indent=1)
print('REPORT', json.dumps(REP, ensure_ascii=False))

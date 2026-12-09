# Палатка «Великого леса» от художника → сетки для Unreal с учётом уроков шатра барона (08.12.2026).
# Запуск (облако, bpy): python3 -I tent2_prep.py -- <папка комплекта палатки> <папка вывода> [tent_ground.json]
#
# Что меняем в комплекте художника и почему:
#  1. Низ наружного полотна уходит на 3 см в землю (у художника висит на 2,2 см над землёй) и прибит:
#     урок 7 шатра — изнутри был виден просвет между землёй и стеной. Углы и концы оттяжек сдвигаются вместе с ним.
#  2. Отрисовочная сетка плотнее физической ×4 по стороне (у художника они одинаковые, шаг 7,5 см — грубо для крупных планов).
#  3. UV0 у физической и отрисовочной сеток — одна функция (UV выкроек художника, 1 = 12 м); текстурные UV художника — в UV1.
#     Урок штандарта/шатра: UV физической и отрисовочной сеток совпадают.
#  4. Закрепления: подвижность (Mobility) пишется в цвет вершин в двух кодировках (Unreal может «раскодировать» sRGB),
#     плюс запасной путь шатра — меш-метки закреплённых и свободных мест для переноса по положению (номерами не закрепляем).
#  5. Всё — FBX одним экспортёром: метки и ткань проходят одно и то же преобразование осей в Unreal.
import sys, os, json, csv, math
import bpy, bmesh
import numpy as np

argv = sys.argv[sys.argv.index('--') + 1:]
SRC, OUT = argv[0], argv[1]
GROUND = argv[2] if len(argv) > 2 else None
os.makedirs(OUT, exist_ok=True)

APEX = np.array([0.0, 0.0, 1.65])
Z_BAND = 0.30          # ниже этой высоты стена плавно вытягивается вдоль ската
Z_BOTTOM_NEW = -0.03   # низ полотна в землю на 3 см
MD_MAX = 27.0          # см, High в MaxDistance (как у художника)
NOPIN_NEAR_OPENING = 0.12  # м: у краёв входного разреза низ не прибиваем
N_OUTER = 2673         # вершины 0..2672 — наружное полотно, дальше две створки (по 561)


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def imp(p):
    bpy.ops.import_scene.fbx(filepath=p)
    return [o for o in bpy.context.scene.objects if o.type == 'MESH']


def srgb_enc(x):
    x = np.clip(x, 0, 1)
    return np.where(x <= 0.0031308, 12.92 * x, 1.055 * np.power(x, 1 / 2.4) - 0.055)


def gz(x, y):
    """Поправка высоты земли (м) в локальной точке палатки; без файла — 0."""
    if not GROUND:
        return 0.0
    G = json.load(open(GROUND))
    st, h, d = G['step_cm'] / 100, G['half_cm'] / 100, G['dz_cm']
    n = len(d); fx, fy = (x + h) / st, (y + h) / st
    i = max(0, min(n - 2, int(fx))); j = max(0, min(n - 2, int(fy)))
    tx = min(1, max(0, fx - i)); ty = min(1, max(0, fy - j))
    return (d[j][i] * (1 - tx) * (1 - ty) + d[j][i + 1] * tx * (1 - ty) + d[j + 1][i] * (1 - tx) * ty + d[j + 1][i + 1] * tx * ty) / 100


# ---------- исходные данные
reset(); sim_ob = imp(SRC + '/Cloth/SM_Tent_Sim.fbx')[0]
sme = sim_ob.data
nv = len(sme.vertices)
co0 = np.array([sim_ob.matrix_world @ v.co for v in sme.vertices])
sim_poly = [tuple(p.vertices) for p in sme.polygons]
sim_uv = np.zeros(len(sme.loops) * 2); sme.uv_layers[0].data.foreach_get('uv', sim_uv); sim_uv = sim_uv.reshape(-1, 2)
rows = list(csv.DictReader(open(SRC + '/Cloth/MaxDistance_cm.csv')))
md0 = np.array([float(r['max_distance_cm']) for r in rows])
assert len(md0) == nv and np.abs(np.array([[float(r[k]) for k in ('blender_x_m', 'blender_y_m', 'blender_z_m')] for r in rows]) - co0).max() < 1e-4
bm = bmesh.new(); bm.from_mesh(sme); bm.verts.ensure_lookup_table()
bnd = np.zeros(nv, bool)
for e in bm.edges:
    if e.is_boundary:
        for v in e.verts: bnd[v.index] = True
bm.free()

reset(); rob = imp(SRC + '/Meshes/SK_TentCloth.fbx')[0]
rme = rob.data
assert [tuple(p.vertices) for p in rme.polygons] == sim_poly, 'топология отрисовки и физики художника разная'
tex_uv = np.zeros(len(rme.loops) * 2); rme.uv_layers[0].data.foreach_get('uv', tex_uv); tex_uv = tex_uv.reshape(-1, 2)
slot = np.zeros(len(rme.polygons), np.int64); rme.polygons.foreach_get('material_index', slot)
slot_names = [m.name for m in rme.materials]          # Outer, OuterPatch, Door

# ---------- 1. низ в землю
outer = np.arange(nv) < N_OUTER
z_bot0 = co0[outer & bnd, 2].min()                     # 0.022
opening = np.where(outer & bnd & (co0[:, 2] > 0.15))[0]  # края входного разреза

co = co0.copy()
k_bot = (APEX[2] - Z_BOTTOM_NEW) / (APEX[2] - z_bot0)
band = outer & (co0[:, 2] < Z_BAND)
t = np.clip((Z_BAND - co0[:, 2]) / (Z_BAND - z_bot0), 0, 1)
t = t * t * (3 - 2 * t)                                # плавно, без излома стены
# Углы с петлями оттяжек оставляем как у художника (над землёй): иначе оттяжка уходит под землю.
# Вес растяжки плавно падает к углу: 0 ближе 8 см, 1 дальше 35 см (по горизонтали).
pin0_low = np.where((md0 == 0) & (co0[:, 2] < 0.2))[0]
tips = []
for sx in (-1, 1):
    for sy in (-1, 1):
        q = pin0_low[(np.sign(co0[pin0_low, 0]) == sx) & (np.sign(co0[pin0_low, 1]) == sy)]
        tips.append(co0[q[np.argmax(np.abs(co0[q, 0]) + np.abs(co0[q, 1]))]])
tips = np.array(tips)
dc = np.min(np.linalg.norm(co0[:, None, :2] - tips[None, :, :2], axis=2), axis=1)
wc = np.clip((dc - 0.08) / (0.35 - 0.08), 0, 1); wc = wc * wc * (3 - 2 * wc)
t = t * wc
k = 1 + (k_bot - 1) * t
co[band] = APEX + (co0[band] - APEX) * k[band, None]
# рельеф: опустить/поднять полосу низа на высоту земли под ней (вес t — только низ стены)
if GROUND:
    for i in np.where(band)[0]:
        co[i, 2] += gz(co[i, 0], co[i, 1]) * t[i]
delta = co - co0

# ---------- подвижность
md = md0.copy()
bottom_row = outer & bnd & (co0[:, 2] < 0.15)
if len(opening):
    from scipy.spatial import cKDTree
    d_open, _ = cKDTree(co0[opening][:, :2]).query(co0[:, :2])
else:
    d_open = np.full(nv, 9.0)
pin_bottom = bottom_row & (d_open > NOPIN_NEAR_OPENING)
md[pin_bottom] = 0.0
# ряд над низом — не дальше 2 см (плавный переход к 7 см стены)
near_bottom = outer & ~pin_bottom & (co[:, 2] < 0.09) & (d_open > NOPIN_NEAR_OPENING)
md[near_bottom] = np.minimum(md[near_bottom], 2.0)
w_lin = md / MD_MAX
stats = {'corner_tips_z_cm': [round(float(z) * 100, 1) for z in tips[:, 2]], 'verts': int(nv), 'pinned_artist': int((md0 == 0).sum()), 'pinned_now': int((md == 0).sum()),
         'pinned_bottom_added': int(pin_bottom.sum() - (pin_bottom & (md0 == 0)).sum()),
         'bottom_z_new_cm': [round(float(co[bottom_row, 2].min() * 100), 2), round(float(co[bottom_row, 2].max() * 100), 2)],
         'corner_shift_cm': round(float(np.linalg.norm(delta[(md0 == 0) & (co0[:, 2] < 0.2)], axis=1).max() * 100), 2),
         'check_points': {'apex_v0': float(w_lin[0]), 'wall_v100': float(w_lin[100]), 'door_free_max': float(w_lin.max())}}


# ---------- построение мешей в Blender
def make_mesh(name, verts, polys, uv_layers, colors=None, mats=None, mat_idx=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], polys)
    me.update()
    for uvn, uvarr in uv_layers:
        l = me.uv_layers.new(name=uvn); l.data.foreach_set('uv', uvarr.reshape(-1))
    if colors is not None:
        for cn, vals in colors:          # vals — значение по вершине, пишем как есть в байты (color_srgb)
            ca = me.color_attributes.new(cn, 'BYTE_COLOR', 'CORNER')
            lv = np.zeros(len(me.loops), np.int64); me.loops.foreach_get('vertex_index', lv)
            c = np.ones((len(me.loops), 4), np.float32); c[:, 0] = c[:, 1] = c[:, 2] = vals[lv]
            ca.data.foreach_set('color_srgb', c.reshape(-1))
    if mats:
        for m in mats:
            me.materials.append(bpy.data.materials.get(m) or bpy.data.materials.new(m))
        me.polygons.foreach_set('material_index', mat_idx)
    for p in me.polygons: p.use_smooth = True
    ob = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(ob)
    return ob


def export(ob, path, colors=False):
    bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
    bpy.ops.export_scene.fbx(filepath=path, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE',
                             add_leaf_bones=False, bake_anim=False, colors_type='SRGB' if colors else 'NONE',
                             use_mesh_modifiers=True)


# физическая: две кодировки подвижности
for suffix, vals in (('', w_lin), ('_srgbfix', srgb_enc(w_lin))):
    reset()
    ob = make_mesh('SM_Tent2_Sim' + suffix, co, sim_poly, [('UV0', sim_uv)], colors=[('Mobility', vals)],
                   mats=['Tent2_Sim'], mat_idx=np.zeros(len(sim_poly), np.int64))
    export(ob, OUT + '/SM_Tent2_Sim%s.fbx' % suffix, colors=True)

# метки для переноса по положению (запасной путь): закреплённые треугольники и свободные
pinned = md == 0
# Метка закреплённых — по крошечному треугольнику (r 3 мм) на каждой закреплённой вершине: закрепления здесь узкие
# (ряд низа, 13 вершин вершины), целых закреплённых треугольников почти нет (урок шатра: метка должна покрывать места).
def _normals(points, polys):
    n = np.zeros_like(points)
    for p in polys:
        a, b, c = points[p[0]], points[p[1]], points[p[2]]
        fn = np.cross(b - a, c - a)
        for v in p: n[v] += fn
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-9)
nrm = _normals(co, sim_poly)
pv = np.where(pinned)[0]; mv = []; mf = []
for i in pv:
    nz = nrm[i]; ax = np.cross(nz, [0, 0, 1.0]) if abs(nz[2]) < 0.9 else np.cross(nz, [1.0, 0, 0])
    ax /= np.linalg.norm(ax); ay = np.cross(nz, ax)
    b0 = len(mv)
    for a in (0, 2.094, 4.189): mv.append(co[i] + 0.003 * (math.cos(a) * ax + math.sin(a) * ay))
    mf.append((b0, b0 + 1, b0 + 2))
reset()
ob = make_mesh('SM_Tent2_PinMarker', np.array(mv), mf, [('UV0', np.zeros((len(mf) * 3, 2)))], mats=['Tent2_Marker'], mat_idx=np.zeros(len(mf), np.int64))
export(ob, OUT + '/SM_Tent2_PinMarker.fbx'); stats['SM_Tent2_PinMarker'] = {'verts': len(mv), 'tris': len(mf), 'pinned_verts': int(len(pv))}
for nm, ok in (('SM_Tent2_FreeMarker', lambda vs: not any(pinned[v] for v in vs)),
               ('SM_Tent2_DoorMarker', lambda vs: all(v >= N_OUTER for v in vs)),
               ('SM_Tent2_NoDoorMarker', lambda vs: all(v < N_OUTER for v in vs))):
    sel = [p for p in sim_poly if ok(p)]
    used = sorted({v for p in sel for v in p}); remap = {v: i for i, v in enumerate(used)}
    reset()
    ob = make_mesh(nm, co[used], [tuple(remap[v] for v in p) for p in sel],
                   [('UV0', np.zeros((sum(len(p) for p in sel), 2)))], mats=['Tent2_Marker'], mat_idx=np.zeros(len(sel), np.int64))
    export(ob, OUT + '/%s.fbx' % nm)
    stats[nm] = {'verts': len(used), 'tris': len(sel)}

# отрисовочная: та же сетка, UV0 — выкройки (как у физики), UV1 — текстурные UV художника, 3 слота; ×4 по стороне
reset()
ob = make_mesh('SM_Tent2_Render', co, sim_poly, [('UV0', sim_uv), ('UV1', tex_uv)],
               mats=['Tent2_' + s for s in slot_names], mat_idx=slot)
mod = ob.modifiers.new('sub', 'SUBSURF'); mod.subdivision_type = 'SIMPLE'; mod.levels = mod.render_levels = 2
export(ob, OUT + '/SM_Tent2_Render.fbx')
dg = bpy.context.evaluated_depsgraph_get(); em = ob.evaluated_get(dg).to_mesh()
stats['render'] = {'verts': len(em.vertices), 'tris': sum(len(p.vertices) - 2 for p in em.polygons)}

# ---------- каркас: концы оттяжек у углов полотна — за углами
reset(); fr = imp(SRC + '/Meshes/SM_Frame.fbx')[0]
fme = fr.data
fco = np.array([fr.matrix_world @ v.co for v in fme.vertices])
corner_pts = co0[(md0 == 0) & (co0[:, 2] < 0.2)]
corner_d = delta[(md0 == 0) & (co0[:, 2] < 0.2)]
from scipy.spatial import cKDTree
tr = cKDTree(corner_pts)
hemp = {i for p in fme.polygons if fme.materials[p.material_index].name.startswith('Hemp') for i in p.vertices}
moved = 0
for i in hemp:
    d, j = tr.query(fco[i])
    if d < 0.08 and np.linalg.norm(corner_d[j]) > 1e-4:
        fco[i] = fco[i] + corner_d[j]; moved += 1
fr.matrix_world.identity()
for i, v in enumerate(fme.vertices): v.co = fco[i]
for m in fme.materials: m.name = 'Tent2_' + m.name.split('.')[0]
stats['frame_rope_verts_moved'] = moved
export(fr, OUT + '/SM_Tent2_Frame.fbx')

json.dump(stats, open(OUT + '/tent2_prep_report.json', 'w'), ensure_ascii=False, indent=1)
np.save(OUT + '/_co.npy', co); np.save(OUT + '/_md.npy', md)
print('REPORT', json.dumps(stats, ensure_ascii=False))

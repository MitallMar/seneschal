# Полянка — черновая земля для пробы Mesh Terrain (08.12.2026).
# Запуск фоном: blender -b --factory-startup --python terrain_gen.py -- [step_cm]
# Делает C:\Polyana\Blender\terrain.blend (объект Terrain_Draft) и C:\Polyana\Export\Terrain\SM_Terrain_Draft.obj
# Оси Blender: X поперёк (25 м), Y вдоль (35 м); болото на +Y, дорога вдоль -X; метры.
import bpy, bmesh, sys, math, os, json, time
import numpy as np

SIZE = (25.0, 35.0)
STEP = 0.05
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
if argv: STEP = float(argv[0]) / 100.0
SEED = 7
OUT_BLEND = r'C:\Polyana\Blender\terrain.blend'
OUT_DIR = r'C:\Polyana\Export\Terrain'

rng = np.random.default_rng(SEED)

def vnoise(X, Y, cell, amp, seed):
    """Значение-шум (гладкая интерполяция случайной решётки), без периода."""
    r = np.random.default_rng(seed)
    gx = int((X.max() - X.min()) / cell) + 4
    gy = int((Y.max() - Y.min()) / cell) + 4
    G = r.uniform(-1, 1, (gy, gx))
    u = (X - X.min()) / cell + 1; v = (Y - Y.min()) / cell + 1
    i = np.floor(u).astype(int); j = np.floor(v).astype(int)
    fu = u - i; fv = v - j
    su = fu * fu * (3 - 2 * fu); sv = fv * fv * (3 - 2 * fv)
    a = G[j, i]; b = G[j, i + 1]; c = G[j + 1, i]; d = G[j + 1, i + 1]
    return amp * (a + (b - a) * su + (c - a) * sv + (a - b - c + d) * su * sv)

def smooth(t):
    t = np.clip(t, 0, 1); return t * t * (3 - 2 * t)

def build():
    nx = int(round(SIZE[0] / STEP)) + 1; ny = int(round(SIZE[1] / STEP)) + 1
    xs = np.linspace(-SIZE[0] / 2, SIZE[0] / 2, nx); ys = np.linspace(-SIZE[1] / 2, SIZE[1] / 2, ny)
    X, Y = np.meshgrid(xs, ys)
    # общий уклон к болоту (+Y) и пологие бугры
    Z = -0.03 * Y
    Z += vnoise(X, Y, 7.0, 0.22, SEED) + vnoise(X, Y, 3.0, 0.08, SEED + 1)
    Z += vnoise(X, Y, 0.9, 0.025, SEED + 2) + vnoise(X, Y, 0.3, 0.008, SEED + 3)
    # край болота: от y=9 рельеф уходит вниз к воде (уровень воды ~ -1.0), извилистая кромка
    edge = 9.0 + vnoise(X, X * 0, 5.0, 1.8, SEED + 4)  # кромка зависит только от X
    t = smooth((Y - edge) / 3.0)
    Z = Z * (1 - 0.6 * t) - 0.9 * t + vnoise(X, Y, 1.2, 0.06, SEED + 5) * t
    # кочки у кромки
    Z += np.clip(vnoise(X, Y, 0.8, 0.25, SEED + 6), 0, None) * smooth(1 - np.abs(Y - edge - 1.5) / 2.5)
    # дорога вдоль -X: две колеи (ширина 0.3, колея 1.5 м), лёгкий изгиб
    cx = -8.5 + 0.8 * np.sin(Y / 9.0)
    for off in (-0.75, 0.75):
        d = np.abs(X - (cx + off))
        Z -= 0.09 * smooth(1 - d / 0.22) * (1 - 0.7 * t)
    # площадка лагеря не выравнивается специально — проверка модификатора в Unreal
    return xs, ys, Z, edge

def make_object(xs, ys, Z):
    nx, ny = len(xs), len(ys)
    me = bpy.data.meshes.new('Terrain_Draft')
    X, Y = np.meshgrid(xs, ys)
    co = np.stack([X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    idx = np.arange(nx * ny).reshape(ny, nx)
    a = idx[:-1, :-1].ravel(); b = idx[:-1, 1:].ravel(); c = idx[1:, 1:].ravel(); d = idx[1:, :-1].ravel()
    quads = np.stack([a, b, c, d], 1)
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(quads.size); me.loops.foreach_set('vertex_index', quads.ravel().astype(np.int32))
    me.polygons.add(len(quads))
    me.polygons.foreach_set('loop_start', (np.arange(len(quads)) * 4).astype(np.int32))
    me.update(calc_edges=True); me.validate()
    uv = me.uv_layers.new(name='UVMap')
    lv = quads.ravel()
    uvs = np.stack([X.ravel()[lv], Y.ravel()[lv]], 1).astype(np.float32)  # UV в метрах
    uv.data.foreach_set('uv', uvs.ravel())
    me.shade_smooth()
    mat = bpy.data.materials.new('MT_Ground'); me.materials.append(mat)
    ob = bpy.data.objects.new('Terrain_Draft', me); bpy.context.scene.collection.objects.link(ob)
    return ob

def run():
    t0 = time.time()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    xs, ys, Z, edge = build()
    ob = make_object(xs, ys, Z)
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    for o in bpy.context.scene.objects: o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    obj = os.path.join(OUT_DIR, 'SM_Terrain_Draft.obj')
    bpy.ops.wm.obj_export(filepath=obj, export_selected_objects=True, global_scale=100.0,
                          forward_axis='NEGATIVE_Y', up_axis='Z', export_normals=True, export_uv=True,
                          export_materials=True, export_triangulated_mesh=True, export_object_groups=False)
    # контрольные точки (Blender, м) для сверки в Unreal
    checks = []
    for fx, fy in ((0.3, 0.2), (0.7, 0.35), (0.5, 0.5), (0.25, 0.8), (0.8, 0.9)):
        i = int(fx * (len(xs) - 1)); j = int(fy * (len(ys) - 1))
        checks.append([round(float(xs[i]), 3), round(float(ys[j]), 3), round(float(Z[j, i]), 4)])
    info = {'step_m': STEP, 'size_m': SIZE, 'verts': int(Z.size), 'tris': int((len(xs) - 1) * (len(ys) - 1) * 2),
            'z_range': [float(Z.min()), float(Z.max())], 'checks_blender_m': checks,
            'obj': obj, 'obj_mb': round(os.path.getsize(obj) / 1e6, 1), 'sec': round(time.time() - t0, 1)}
    json.dump(info, open(os.path.join(OUT_DIR, 'SM_Terrain_Draft.json'), 'w'), indent=1)
    print('TERRAIN_DONE', json.dumps(info))

run()

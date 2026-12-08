# Полянка «Великий лес» — сборка земли в Blender (фоном) и выгрузка OBJ (08.12.2026).
# Запуск: blender -b --factory-startup --python great_forest_build.py
import os, sys, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import bpy
import great_forest_plan as P

OUT_BLEND = 'C:/Polyana/Blender/great_forest.blend'
OUT_DIR = 'C:/Polyana/Export/Terrain'
MIRROR_X = os.environ.get('GF_MIRROR_X', '1') == '1'


def build():
    t0 = time.time()
    trees = P.make_trees()
    xs, ys = P.grid(0.06, 0.25)
    X, Y = np.meshgrid(xs, ys)
    Z = P.heights(X, Y, trees)
    ny, nx = Z.shape
    bpy.ops.wm.read_homefile(use_empty=True)
    me = bpy.data.meshes.new('GreatForest_Ground')
    # Импорт OBJ (forward −Y, Interchange) зеркалит X: в Unreal x = −x Blender (проверено 08.12 по точкам PCG).
    # Поэтому меш пишем с X = −X плана и обратным обходом граней — в Unreal земля встаёт в осях плана.
    mx = -1.0 if MIRROR_X else 1.0
    co = np.stack([mx * X.ravel(), Y.ravel(), Z.ravel()], 1).astype(np.float32)
    idx = np.arange(nx * ny).reshape(ny, nx)
    q = np.stack([idx[:-1, :-1].ravel(), idx[:-1, 1:].ravel(), idx[1:, 1:].ravel(), idx[1:, :-1].ravel()], 1)
    if MIRROR_X:
        q = q[:, ::-1].copy()
    me.vertices.add(len(co)); me.vertices.foreach_set('co', co.ravel())
    me.loops.add(q.size); me.loops.foreach_set('vertex_index', q.ravel().astype(np.int32))
    me.polygons.add(len(q)); me.polygons.foreach_set('loop_start', (np.arange(len(q)) * 4).astype(np.int32))
    me.update(calc_edges=True); me.validate()
    uv = me.uv_layers.new(name='UVMap')
    lv = q.ravel()
    uv.data.foreach_set('uv', np.stack([X.ravel()[lv], Y.ravel()[lv]], 1).astype(np.float32).ravel())
    me.shade_smooth()
    me.materials.append(bpy.data.materials.new('MT_ForestGround'))
    ob = bpy.data.objects.new('GreatForest_Ground', me)
    bpy.context.scene.collection.objects.link(ob)
    os.makedirs(OUT_DIR, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=OUT_BLEND)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    obj = OUT_DIR + '/SM_GreatForest_Ground.obj'
    bpy.ops.wm.obj_export(filepath=obj, export_selected_objects=True, global_scale=100.0,
                          forward_axis='NEGATIVE_Y', up_axis='Z', export_normals=True, export_uv=True,
                          export_materials=True, export_triangulated_mesh=True, export_object_groups=False)
    plan = P.plan_dict(trees)
    def zat(x, y):
        i = int(np.argmin(np.abs(xs - x))); j = int(np.argmin(np.abs(ys - y)))
        return round(float(Z[j, i]), 4)
    for t in plan['trees']:
        t['z'] = zat(t['x'], t['y'])
    plan['boulder']['ground_z'] = zat(plan['boulder']['x'], plan['boulder']['y'])
    plan['camp']['z'] = zat(plan['camp']['cx'], plan['camp']['cy'])
    plan['checks'] = [[x, y, zat(x, y)] for x, y in ((0, 0), (-3, -1.5), (10, 5), (-20, -23), (1.6, 13.0), (25, -25))]
    plan['mesh'] = dict(nx=int(nx), ny=int(ny), tris=int((nx - 1) * (ny - 1) * 2), z=[float(Z.min()), float(Z.max())],
                        obj_mb=round(os.path.getsize(obj) / 1e6, 1), sec=round(time.time() - t0, 1))
    json.dump(plan, open(OUT_DIR + '/great_forest_plan.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print('GF_DONE', json.dumps(plan['mesh']), json.dumps(plan['checks']))


build()

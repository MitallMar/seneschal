"""Риг морской звезды: диск + пять цепочек по четыре кости, веса по длине луча.

Запуск: blender -b star.blend --python rig.py [-- export]
Веса считаются аналитически по u (расстоянию вдоль луча), а не автоскелетом:
форма известна, поэтому и веса точные.
"""
import bpy, sys, math
from math import radians, cos, sin
import numpy as np
from pathlib import Path

ROOT = Path(r'C:\Polyana\Blender')
DO_EXPORT = 'export' in sys.argv
SEC = 2 * math.pi / 5

# узлы костей по длине луча и высота осевой линии в них
SEG = [(0.0, 19.0), (19.0, 38.0), (38.0, 57.0), (57.0, 76.0)]
ZK = [0.0, 18.0, 26.0, 42.0, 58.0, 65.0, 75.0]
ZZ = [7.65, 7.80, 7.10, 6.05, 5.90, 6.05, 6.40]


def zline(u):
    return float(np.interp(u, ZK, ZZ))


def smooth(a):
    t = min(max(a, 0.0), 1.0)
    return t * t * (3 - 2 * t)


def main():
    ob = bpy.data.objects['Звезда  •  Скульпт']
    # снять модификаторы/родителей, если риг уже был
    ob.modifiers.clear()
    ob.parent = None
    for vg in list(ob.vertex_groups):
        ob.vertex_groups.remove(vg)

    bpy.ops.object.select_all(action='DESELECT')
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)

    # --- арматура ---
    arm_data = bpy.data.armatures.new('Звезда_риг')
    arm = bpy.data.objects.new('Звезда_риг', arm_data)
    col = bpy.data.collections.get('01  •  Звезда') or bpy.context.scene.collection
    col.objects.link(arm)
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='EDIT')
    eb = arm_data.edit_bones
    disc = eb.new('disc')
    disc.head = (0.0, 0.0, 0.004)
    disc.tail = (0.0, 0.0, 0.011)
    for k in range(5):
        phi = SEC * k
        prev = disc
        for i, (u0, u1) in enumerate(SEG):
            b = eb.new(f'a{k + 1}_b{i + 1}')
            b.head = (0.001 * u0 * cos(phi), 0.001 * u0 * sin(phi), 0.001 * zline(u0))
            b.tail = (0.001 * u1 * cos(phi), 0.001 * u1 * sin(phi), 0.001 * zline(u1))
            b.parent = prev
            b.use_connect = i > 0
            prev = b
    bpy.ops.object.mode_set(mode='OBJECT')
    print('BONES', len(arm_data.bones))

    # --- веса по u ---
    V = np.array([v.co[:] for v in ob.data.vertices], dtype='f') * 1000.0   # метры -> мм
    x, y = V[:, 0], V[:, 1]
    th = np.arctan2(y, x)
    k = np.round(th / SEC).astype(int)
    d = th - k * SEC
    r = np.hypot(x, y)
    u = r * np.cos(d)
    k = np.mod(k, 5)

    centers = [9.5, 28.5, 47.5, 66.5]
    w_disc = 1.0 - np.array([smooth((ui - 2.0) / 12.0) for ui in u])
    rest = 1.0 - w_disc
    W = np.zeros((len(V), 4), 'f')
    for i, c in enumerate(centers):
        lo = centers[i - 1] if i > 0 else -1e9
        hi = centers[i + 1] if i < 3 else 1e9
        w = np.ones(len(V), 'f')
        m1 = (u < c)
        m2 = (u >= c)
        w = np.where(m1, (u - lo) / (c - lo), w)
        w = np.where(m2, (hi - u) / (hi - c), w)
        W[:, i] = np.clip(w, 0, 1)

    groups = {}
    groups['disc'] = ob.vertex_groups.new(name='disc')
    for kk in range(1, 6):
        for i in range(1, 5):
            groups[f'a{kk}_b{i}'] = ob.vertex_groups.new(name=f'a{kk}_b{i}')

    # пишем группами по одинаковому весу — иначе 300 тыс. вызовов
    def put(vg, w, mask):
        q = np.round(w[mask] * 64).astype(int)
        idx = np.nonzero(mask)[0]
        for val in np.unique(q):
            if val <= 0:
                continue
            sel = idx[q == val].tolist()
            vg.add(sel, val / 64.0, 'REPLACE')

    put(groups['disc'], w_disc, np.ones(len(V), bool))
    for kk in range(5):
        m = (k == kk)
        for i in range(4):
            put(groups[f'a{kk + 1}_b{i + 1}'], W[:, i] * rest, m)
    print('GROUPS', len(ob.vertex_groups))

    # --- модификатор ---
    ob.parent = arm
    md = ob.modifiers.new('Арматура', 'ARMATURE')
    md.object = arm
    md.use_vertex_groups = True

    # --- поза сброшена: файл сохраняется в покое ---
    bpy.context.view_layer.objects.active = arm
    bpy.ops.object.mode_set(mode='POSE')
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.ops.object.mode_set(mode='OBJECT')

    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / 'star_rig.blend'), compress=True)
    print('SAVED', ROOT / 'star_rig.blend')

    if DO_EXPORT:
        bpy.ops.object.select_all(action='DESELECT')
        ob.select_set(True)
        arm.select_set(True)
        bpy.context.view_layer.objects.active = arm
        bpy.ops.export_scene.fbx(
            filepath=str(ROOT / 'star' / 'outputs' / 'SM_Star_Rigged.fbx'),
            use_selection=True, object_types={'ARMATURE', 'MESH'},
            mesh_smooth_type='FACE', add_leaf_bones=False,
            bake_anim=True, path_mode='COPY')
        print('EXPORTED')


main()



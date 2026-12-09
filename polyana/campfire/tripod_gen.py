# Полянка — тренога над костром: три жерди, обвязка верёвкой у вершины, цепь с крюком (08.12.2026).
# Запуск: blender -b --factory-startup --python tripod_gen.py
# Выход: C:\Polyana\Export\Campfire\SM_Tripod.obj (+ .mtl), три материала: Wood, Rope, Iron.
# 09.12.2026: ещё части для физики — SM_TripodFrame (без цепи, с кольцом), SM_ChainSeg (4 звена), SM_ChainSegHook (4 звена + крюк);
# у отрезков начало координат в точке подвеса. Сборка и шарниры — unreal-scripts/pot_rig.py.
# Метры в Blender → OBJ ×100 (см). Импорт OBJ в Unreal зеркалит X — пишем X = −X и обратный обход граней.
import bpy, bmesh, math, os, random
from mathutils import Vector, Matrix

OUT = r'C:\Polyana\Export\Campfire'
APEX = Vector((0.0, 0.0, 1.55))      # точка связки жердей
LEG_R = 0.78                         # радиус опор на земле
HOOK_Z = 0.62                        # низ крюка над землёй (котелок ~0.45–0.55 над углями)
rnd = random.Random(7)


def pole(bm, a, b, r0, r1, seg=14, rings=26, wob=0.012, mat=0):
    """Жердь: конус с лёгким изгибом и неровностью; UV: u — вокруг (0..1·окружность в м), v — вдоль (м)."""
    axis = (b - a); L = axis.length; d = axis.normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    s1 = d.cross(up).normalized(); s2 = d.cross(s1).normalized()
    bend = s1 * rnd.uniform(-0.03, 0.03) + s2 * rnd.uniform(-0.03, 0.03)
    uvl = bm.loops.layers.uv.verify()
    ringv = []
    for i in range(rings + 1):
        t = i / rings
        c = a + axis * t + bend * math.sin(math.pi * t) + s1 * wob * math.sin(t * 17.0 + 1.3) + s2 * wob * math.sin(t * 11.0)
        r = r0 + (r1 - r0) * t
        ring = []
        for j in range(seg):
            ang = 2 * math.pi * j / seg
            rr = r * (1 + 0.06 * math.sin(ang * 3 + t * 9) + 0.04 * rnd.uniform(-1, 1))
            ring.append(bm.verts.new(c + (s1 * math.cos(ang) + s2 * math.sin(ang)) * rr))
        ringv.append((ring, t * L))
    circ = 2 * math.pi * (r0 + r1) / 2
    for i in range(rings):
        (ra, va), (rb, vb) = ringv[i], ringv[i + 1]
        for j in range(seg):
            j2 = (j + 1) % seg
            f = bm.faces.new((ra[j], ra[j2], rb[j2], rb[j]))
            f.material_index = mat; f.smooth = True
            us = [j / seg * circ, (j + 1) / seg * circ, (j + 1) / seg * circ, j / seg * circ]
            vs = [va, va, vb, vb]
            for lp, u, v in zip(f.loops, us, vs):
                lp[uvl].uv = (u, v)
    for ring, _ in (ringv[0], ringv[-1]):           # торцы
        f = bm.faces.new(ring if ring is ringv[-1][0] else list(reversed(ring)))
        f.material_index = mat


def torus(bm, center, normal, R, r, seg=24, sides=8, mat=1, stretch=1.0):
    n = normal.normalized()
    up = Vector((0, 0, 1)) if abs(n.z) < 0.95 else Vector((1, 0, 0))
    a = n.cross(up).normalized(); b = n.cross(a).normalized()
    uvl = bm.loops.layers.uv.verify()
    grid = []
    for i in range(seg):
        u = 2 * math.pi * i / seg
        cdir = a * math.cos(u) + b * math.sin(u) * stretch
        c = center + cdir * R
        cd = cdir.normalized()
        row = []
        for j in range(sides):
            v = 2 * math.pi * j / sides
            row.append(bm.verts.new(c + (cd * math.cos(v) + n * math.sin(v)) * r))
        grid.append(row)
    for i in range(seg):
        for j in range(sides):
            f = bm.faces.new((grid[i][j], grid[(i + 1) % seg][j], grid[(i + 1) % seg][(j + 1) % sides], grid[i][(j + 1) % sides]))
            f.material_index = mat; f.smooth = True
            for lp, (uu, vv) in zip(f.loops, ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1))):
                lp[uvl].uv = (uu / seg * 2 * math.pi * R / 0.05, vv / sides)


def frame(bm, chain=True):
    """Жерди и обвязка; chain=True — старая цепь с крюком одним мешем (SM_Tripod)."""
    global rnd
    rnd = random.Random(7)
    for k in range(3):
        ang = math.radians(90 + 120 * k + rnd.uniform(-8, 8))
        foot = Vector((LEG_R * math.cos(ang), LEG_R * math.sin(ang), -0.06))    # чуть вбиты в землю
        d = (APEX - foot).normalized()
        top = APEX + d * rnd.uniform(0.18, 0.26)                                  # концы торчат над связкой
        off = Vector((math.cos(ang + 1.6), math.sin(ang + 1.6), 0)) * 0.018      # жерди не в одной точке
        pole(bm, foot, top + off, rnd.uniform(0.026, 0.032), rnd.uniform(0.018, 0.022), mat=0)
    # обвязка: витки верёвки вокруг связки в разных плоскостях
    for k in range(9):
        n = Vector((math.cos(k * 0.7), math.sin(k * 0.7), 0.6 + 0.15 * math.sin(k))).normalized()
        torus(bm, APEX + Vector((0, 0, -0.03 + 0.012 * k)), n, 0.045 + 0.004 * (k % 3), 0.0045, mat=1, stretch=1.25)
    if not chain:
        return
    # цепь от связки вниз: звенья по 4 см, через одно повёрнуты на 90°
    z = APEX.z - 0.06; i = 0
    while z > HOOK_Z + 0.08:
        n = Vector((1, 0, 0)) if i % 2 == 0 else Vector((0, 1, 0))
        torus(bm, Vector((0, 0, z)), n, 0.016, 0.0032, seg=16, sides=6, mat=2, stretch=1.6)
        z -= 0.038; i += 1
    hook(bm, z + 0.038, 0.0)


def hook(bm, zl, oz):
    """Крюк: дуга-полукольцо под звеном с центром zl; oz — сдвиг начала координат меша."""
    z = zl - 0.038
    pts = [Vector((0.0, 0.0, z + 0.02 - oz))] + [Vector((0.03 * math.sin(t), 0.0, z - 0.03 + 0.03 * math.cos(t) - oz))
                                                  for t in [k * math.pi / 8 for k in range(0, 13)]]
    for p, q in zip(pts[:-1], pts[1:]):
        pole(bm, p, q, 0.0045, 0.0045, seg=6, rings=1, wob=0.0, mat=2)


# Цепь для физики (09.12.2026): 20 звеньев, отрезки по CH_K звеньев на шарнирах.
# Первое звено висит в кольце под обвязкой; низ крюка там же, где у SM_Tripod (0,632 м до оси проволоки).
CH_STEP, CH_N, CH_K = 0.038, 20, 4
CH_TOP = APEX.z - 0.098                  # центр первого звена
JOINT_UP = 0.019                         # шарнир — середина между центрами соседних звеньев


def link_z(i):
    return CH_TOP - CH_STEP * i


def seg_origin(s):
    """Начало координат отрезка s (м) — точка подвеса над его первым звеном."""
    return link_z(s * CH_K) + JOINT_UP


def chain_links(bm, i0, i1, oz):
    for i in range(i0, i1):
        n = Vector((1, 0, 0)) if i % 2 == 0 else Vector((0, 1, 0))
        torus(bm, Vector((0, 0, link_z(i) - oz)), n, 0.016, 0.0032, seg=16, sides=6, mat=2, stretch=1.6)


def export(name, bm, mats):
    bpy.ops.wm.read_homefile(use_empty=True)
    me = bpy.data.meshes.new(name)
    if len(mats) == 1:                   # отрезки цепи: один слот Iron (иначе индекс 2 без материала)
        for f in bm.faces:
            f.material_index = 0
    bm.to_mesh(me); bm.free()
    for nm in mats:
        me.materials.append(bpy.data.materials.new(nm))
    # зеркало X под импорт Unreal
    for v in me.vertices:
        v.co.x = -v.co.x
    me.flip_normals()
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    os.makedirs(OUT, exist_ok=True)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    path = os.path.join(OUT, name + '.obj')
    bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, global_scale=100.0,
                          forward_axis='NEGATIVE_Y', up_axis='Z', export_normals=True, export_uv=True,
                          export_materials=True, export_triangulated_mesh=True, export_object_groups=False)
    print('TRIPOD_DONE', name, len(me.vertices), 'verts', len(me.polygons), 'faces', path)


def build():
    """SM_Tripod (цепь и крюк одним мешем) и части для физики: SM_TripodFrame, SM_ChainSeg, SM_ChainSegHook."""
    bm = bmesh.new(); frame(bm, chain=True)
    export('SM_Tripod', bm, ('Wood', 'Rope', 'Iron'))
    # рама без цепи + кольцо под обвязкой, на котором висит первое звено (плоскость YZ, поперёк звена)
    bm = bmesh.new(); frame(bm, chain=False)
    ring_c = CH_TOP + 0.0256 - 0.0064 + 0.02
    torus(bm, Vector((0, 0, ring_c)), Vector((0, 1, 0)), 0.02, 0.0034, seg=20, sides=6, mat=2)
    export('SM_TripodFrame', bm, ('Wood', 'Rope', 'Iron'))
    # отрезок цепи: начало координат в точке подвеса
    bm = bmesh.new(); chain_links(bm, 0, CH_K, seg_origin(0))
    export('SM_ChainSeg', bm, ('Iron',))
    last = CH_N // CH_K - 1
    bm = bmesh.new(); chain_links(bm, last * CH_K, CH_N, seg_origin(last)); hook(bm, link_z(CH_N - 1), seg_origin(last))
    export('SM_ChainSegHook', bm, ('Iron',))
    print('CHAIN', 'segments', CH_N // CH_K, 'origins_m', [round(seg_origin(s), 4) for s in range(CH_N // CH_K)],
          'hook_inner_m', round(link_z(CH_N - 1) - 0.038 - 0.06 + 0.0045, 4), 'ring_c', round(ring_c, 4))


if __name__ == '__main__' or os.environ.get('TRIPOD_RUN', '1') == '1':
    build()

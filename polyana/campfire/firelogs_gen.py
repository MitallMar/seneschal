# Полянка — поленья костра «шалашом» (08.12.2026): видимые дрова и одновременно источник огня для Niagara Fluids.
# Запуск: blender -b --factory-startup --python firelogs_gen.py  → C:\Polyana\Export\Campfire\SM_FireLogs.obj
import bpy, bmesh, math, os, random
from mathutils import Vector

OUT = r'C:\Polyana\Export\Campfire'
rnd = random.Random(11)


def log(bm, a, b, r, seg=12, rings=10):
    axis = b - a; L = axis.length; d = axis.normalized()
    up = Vector((0, 0, 1)) if abs(d.z) < 0.95 else Vector((1, 0, 0))
    s1 = d.cross(up).normalized(); s2 = d.cross(s1).normalized()
    uvl = bm.loops.layers.uv.verify()
    rings_v = []
    for i in range(rings + 1):
        t = i / rings
        c = a + axis * t
        rr = r * (1 - 0.15 * t) * (0.6 + 0.4 * min(1, t * 6)) if i < rings else r * 0.5   # обуглённый тонкий низ
        ring = [bm.verts.new(c + (s1 * math.cos(2 * math.pi * j / seg) + s2 * math.sin(2 * math.pi * j / seg)) * rr * (1 + 0.08 * rnd.uniform(-1, 1)))
                for j in range(seg)]
        rings_v.append((ring, t * L))
    circ = 2 * math.pi * r
    for i in range(rings):
        (ra, va), (rb, vb) = rings_v[i], rings_v[i + 1]
        for j in range(seg):
            j2 = (j + 1) % seg
            f = bm.faces.new((ra[j], ra[j2], rb[j2], rb[j])); f.smooth = True
            for lp, u, v in zip(f.loops, (j / seg * circ, (j + 1) / seg * circ, (j + 1) / seg * circ, j / seg * circ), (va, va, vb, vb)):
                lp[uvl].uv = (u, v)
    bm.faces.new(list(reversed(rings_v[0][0]))); bm.faces.new(rings_v[-1][0])


def build():
    bpy.ops.wm.read_homefile(use_empty=True)
    bm = bmesh.new()
    n = 6
    for k in range(n):
        ang = 2 * math.pi * k / n + rnd.uniform(-0.2, 0.2)
        rb = rnd.uniform(0.2, 0.26)
        base = Vector((rb * math.cos(ang), rb * math.sin(ang), 0.02))
        top = Vector((0.03 * math.cos(ang + 2), 0.03 * math.sin(ang + 2), rnd.uniform(0.26, 0.34)))
        log(bm, base, top, rnd.uniform(0.03, 0.045))
    for k in range(3):                                   # угли-поленья на земле
        ang = rnd.uniform(0, 2 * math.pi)
        a = Vector((0.12 * math.cos(ang), 0.12 * math.sin(ang), 0.025)); b = a + Vector((math.cos(ang + 1.5), math.sin(ang + 1.5), 0)) * 0.22
        log(bm, a, b, 0.025, rings=4)
    me = bpy.data.meshes.new('SM_FireLogs'); bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials.new('BurntWood'))
    for v in me.vertices:                                # зеркало X под импорт Unreal
        v.co.x = -v.co.x
    me.flip_normals()
    ob = bpy.data.objects.new('SM_FireLogs', me); bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'SM_FireLogs.obj')
    bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, global_scale=100.0, forward_axis='NEGATIVE_Y', up_axis='Z',
                          export_normals=True, export_uv=True, export_materials=True, export_triangulated_mesh=True, export_object_groups=False)
    print('LOGS_DONE', len(me.vertices), path)


build()

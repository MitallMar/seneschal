# Полянка — угли под костром (08.12.2026): ~60 неровных комков 1,5–5 см в круге R 24 см, гуще к центру.
# Запуск: blender -b --factory-startup --python coals_gen.py  → C:\Polyana\Export\Campfire\SM_Coals.obj
import bpy, bmesh, math, os, random
from mathutils import Vector, noise

OUT = r'C:\Polyana\Export\Campfire'
rnd = random.Random(7)


def lump(bm, c, r):
    m = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=r)
    seed = rnd.uniform(0, 100)
    sx, sy, sz = rnd.uniform(0.8, 1.3), rnd.uniform(0.8, 1.3), rnd.uniform(0.45, 0.7)
    for v in m['verts']:
        p = v.co.copy()
        d = 1 + 0.28 * noise.noise(p * (3.0 / r) + Vector((seed, 0, 0)))
        v.co = Vector((p.x * sx * d, p.y * sy * d, p.z * sz * d)) + c


def build():
    bpy.ops.wm.read_homefile(use_empty=True)
    bm = bmesh.new()
    n = 0
    while n < 60:
        a = rnd.uniform(0, 2 * math.pi)
        rr = 0.24 * math.sqrt(rnd.random()) ** 1.3
        r = rnd.uniform(0.015, 0.05) * (1.0 - 0.4 * rr / 0.24)
        c = Vector((rr * math.cos(a), rr * math.sin(a), r * 0.25))
        lump(bm, c, r); n += 1
    uvl = bm.loops.layers.uv.verify()
    for f in bm.faces:
        f.smooth = True
        for lp in f.loops:
            lp[uvl].uv = (lp.vert.co.x * 4, lp.vert.co.y * 4)
    me = bpy.data.meshes.new('SM_Coals'); bm.to_mesh(me); bm.free()
    me.materials.append(bpy.data.materials.new('Coals'))
    for v in me.vertices:                                # зеркало X под импорт Unreal
        v.co.x = -v.co.x
    me.flip_normals()
    ob = bpy.data.objects.new('SM_Coals', me); bpy.context.scene.collection.objects.link(ob)
    for o in bpy.context.scene.objects:
        o.select_set(o == ob)
    bpy.context.view_layer.objects.active = ob
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, 'SM_Coals.obj')
    bpy.ops.wm.obj_export(filepath=path, export_selected_objects=True, global_scale=100.0, forward_axis='NEGATIVE_Y', up_axis='Z',
                          export_normals=True, export_uv=True, export_materials=True, export_triangulated_mesh=True, export_object_groups=False)
    print('COALS_DONE', len(me.vertices), path)


build()

# Каркас палатки v2: шест художника + новые колья и оттяжки (крепление на колу выше, оттяжка видна над землёй).
# python3 -I frame_v2.py -- <SM_Tent2_Frame.fbx (старый)> <SM_Tent2_Sim.fbx> <выход.fbx>
import sys, math, bpy, bmesh
import numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
SRC_FRAME, SRC_SIM, OUT = a
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC_FRAME)
fr = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
co = np.array([fr.matrix_world @ v.co for v in fr.data.vertices])
pole_ids = list(range(0, 20))                     # часть 0 — шест (Timber)
pole = co[pole_ids]
pole_faces = [tuple(p.vertices) for p in fr.data.polygons if all(v < 20 for v in p.vertices)]
pole_uv = {}
for p in fr.data.polygons:
    if all(v < 20 for v in p.vertices):
        for li, v in zip(p.loop_indices, p.vertices):
            pole_uv[(p.index, v)] = tuple(fr.data.uv_layers[0].data[li].uv)
pole_loops = [[pole_uv[(p.index, v)] for v in p.vertices] for p in fr.data.polygons if all(v < 20 for v in p.vertices)]

bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(filepath=SRC_SIM)
sim = [o for o in bpy.context.scene.objects if o.type == 'MESH'][0]
sco = np.array([sim.matrix_world @ v.co for v in sim.data.vertices])
tips = []
for sx in (-1, 1):
    for sy in (-1, 1):
        q = sco[(np.sign(sco[:, 0]) == sx) & (np.sign(sco[:, 1]) == sy) & (sco[:, 2] < 0.1)]
        tips.append(q[np.argmax(np.abs(q[:, 0]) + np.abs(q[:, 1]))])
tips = np.array(tips)

V, F, UV, MAT = [], [], [], []
def add_face(idx, uvs, m):
    F.append(idx); UV.append(uvs); MAT.append(m)

def tube(pts, rad, seg, m, vscale, cap_end=False):
    """Трубка по ломаной pts (N×3), радиус rad (скаляр или массив N)."""
    pts = np.asarray(pts, float); n = len(pts)
    rad = np.broadcast_to(np.asarray(rad, float), (n,))
    base = len(V); rings = []
    up = np.array([0, 0, 1.0]); L = 0.0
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
    if cap_end:   # торец сверху
        c = len(V); V.append(pts[-1]); r = rings[-1]
        for k in range(seg):
            add_face([r[k][0], r[k + 1][0], c], [(0.5 + 0.5 * math.cos(2 * math.pi * k / seg), 0.5 + 0.5 * math.sin(2 * math.pi * k / seg)),
                                                (0.5 + 0.5 * math.cos(2 * math.pi * (k + 1) / seg), 0.5 + 0.5 * math.sin(2 * math.pi * (k + 1) / seg)), (0.5, 0.5)], m)

# шест художника как есть
pv0 = len(V)
for p in pole: V.append(p)
for f, uvs in zip(pole_faces, pole_loops):
    add_face([pv0 + v for v in f], uvs, 0)

report = []
STAKE_OUT = 0.42       # кол дальше от угла по диагонали, м
STAKE_LEN, STAKE_ABOVE = 0.30, 0.15   # длина кола и сколько торчит над землёй
LEAN = math.radians(18)               # наклон кола наружу (от палатки)
for tip in tips:
    d = np.array([tip[0], tip[1], 0.0]); d /= np.linalg.norm(d)
    base = np.array([tip[0], tip[1], 0.0]) + d * STAKE_OUT
    axis = np.array([d[0] * math.sin(LEAN), d[1] * math.sin(LEAN), math.cos(LEAN)])
    bottom = base - axis * (STAKE_LEN - STAKE_ABOVE)
    top = base + axis * STAKE_ABOVE
    n = 7
    pts = [bottom + (top - bottom) * i / (n - 1) for i in range(n)]
    rad = [0.006, 0.011, 0.015, 0.016, 0.016, 0.016, 0.015]           # заострён снизу
    tube(pts, rad, 12, 0, 0.35, cap_end=True)
    # оттяжка: от петли у угла (4 см над землёй, чуть наружу) к зарубке под верхом кола, с лёгким провисом
    # петля на ребре угла на ~14 см над землёй (по словам пользователя: не из самого угла, ткань чуть провиснет)
    apex = np.array([0.0, 0.0, 1.65]); hz = 0.14
    a0 = tip + (apex - tip) * ((hz - tip[2]) / (apex[2] - tip[2])) + d * 0.012
    notch = top - axis * 0.04 - d * 0.012
    m = 16; rope = []
    for i in range(m + 1):
        s = i / m; p = a0 + (notch - a0) * s; p[2] -= 0.015 * math.sin(math.pi * s); rope.append(p)
    # петля на кол: короткое кольцо вокруг зарубки
    tube(rope, 0.0045, 8, 1, 0.08)
    ring = [notch + 0.019 * np.array([math.cos(t) * d[0] - math.sin(t) * d[1], math.cos(t) * d[1] + math.sin(t) * d[0], 0]) for t in np.linspace(0, 2 * math.pi, 17)]
    tube(ring, 0.0045, 8, 1, 0.08)
    report.append({'tip_cm': [round(v * 100, 1) for v in tip], 'stake_top_cm': [round(v * 100, 1) for v in top],
                   'rope_len_cm': round(float(np.linalg.norm(notch - a0) * 100), 1), 'rope_rise_cm': round(float((notch[2] - a0[2]) * 100), 1)})

me = bpy.data.meshes.new('SM_Tent2_Frame')
me.from_pydata([tuple(v) for v in V], [], F)
uvl = me.uv_layers.new(name='UVMap')
for poly, uvs in zip(me.polygons, UV):
    for li, uv in zip(poly.loop_indices, uvs): uvl.data[li].uv = uv
for nm in ('Tent2_Timber', 'Tent2_Hemp'): me.materials.append(bpy.data.materials.new(nm))
me.polygons.foreach_set('material_index', MAT)
for p in me.polygons: p.use_smooth = True
ob = bpy.data.objects.new('SM_Tent2_Frame', me); bpy.context.scene.collection.objects.link(ob)
bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active = ob
bpy.ops.export_scene.fbx(filepath=OUT, use_selection=True, object_types={'MESH'}, mesh_smooth_type='FACE', add_leaf_bones=False, bake_anim=False)
print('REPORT', report, 'verts', len(V), 'faces', len(F))

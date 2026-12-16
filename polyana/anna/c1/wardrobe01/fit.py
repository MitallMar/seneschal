from pathlib import Path

w = Path(__file__).parent
fitting = True
exec((w / "compare.py").read_text(encoding="utf-8-sig"))
from mathutils.bvhtree import BVHTree
from mathutils.geometry import barycentric_transform
import sys

pilot = "pilot" in sys.argv
third = "third" in sys.argv
second = "second" in sys.argv or third
tag = "Belt" if pilot else "OutfitC" if third else "OutfitB" if second else "Outfit"
X, _ = transform(True)
keep = []
for n, i, p, q, k in sizes:
    if (
        85 <= p[2] and q[2] < 106 and (not pilot or i not in [4572, 5430, 4872, 5110])
    ) or (
        not pilot
        and (
            q[2] < 38
            or i in [3021, 1379]
            or (p[2] < 85 and p[0] > 0 and q[0] < 26)
            or (p[2] > 106 and q[2] < 126)
        )
    ):
        keep.append(i)
print("keep", keep)
# Piecewise ease relative to donor sections, in cm.
x, y, z = P.T


def interp(xp, yp):
    return np.interp(z, xp, yp)


h = [82, 88, 94, 99, 103, 109, 115, 121, 126, 131, 136]
torso = np.array(
    [
        (x + 0.14)
        * interp(h, [1.34, 1.38, 1.49, 1.57, 1.54, 1.41, 1.28, 1.27, 1.34, 1.34, 1.34]),
        y
        * interp(h, [1.21, 1.26, 1.42, 1.55, 1.52, 1.45, 1.35, 1.41, 1.48, 1.43, 1.30])
        + interp(h, [-1.9, -1.6, -2.1, -2.9, -2.6, -2.7, -2.5, -1.5, -1, -1, -1.3]),
        interp(h, [84, 92, 99, 105, 110, 117, 125, 133, 139, 145, 151]),
    ]
).T
arm = np.clip(
    (abs(x) - interp([85, 100, 111, 118, 126, 131, 136], [21, 17, 13, 11, 9, 10, 10]))
    / 5,
    0,
    1,
)
a = (ids == 3021) & (arm > 0.01)
top = (z > 85) & (ids != 1379) | (ids == 3021)
X[top] = (arm[:, None] * X + (1 - arm[:, None]) * torso)[top]
low = ~top
X[low, 0] += (
    np.sign(x[low])
    * np.interp(z[low], [0, 30, 50, 73, 83, 94], [0, 0, 0.2, 0.6, 1.1, 1])
    * np.clip(abs(x[low]) / 7, 0, 1)
)
X[low, 1] = (X[low, 1] + 2) * interp([0, 44, 65, 84, 96], [1, 1, 1.03, 1.16, 1.21])[
    low
] - 2
boots = z < 38
X[boots, 2] -= X[boots, 2].min() * np.clip((30 - z[boots]) / 20, 0, 1)
X[boots, 2] -= 2.3 * np.clip((30 - z[boots]) / 20, 0, 1)
X[low, 1] -= interp([0, 24, 52, 68, 80, 93], [0.8, 0.5, 1.0, 1.9, 0.8, 0])[low]
X[low, 0] -= (
    np.sign(x[low])
    * interp([0, 32, 55, 72, 81, 92], [0.35, 0.8, 0.65, 0.95, 0.8, 0])[low]
    * np.clip(abs(x[low]) / 7, 0, 1)
)
X[a, 0] += (
    np.sign(x[a]) * arm[a] * interp([85, 104, 116, 125, 133], [0, 2, 1.6, 1.5, 0])[a]
)
X[a, 2] += arm[a] * interp([85, 105, 115, 125, 134], [0, 1.4, 1.8, 2.1, 0])[a]
print("boot", X[boots].min(0), X[boots].max(0))
bvh = BVHTree.FromPolygons(B.tolist(), G.tolist(), all_triangles=True)
mask = np.isin(ids, keep)
ff = np.array(
    [t.vertices[:] for t in face.data.loop_triangles if t.material_index == 0]
)
if not len(ff):
    face.data.calc_loop_triangles()
    ff = np.array(
        [t.vertices[:] for t in face.data.loop_triangles if t.material_index == 0]
    )
fbvh = BVHTree.FromPolygons(H.tolist(), ff.tolist(), all_triangles=True)
from mathutils.kdtree import KDTree

legs = {
    s: BVHTree.FromPolygons(
        B.tolist(), G[(s * B[G, 0].mean(1) > 0)].tolist(), all_triangles=True
    )
    for s in [-1, 1]
}
leg = low & (z < 73)
X[boots, 0] -= np.sign(x[boots]) * np.clip((-y[boots] - 4) / 9, 0, 1) * 1.1
X[boots, 1] -= 0.9 * np.clip((-y[boots] - 2) / 10, 0, 1)
X[boots, 0] += np.clip((15 - z[boots]) / 7, 0, 1) * 0.52
X[a, 2] += arm[a] * interp([85, 100, 110, 125], [0, 2.1, 1.1, 0])[a]
books = [16825, 16690, 16688, 17189, 17335, 16889, 16775, 17128]
book = np.isin(ids, books)
if second:
    # Keep a single transform across the spine, cover, straps and bookmark.
    X[book] = (P[book] - [15, -6, 77]) * 1.055 + [19.35, -8.7, 76.8]
    # Bring sleeve centre closer to the elbow, using a smooth falloff.
    X[a, 0] += np.sign(x[a]) * arm[a] * np.exp(-(((z[a] - 102) / 11) ** 2)) * 1.6
    X[a, 2] += arm[a] * np.exp(-(((z[a] - 103) / 12) ** 2)) * 1.9
    X[a, 1] -= arm[a] * np.exp(-(((z[a] - 104) / 11) ** 2)) * 1.3


def relax():
    inds = np.where(mask)[0]
    tree = KDTree(len(inds))
    for i in inds:
        tree.insert(X[i], int(i))
    tree.balance()
    adj = [[], [], []]
    for i in inds:
        for p, j, d in tree.find_range(X[i], 3.7):
            if x[i] * x[j] < 0 and z[i] < 75:
                continue
            adj[0].append(i)
            adj[1].append(j)
            adj[2].append(np.exp(-0.32 * d * d))
    ii, jj, f = map(np.array, adj)
    tot = np.bincount(ii, f, minlength=len(X)).clip(1)
    for it in range(10):
        shifts = np.zeros_like(X)
        for i in inds:
            p, n, j, d = (
                fbvh
                if X[i, 2] > 140 and abs(X[i, 0]) < 11
                else legs[np.sign(x[i])]
                if leg[i]
                else bvh
            ).find_nearest(X[i])
            if (Vector(X[i]) - p).dot(n) < 0:
                d = -d
            margin = (0.78 if z[i] < 75 else 0.6) if not pilot else 1.1
            if d < margin:
                shifts[i] = np.array(n) * min(margin - d, 2)
        sm = np.array(
            [np.bincount(ii, f * col[jj], minlength=len(X)) / tot for col in shifts.T]
        ).T
        print(it, np.sum(np.linalg.norm(shifts, axis=1) > 0.55))
        X[:] += sm * 0.85 + shifts * 0.22


relax()
if second:
    X[book] = (P[book] - [15, -6, 77]) * 1.055 + [19.35, -8.7, 76.8]
    inner = (ids == 1379) & (z < 70)
    X[inner, 0] -= (
        0.75
        * np.sign(X[inner, 0])
        * np.clip((7 - abs(X[inner, 0])) / 4, 0, 1)
        * np.clip((69 - z[inner]) / 4, 0, 1)
    )
if third:
    # Extend the upper trousers into the jacket, keep the same UVs.
    t = ids == 1379
    f = np.clip((z - 70) / 15, 0, 1)
    X[t, 2] += f[t] * 2.7
    X[t, 1] += (np.sign(X[:, 1] + 2) * f * np.clip((95 - z) / 9, 0, 1) * 1.32)[t]
    X[t, 0] += (np.sign(X[:, 0]) * f * np.clip((94 - z) / 12, 0, 1) * 0.52)[t]
source = ids[mask]
bm.verts.ensure_lookup_table()
for v in bm.verts:
    v.co = X[v.index].tolist()
bmesh.ops.delete(
    bm, geom=[v for v in bm.verts if ids[v.index] not in keep], context="VERTS"
)
bm.to_mesh(m)
bm.free()
m.update()
o.name = tag
while len(m.uv_layers) > 1:
    m.uv_layers.remove(m.uv_layers[0])
m.uv_layers[0].name = "UVMap"
while len(m.materials) > 1:
    m.materials.pop(index=1)
m.materials[0].name = "Travel"
print("faces", len(m.polygons), "points", len(m.vertices))
for a in m.polygons:
    a.use_smooth = True


def show(suffix):
    for view, angle in [("F", 0), ("R", math.pi), ("S", 1.57), ("A", 0.68)]:
        cam(
            sc,
            tag + suffix + view,
            0,
            103 if pilot else 88,
            68 if pilot else 190,
            810,
            810 if pilot else 1320,
            angle,
        )


if True:
    show("Test")
if "test" not in sys.argv:
    o.vertex_groups.clear()
    for nd in m.materials[0].node_tree.nodes:
        if nd.type == "UVMAP":
            nd.uv_map = "UVMap"
    for k in body.vertex_groups:
        o.vertex_groups.new(name=k.name)
    if second:
        assert "thigh_l" in rig.data.bones
        o.vertex_groups.new(name="thigh_l")
    from collections import defaultdict
    from mathutils import Matrix

    weights = []
    for v in m.vertices:
        p, n, i, dist = bvh.find_nearest(v.co)
        tri = [body.data.vertices[j] for j in G[i]]
        bary = barycentric_transform(p, *[t.co for t in tri], *Matrix.Identity(3))
        wt = defaultdict(float)
        for t, f in zip(tri, bary):
            for g in t.groups:
                wt[g.group] += g.weight * max(f, 0)
        weights.append(wt)
    edges = [[] for v in m.vertices]
    for e in m.edges:
        i, j = e.vertices
        edges[i].append(j)
        edges[j].append(i)
    for _ in range(4):
        new = []
        for i, adj in enumerate(edges):
            wt = defaultdict(float)
            for j in [i] + adj:
                for k, f in weights[j].items():
                    wt[k] += f * (0.5 if i == j else 0.5 / len(adj))
            new.append(wt)
        weights = new
    if third:
        for group in [
            [3615, 3444, 3795, 4263],
            [10410, 10342, 10637, 11337],
            [5513, 19449, 5781, 5715, 5505, 19846],
        ]:
            sub = np.where(np.isin(source, group))[0]
            wt = defaultdict(float)
            for i in sub:
                for k, f in weights[i].items():
                    wt[k] += f / len(sub)
            for i in sub:
                weights[i] = wt
    for i, wt in enumerate(weights):
        if second and source[i] in books:
            wt = {o.vertex_groups["thigh_l"].index: 1}
        top = sorted([(f, k) for k, f in wt.items() if f > 0.001], reverse=True)[:8]
        assert top
        for f, k in top:
            o.vertex_groups[k].add([i], f / sum(a for a, _ in top), "REPLACE")
    o.modifiers.new("Body", "ARMATURE").object = rig
    rig.parent = None
    o.parent = rig
    b.ops.object.select_all(action="DESELECT")
    rig.hide_set(False)
    rig.select_set(True)
    o.select_set(True)
    b.context.view_layer.objects.active = rig
    b.context.view_layer.update()
    b.ops.export_scene.fbx(
        filepath=str(w / (tag + ".fbx")),
        use_selection=True,
        object_types={"ARMATURE", "MESH"},
        add_leaf_bones=False,
        bake_anim=False,
        mesh_smooth_type="FACE",
        axis_forward="-Z",
        axis_up="Y",
        use_mesh_modifiers=False,
    )
    rig.hide_set(True)
    display()
    np.save(w / (tag + ".npy"), np.array([v.co[:] for v in m.vertices]))
    if second:
        exec((w / "split.py").read_text(encoding="utf-8-sig"))
    b.ops.wm.save_as_mainfile(filepath=str(w / (tag + ".blend")), compress=True)

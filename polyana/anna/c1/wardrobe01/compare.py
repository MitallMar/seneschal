from pathlib import Path

w = Path(__file__).parent
exec((w / "read.py").read_text(encoding="utf-8-sig"))
import bmesh, json, math
from mathutils import Vector

justcam = True
exec((w / "preview.py").read_text(encoding="utf-8-sig"))
sc.unit_settings.system = "METRIC"
sc.unit_settings.length_unit = "CENTIMETERS"
for k in ["AnnaElf", "AnnaChin01B"]:
    face.data.shape_keys.key_blocks[k].value = 1
with b.data.libraries.load(str(w / "anna8k.blend")) as (src, dst):
    dst.objects = ["Anna8K_Body", "Anna8K_Rig"]
o, r = dst.objects
for x in [o, r]:
    sc.collection.objects.link(x)
b.context.view_layer.update()
for m in o.data.materials:
    m.node_tree.nodes.active = next(
        x for x in m.node_tree.nodes if x.type == "TEX_IMAGE"
    )
for ob in [body, face]:
    for m in ob.data.materials:
        m.diffuse_color = (
            (0.21, 0.38, 0.48, 1)
            if "eye" not in m.name.lower()
            else (0.04, 0.09, 0.13, 1)
        )
        if m.use_nodes:
            m.node_tree.nodes.active = None


def joints(rig, scale):
    return {
        k.name: scale * np.array(rig.matrix_world @ k.head_local)
        for k in rig.data.bones
    }


D = joints(r, 100)
M = joints(rig, 1)
M.update({k: v for k, v in joints(head, 1).items() if "FACIAL" in k})
m = o.data
P = np.array([100 * np.array(o.matrix_world @ v.co) for v in m.vertices])
B = np.array([body.matrix_world @ v.co for v in body.data.vertices])
H = np.array([face.matrix_world @ v.co for v in face.data.vertices])
names = [x.name for x in o.vertex_groups]
W = np.zeros((len(P), len(names)))
for v in m.vertices:
    for g in v.groups:
        W[v.index, g.group] = g.weight
print("sums", W.sum(1).min(), W.sum(1).max(), names[:14], P.min(0), P.max(0))
W /= W.sum(1)[:, None]


def rot(d, t):
    return np.array(Vector(d).rotation_difference(Vector(t)).to_matrix())


def transform(fit=False):
    T = {}
    J = D.copy()
    for side in "_l", "_r":
        for chain in [
            ["upperarm", "lowerarm", "hand"],
            ["thigh", "calf", "foot", "ball"],
        ]:
            for i, (a, h) in enumerate(zip(chain, chain[1:])):
                k = a + side
                l = h + side
                d = D[l] - D[k]
                t = M[l] - M[k]
                R = rot(d, t)
                if fit:
                    J[k] = M[k]
                    J[l] = M[l]
                    L = np.linalg.norm(t) / np.linalg.norm(d)
                    width = {
                        "upperarm": 1.08,
                        "lowerarm": 1.06,
                        "thigh": 1.10,
                        "calf": 1.06,
                        "foot": 1.02,
                    }[a]
                    R = R @ (
                        width * np.eye(3) + (L - width) * np.outer(d, d) / np.dot(d, d)
                    )
                else:
                    if a == "foot":
                        R = np.eye(3)
                    J[l] = J[k] + R @ d
                for n in names:
                    if n.endswith(side) and (
                        n.startswith(a + "_")
                        or (
                            a == "lowerarm"
                            and n.split("_")[0]
                            in ["hand", "index", "ring", "middle", "pinky", "thumb"]
                        )
                        or (a == "foot" and n.startswith("ball"))
                    ):
                        T[n] = (J[k], D[k], R)
    Q = np.zeros_like(P)
    for i, n in enumerate(names):
        ix = W[:, i] > 0
        if not ix.any():
            continue
        if n in T:
            dst, src, A = T[n]
            Y = (P[ix] - src) @ A.T + dst
        elif fit:
            x, y, z = P[ix].T
            Y = np.array(
                [
                    (x - 0.20)
                    * np.interp(z, [83, 100, 115, 128], [1.10, 1.10, 1.11, 1.25]),
                    y * 1.12
                    + np.interp(
                        z, [85, 100, 113, 128, 134], [-2, -2.8, -2.6, -1.7, -1.4]
                    ),
                    np.interp(
                        z,
                        [70, 88, 98, 114, 126.3, 136, 161],
                        [68, 89, 101, 121, 136.1, 147, 172],
                    ),
                ]
            ).T
        else:
            Y = P[ix]
        Q[ix] += W[ix, i, None] * Y
    if not fit:
        delta = np.array([D["pelvis"][0], J["foot_l"][1], Q[:, 2].min()])
        J = {k: v - delta for k, v in J.items()}
        Q -= delta
    return Q, J


Q, J = transform()
bm = bmesh.new()
bm.from_mesh(m)
bm.verts.ensure_lookup_table()
todo = set(bm.verts)
ids = np.zeros(len(P), int)
sizes = []
while todo:
    s = [todo.pop()]
    for v in s:
        for e in v.link_edges:
            x = e.other_vert(v)
            if x in todo:
                s.append(x)
                todo.remove(x)
    ix = np.array([v.index for v in s])
    ids[ix] = ix.min()
    sizes.append(
        (
            len(ix),
            int(ix.min()),
            P[ix].min(0).round(2).tolist(),
            P[ix].max(0).round(2).tolist(),
            sum(not e.is_manifold for v in s for e in v.link_edges) // 2,
        )
    )
(w / "islands.json").write_text(json.dumps(sorted(sizes, reverse=True)))
print(
    "islands",
    len(sizes),
    sum(s[-1] == 0 for s in sizes),
    sorted(sizes, reverse=True)[:11],
)
print("eyes", M["FACIAL_L_Eye"], J["foot_l"], Q.max(0))


def tris(m):
    m.calc_loop_triangles()
    return np.array([t.vertices[:] for t in m.loop_triangles])


F = tris(m)
G = tris(body.data)
print("face", H.min(0), H.max(0))
np.savez(w / "data.npz", P=P, Q=Q, B=B, H=H, ids=ids, F=F, G=G, W=W, names=names)
(w / "joints.json").write_text(
    json.dumps([{k: v.tolist() for k, v in j.items()} for j in [D, J, M]])
)
o.modifiers.clear()
o.parent = None
o.matrix_world.identity()
o.matrix_world = __import__("mathutils").Matrix.Identity(4)
m.vertices.foreach_set("co", Q.astype("f").ravel())
m.update()
for x in [rig, r, head]:
    x.hide_set(True)
    x.hide_render = True


def shift(x):
    o.location.x = x
    for obj in [rig, head]:
        obj.location.x = -x
    b.context.view_layer.update()


print("hierarchy", rig.parent, head.parent, body.parent, face.parent)


def display():
    for screen in b.data.screens:
        for area in screen.areas:
            if area.type == "VIEW_3D":
                a = area.spaces.active
                a.overlay.show_overlays = False
                a.shading.type = "SOLID"
                a.shading.color_type = "TEXTURE"
                a.clip_end = 5000
                v = a.region_3d
                v.view_distance = 315
                v.view_location = (0, 0, 85)
                v.view_perspective = "ORTHO"
                v.view_rotation = (
                    __import__("mathutils").Euler((math.pi / 2, 0, 0)).to_quaternion()
                )


if "fitting" not in globals():
    shift(-63)
    display()
    b.ops.wm.save_as_mainfile(filepath=str(w / "Compare.blend"), compress=True)
    for tag, angle in [
        ("front", 0),
        ("back", math.pi),
        ("three", 0.65),
        ("side", math.pi / 2),
    ]:
        for who, s in [("T", 1), ("M", -1)]:
            shift(0)
            o.hide_render = s == -1
            body.hide_render = face.hide_render = s == 1
            cam(sc, who + tag, 0, 88, 190, 850, 1425, angle)

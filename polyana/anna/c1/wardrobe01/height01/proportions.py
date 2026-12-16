from pathlib import Path

w = Path(__file__).parent
import bpy as b, numpy as np, json, math
from mathutils import Matrix

justcam = True
exec((w / "preview.py").read_text(encoding="utf-8-sig"))


def read(path):
    b.ops.wm.open_mainfile(filepath=str(w / path), load_ui=False)
    dg = b.context.evaluated_depsgraph_get()
    return {
        o.name: b.data.meshes.new_from_object(
            o.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg
        )
        for o in b.context.scene.objects
        if o.type == "MESH"
    }


def points(m):
    return np.array([v.co[:] for v in m.vertices])


def measure(m, slot, sole):
    p = points(m)[
        np.unique(
            np.concatenate(
                [t.vertices[:] for t in m.polygons if t.material_index == slot]
            )
        )
    ]
    vals = [
        p[
            (abs(p[:, 0]) < 2.8) & (p[:, 1] < -t) & (p[:, 2] > p[:, 2].max() - 30), 2
        ].min()
        for t in [8, 9, 10, 11, 12]
    ]
    top = p[:, 2].max()
    chin = vals[2]
    return dict(
        crown=top,
        chin=chin,
        height=top - sole,
        length=top - chin,
        units=(top - sole) / (top - chin),
        sweep=vals,
    )


def outline(m, levels, limit=13):
    p = points(m)
    m.calc_loop_triangles()
    t = np.array([f.vertices[:] for f in m.loop_triangles])
    a = p[t].reshape(-1, 3)
    q = p[t[:, [1, 2, 0]]].reshape(-1, 3)
    result = []
    for z in levels:
        mask = (a[:, 2] < z) & (q[:, 2] >= z)
        x = a[mask]
        d = q[mask] - x
        y = x + d * ((z - x[:, 2]) / d[:, 2])[:, None]
        result.append(
            [
                z,
                -y[abs(y[:, 0]) < limit, 1].min(),
                -y[(abs(y[:, 0]) > 4) & (abs(y[:, 0]) < 11), 1].min(),
            ]
        )
    return result


raw = read("Compare.blend")
tri = raw["Anna8K_Body"]
stats = {"Tripo": measure(tri, 1, points(tri)[:, 2].min())}
base = read("OutfitC.blend")
sc = b.context.scene
face = next(k for k in base if "FaceMesh" in k)
body = next(k for k in base if "BodyMesh" in k)
sole = points(base[body])[:, 2].min()
pivot = measure(base[face], 0, sole)["chin"]
for obj in list(sc.objects):
    b.data.objects.remove(obj, do_unlink=True)
out = {}
for i, (label, leg, shrink, bust) in enumerate(
    [
        ("A", 0, 0, 0),
        ("B", 0, 0.09, 0),
        ("C", 8, 0, 0),
        ("D", 8, 0.09, 0),
        ("E", 8, 0.09, 1.8),
    ]
):
    coll = b.data.collections.new(label)
    sc.collection.children.link(coll)
    group = {}
    for key, m in base.items():
        p = points(m)
        x, y, z = p.T.copy()
        p[:, 2] += leg * np.clip((z - 12) / 67, 0, 1)
        if key == face:
            f = (shrink * np.clip((z - 142) / (pivot - 142), 0, 1))[:, None]
            p -= f * (np.stack([x, y, z - pivot], axis=1))
        if key in [body, "Tunic", "Spectacles", "Clasp"]:
            f = (
                np.clip((-y - 5) / 8, 0, 1)
                * np.exp(-(((z - 124.6) / 6.7) ** 2))
                * np.clip((18 - abs(x)) / 6, 0, 1)
            )
            p[:, 1] -= bust * f
        obj = b.data.objects.new(label + " " + key, m.copy())
        coll.objects.link(obj)
        obj.data.vertices.foreach_set("co", p.astype("f").ravel())
        obj.data.update()
        group[key] = obj
    stats[label] = measure(group[face].data, 0, sole)
    print(label, stats[label])
    levels = np.arange(102, 136, 0.5) + leg
    out[label] = {k: outline(group[k].data, levels) for k in (body, "Tunic")}
    b.context.view_layer.update()
    for view, an in [("front", 0), ("turn", -0.55), ("side", math.pi / 2)]:
        cam(sc, label + view, 0, 91, 203, 820, 1421, an)
    for obj in group.values():
        obj.hide_render = True
        obj.location.x = (i - 2) * 119
for o in list(sc.objects):
    if o.type == "CAMERA":
        b.data.objects.remove(o, do_unlink=True)
    else:
        o.hide_render = False
for screen in b.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active.region_3d
            v.view_distance = 489
            v.view_location = (0, 0, 88)
(w / "stats.json").write_text(json.dumps(stats))
(w / "profiles.json").write_text(json.dumps(out))
b.ops.wm.save_as_mainfile(filepath=str(w / "Height.blend"), compress=True)

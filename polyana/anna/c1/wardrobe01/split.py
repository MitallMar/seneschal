from collections import Counter
import json

# Separate original connected islands without repacking their texture coordinates.
pieces = [
    "Tunic",
    "Trousers",
    "Boot.L",
    "Boot.R",
    "Book",
    "Belt & vials",
    "Pouches",
    "Spectacles",
    "Clasp",
]
labels = {}
for n, i, p, q, k in sizes:
    if i not in keep:
        continue
    if i == 3021:
        g = 0
    elif i == 1379:
        g = 1
    elif q[2] < 38:
        g = 2 if p[0] > 0 else 3
    elif i in books:
        g = 4
    elif i in [10410, 3615, 10342, 3444, 3795, 10637, 4263, 11337]:
        g = 6
    elif i in [5513, 19449, 5781, 5715, 5505, 19846]:
        g = 7
    elif i in [6390, 5839, 5470, 4572, 5430, 4872, 5110]:
        g = 8
    else:
        g = 5
    labels[i] = pieces[g]
report = {}
for partname in pieces:
    obj = o.copy()
    obj.data = o.data.copy()
    obj.name = partname
    sc.collection.objects.link(obj)
    mesh = obj.data
    temp = bmesh.new()
    temp.from_mesh(mesh)
    bmesh.ops.delete(
        temp,
        geom=[v for v in temp.verts if labels[int(source[v.index])] != partname],
        context="VERTS",
    )
    temp.to_mesh(mesh)
    mesh.calc_loop_triangles()
    uv = np.array([v.uv[:] for v in mesh.uv_layers[0].data])
    q = uv[[t.loops[:] for t in mesh.loop_triangles]]
    a = q[:, 1] - q[:, 0]
    bb = q[:, 2] - q[:, 0]
    area = abs(a[:, 0] * bb[:, 1] - a[:, 1] * bb[:, 0]) / 2
    report[partname] = dict(
        points=len(temp.verts),
        triangles=len(q),
        boundary=sum(e.is_boundary for e in temp.edges),
        multi=sum(len(e.link_faces) > 2 for e in temp.edges),
        uv_min=uv.min(0).tolist(),
        uv_max=uv.max(0).tolist(),
        tiny=int(sum(area < 1e-10)),
        weight_error=max(
            abs(1 - sum(g.weight for g in v.groups)) for v in mesh.vertices
        ),
        islands=[i for i in labels if labels[i] == partname],
    )
    temp.free()
assert sum(r["points"] for r in report.values()) == len(m.vertices)
(w / (tag + "Parts.json")).write_text(json.dumps(report, indent=2))
b.data.objects.remove(o, do_unlink=True)
for img in b.data.images:
    if (
        img.source == "FILE"
        and img.users
        and not img.packed_file
        and Path(b.path.abspath(img.filepath)).is_file()
    ):
        img.pack()

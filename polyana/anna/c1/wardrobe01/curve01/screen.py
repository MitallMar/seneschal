import bpy as b, sys, json, numpy as np
from pathlib import Path
from mathutils.bvhtree import BVHTree

w = Path(sys.argv[-1])
b.ops.wm.open_mainfile(filepath=str(w / "Curve.blend"), load_ui=False)


def part(o):
    k = o.name[2:]
    return "Body" if "BodyMesh" in k else "Face" if "FaceMesh" in k else k


labels = [col.name for col in b.data.collections if len(col.objects) == 11]
print("LABELS", labels)
original = {}
for label in sorted(labels):
    objs = {part(o): o for o in b.data.collections[label].objects}
    data = {}
    for k, obj in objs.items():
        m = obj.data
        m.calc_loop_triangles()
        p = np.array([v.co[:] for v in m.vertices])
        t = np.array([l.vertices[:] for l in m.loop_triangles])
        data[k] = p
        data[k + "_t"] = t
        if k in ("Body", "Tunic", "Trousers", "Face"):
            # Keep E loop triangles for comparison. Check polygons and every UV corner independently.
            topology = (
                [tuple(x.vertices) for x in m.polygons],
                [v.uv[:] for v in m.uv_layers.active.data],
            )
            if label == "S":
                original[k] = (
                    topology,
                    t,
                    np.array([l.loops[:] for l in m.loop_triangles]),
                )
            assert topology == original[k][0]
            print(
                k,
                label,
                "different generated triangles",
                np.sum(np.any(t != original[k][1], axis=1)),
            )
            t = original[k][1]
            uv = np.array(topology[1])[original[k][2]]
            if label == "S":
                if k == "Body":
                    protected = p[:, 2] < 40
                elif k == "Face":
                    protected = p[:, 2] > 155
                elif k == "Tunic":
                    protected = p[:, 2] > 157
                else:
                    protected = p[:, 2] < 40
                np.savez(
                    w / (label + k + ".npz"), p=p * 10, f=t, uv=uv, protected=protected
                )
            else:
                np.savez(w / (label + k + ".npz"), p=p * 10, f=t, uv=uv)
    np.savez(w / (label + ".npz"), **data)

    def tree(k):
        return BVHTree.FromPolygons(
            data[k].tolist(), data[k + "_t"].tolist(), all_triangles=True
        )

    bt = tree("Body")
    for k in ("Tunic", "Trousers", "Boot.L", "Boot.R"):
        cross = bt.overlap(tree(k))
        if not cross:
            print(label, k, "clear")
            continue
        pts = data[k][data[k + "_t"][[v for i, v in cross]]].mean(1)
        print(label, k, len(cross), "bounds", pts.min(0).round(1), pts.max(0).round(1))
        if k == "Tunic":
            print(
                "by zone",
                [
                    (a, len(u), u.mean(0).round(1).tolist())
                    for a in range(0, 55, 5)
                    for u in [pts[(abs(pts[:, 0]) >= a) & (abs(pts[:, 0]) < a + 5)]]
                    if len(u)
                ],
            )

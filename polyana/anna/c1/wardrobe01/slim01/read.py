import bpy as b, numpy as np
from pathlib import Path

w = Path(__file__).parent
b.ops.wm.open_mainfile(filepath=str(w / "input/Height.blend"), load_ui=False)
sc = b.context.scene
print(sc.unit_settings.system, sc.unit_settings.scale_length, sc.frame_current)


def part(o):
    k = o.name[2:]
    return "Body" if "BodyMesh" in k else "Face" if "FaceMesh" in k else k


def extract(label, name):
    data = {}
    for o in b.data.collections[label].objects:
        print(
            part(o),
            o.name,
            len(o.data.vertices),
            o.location[:],
            o.scale[:],
            len(o.modifiers),
        )
        m = o.data
        m.calc_loop_triangles()
        data[part(o)] = np.array([v.co[:] for v in m.vertices])
        data[part(o) + "_t"] = np.array([t.vertices[:] for t in m.loop_triangles])
    np.savez(w / name, **data)


extract("A", "neutral.npz")
extract("E", "base.npz")

"""Build the T outfit, preserve all original topology and include independent hem corrections."""

from pathlib import Path
import bpy as b, sys, numpy as np

v = sys.argv[-1]
w = Path(__file__).parent
out = w / v / "Fit.blend"
assert not out.exists()
b.ops.wm.open_mainfile(filepath=str(w / "a4/Curve.blend"), load_ui=False)
sc = b.context.scene
for name in "SU":
    col = b.data.collections[name]
    for o in list(col.objects):
        b.data.objects.remove(o, do_unlink=True)
    b.data.collections.remove(col)
col = b.data.collections["T"]
data = np.load(w / (v + ".npz"))
sides = {n: np.load(w / (v + n + ".npz")) for n in "LR"}
base = np.load(w / "a4/T.npz")
for o in col.objects:
    o.location.x = 0.0
    key = o.name[2:]
    p = np.array([v.co[:] for v in o.data.vertices])
    assert np.max(abs(p - base[key])) < 0.0001
    if key not in data.files:
        continue
    o.shape_key_add(name="Basis")
    for label, q, weight in [
        ("Fit_T", data[key], 1.0),
        ("Hem_L", p + sides["L"][key], 0.0),
        ("Hem_R", p + sides["R"][key], 0.0),
    ]:
        if not np.any(abs(p - q) > 0.00001):
            continue
        sk = o.shape_key_add(name=label, from_mix=False)
        sk.data.foreach_set("co", q.astype("f").ravel())
        sk.value = weight
    o.data.update()
for screen in b.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            rv = area.spaces.active.region_3d
            rv.view_distance = 178
            rv.view_location = (0, 0, 92)
b.ops.wm.save_as_mainfile(filepath=str(out), compress=True)
b.ops.wm.open_mainfile(filepath=str(out), load_ui=False)
b.context.view_layer.update()
for o in b.context.scene.objects:
    k = o.name[2:]
    p = o.evaluated_get(b.context.evaluated_depsgraph_get()).data
    points = np.array([v.co[:] for v in p.vertices])
    error = np.max(abs(points - (data[k] if k in data.files else base[k])))
    assert error < 0.0001, (k, error)
    print(k, error)
assert len(b.context.scene.objects) == 11

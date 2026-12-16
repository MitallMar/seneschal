import bpy as b, numpy as np, math, sys
from pathlib import Path

w = Path(__file__).parent
justcam = True
exec((w / "preview.py").read_text(encoding="utf-8-sig"))
dest = w / sys.argv[-1]
dest.mkdir()
w = dest
base = np.load(w.parent / "base.npz")
b.ops.wm.open_mainfile(filepath=str(w.parent / "input/Height.blend"), load_ui=False)
sc = b.context.scene


def part(o):
    k = o.name[2:]
    return "Body" if "BodyMesh" in k else "Face" if "FaceMesh" in k else k


def smooth(v):
    u = np.clip(v, 0, 1)
    return u * u * (3 - 2 * u)


def hermite(t, key, val):
    key = np.array(key)
    val = np.array(val)
    h = np.diff(key)
    m = np.diff(val) / h
    slopes = np.r_[0, (m[:-1] + m[1:]) * 0.5, 0]
    i = np.clip(np.searchsorted(key, t) - 1, 0, len(h) - 1)
    u = np.clip((t - key[i]) / h[i], 0, 1)
    return (
        val[i] * (1 - smooth(u))
        + val[i + 1] * smooth(u)
        + h[i] * u * (1 - u) * ((1 - u) * slopes[i] - u * slopes[i + 1])
    )


def reshape(k, p):
    x, y, z = p.T
    r = abs(x)
    q = p.copy()
    if k.startswith("Boot"):
        return q
    if k == "Book":
        q[:, 0] -= 0.6
        return q
    heights = [43, 66, 85, 96, 106, 113, 119, 125, 133, 141, 148, 155, 159]
    sx = hermite(
        z,
        heights,
        [
            1,
            0.984,
            0.973,
            0.927,
            0.835,
            0.783,
            0.765,
            0.787,
            0.855,
            0.886,
            0.897,
            0.95,
            1,
        ],
    )
    sy = hermite(
        z,
        heights,
        [
            1,
            0.985,
            0.972,
            0.923,
            0.84,
            0.799,
            0.79,
            0.799,
            0.862,
            0.883,
            0.92,
            0.975,
            1,
        ],
    )
    # Preserve the features of the face, continue the shoulder falloff on both sides of the seam.
    if k in ["Body", "Face", "Tunic"]:
        f = 1 - (1 - smooth((r - 5) / 8)) * smooth((z - 139) / 12)
        if k in ["Body", "Face", "Tunic"]:
            f *= 1 - smooth((z - 134) / 8) * (1 - smooth((r - 17.6) / 8))
        if k == "Tunic":
            f *= 1 - smooth((z - 150) / 6)
        sx = 1 + (sx - 1) * f
        sy = 1 + (sy - 1) * f
    if k in ["Belt & vials", "Pouches"]:
        sx = 0.816 + np.clip((108 - z) * 0.006, -0.03, 0.064)
        sy = 0.823 + np.clip((108 - z) * 0.005, -0.03, 0.052)
    if k == "Spectacles":
        sx = 0.965
        sy = sy + 0.018
    q[:, 0] = x * sx
    q[:, 1] = (y + 1.6) * sy - 1.6
    if k not in ("Body", "Tunic"):
        return q
    # Local frame on each projected arm, units in cm.
    s = 0.6 * (r - 17.5) - 0.8 * (z - 144)
    n = 0.8 * (r - 17.5) + 0.6 * (z - 144)
    # Separate sleeves from jacket hem using the two connected arm regions below the armpits.
    arm = np.zeros(len(p), bool)
    low = z < 132
    arm[(r > 31) & low] = True
    tri = base[k + "_t"]
    for _ in range(120):
        prev = arm.sum()
        arm[tri[np.any(arm[tri], axis=1)]] = True
        arm &= low
        if prev == arm.sum():
            break
    assert arm[low].any() and not np.any(arm & (r < 15))
    top = smooth((r - 12) / 9) * smooth((s + 5) / 15)
    f = smooth((z - 123) / 9)
    a = arm * (1 - f) + top * f
    a *= 1 - smooth((z - 134) / 8) * (1 - smooth((r - 17.6) / 8))
    vals = [0, 7, 13, 18, 24, 30, 36, 39, 42, 45, 48, 53]
    tunic = k == "Tunic"
    sn = hermite(
        s,
        vals,
        [0.91, 0.85, 0.635, 0.57, 0.558, 0.554, 0.662, 0.708, 0.824, 0.946, 1, 1]
        if tunic
        else [0.92, 0.894, 0.866, 0.856, 0.855, 0.845, 0.844, 0.853, 0.868, 0.94, 1, 1],
    )
    dy = hermite(
        s,
        vals,
        [0.92, 0.88, 0.872, 0.865, 0.833, 0.85, 0.87, 0.87, 0.90, 0.96, 1, 1]
        if tunic
        else [0.93, 0.89, 0.86, 0.853, 0.85, 0.842, 0.85, 0.865, 0.89, 0.96, 1, 1],
    )
    yn = hermite(s, vals, [1, 1, 1.4, 1.7, 1.55, 0, -4.5, -6.8, -9.3, -12.1, -15, -19])
    nc = hermite(s, vals, [0, -0.8, -1.2, -1.1, -0.72, -0.3, 0, 0.1, 0.54, 1, 1.3, 1])
    dn = (n - nc) * (sn - 1)
    side = hermite(s, [0, 12, 30, 48], [2.5, 2.65, 2.0, 1.9])
    q[:, 0] = (1 - a) * q[:, 0] + a * np.sign(x) * (r - side + dn * 0.8)
    q[:, 1] = (1 - a) * q[:, 1] + a * (yn + (y - yn) * dy)
    q[:, 2] = z + a * dn * 0.6
    # Return to the skeleton by the wrist. Retain the sleeve taper.
    q[:, 0] += a * np.sign(x) * side * smooth((s - 19) / 24)
    factor = 1 - a * smooth((s - 38) / 6)
    factor *= 1 - smooth((r - 10) / 6) * smooth((27 - r) / 6) * smooth(
        (z - 126) / 6
    ) * smooth((149 - z) / 8)
    if k == "Body":
        factor *= 1 - smooth((9 - r) / 5) * smooth((97 - z) / 7)
    q = p + (q - p) * factor[:, None]
    return q


from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils import Vector


def ease(body, coat):
    tree = BVHTree.FromPolygons(
        body.tolist(), base["Body_t"].tolist(), all_triangles=True
    )
    t = base["Tunic_t"]
    # Open space outside the arm. Keep the existing turnback of the cuff.
    old = base["Tunic"]
    r = np.abs(old[:, 0])
    candidates = np.where((r > 14) & (old[:, 2] > 106) & (old[:, 2] < 145))[0]
    edges = np.vstack([t[:, [0, 1]], t[:, [1, 2]], t[:, [2, 0]]])
    ii, jj = np.concatenate([edges, edges[:, ::-1]]).T
    factor = (
        smooth((r - 14) / 6)
        * smooth((old[:, 2] - 106) / 5)
        * smooth((146 - old[:, 2]) / 10)
    )
    for it in range(6):
        shift = np.zeros_like(coat)
        for i in candidates:
            q, n, _, d = tree.find_nearest(coat[i])
            if (Vector(coat[i]) - q).dot(n) < 0:
                d = -d
            if d < 0.68:
                shift[i] = np.array(n) * min(0.85, 0.68 - d)
        avg = np.column_stack(
            [np.bincount(ii, v[jj], minlength=len(coat)) for v in shift.T]
        )
        avg /= np.maximum(1, np.bincount(ii, minlength=len(coat)))[:, None]
        coat += factor[:, None] * (0.75 * avg + 0.38 * shift)


def soften(coat):
    # Regress displacement on local coordinates, preserve smooth gradients at the elbow patches.
    p = base["Tunic"]
    tree = KDTree(len(p))
    for i, pt in enumerate(p):
        tree.insert(pt, i)
    tree.balance()
    shift = coat - p
    for i, pt in enumerate(p):
        x, y, z = pt
        if abs(x) < 15 or z < 109 or z > 147:
            continue
        neigh = tree.find_range(pt, 5.5)
        ids = [j for _, j, _ in neigh]
        a = np.c_[p[ids] - pt, np.ones(len(ids))]
        ww = np.exp(-np.sum(a[:, :3] ** 2, axis=1) / 8)
        beta = np.linalg.solve(
            (a.T * ww) @ a + np.diag([3.0, 3.0, 3.0, 0.0]), (a.T * ww) @ shift[ids]
        )
        amt = smooth((abs(x) - 15) / 7) * smooth((z - 109) / 5) * smooth((147 - z) / 10)
        coat[i] += amt * (beta[3] - shift[i])


src = {part(o): o for o in b.data.collections["E"].objects}
assert len(src) == 11
for o in list(sc.objects):
    if o not in src.values():
        b.data.objects.remove(o, do_unlink=True)
for co in list(b.data.collections):
    if co.name != "E":
        b.data.collections.remove(co)
labels = [("E", 0), ("S", 1)]
groups = {}
for label, t in labels:
    col = b.data.collections.get(label) or b.data.collections.new(label)
    if label != "E":
        sc.collection.children.link(col)
    objects = {}
    delta = {k: base[k] + t * (reshape(k, base[k]) - base[k]) for k in src}
    if t:
        ease(delta["Body"], delta["Tunic"])
        soften(delta["Tunic"])
        ease(delta["Body"], delta["Tunic"])
    for k, obj in src.items():
        p = base[k]
        v = delta[k]
        if label != "E":
            obj = obj.copy()
            obj.data = obj.data.copy()
            col.objects.link(obj)
            obj.name = label + " " + k
            obj.data.vertices.foreach_set("co", v.astype("f").ravel())
            obj.data.update()
        obj.location.x = 0
        obj.hide_render = True
        objects[k] = obj
    groups[label] = objects
for label, objs in groups.items():
    for o in objs.values():
        o.hide_render = False
    b.context.view_layer.update()
    for view, an in [
        ("front", 0),
        ("turn", -0.55),
        ("side", math.pi / 2),
        ("back", math.pi),
    ]:
        cam(sc, label + view, 0, 91, 200, 880, 1500, an)
    for o in objs.values():
        o.hide_render = True
for i, objs in enumerate(groups.values()):
    for o in objs.values():
        o.hide_render = False
        o.location.x = (i - (len(groups) - 1) / 2) * 119
for o in list(sc.objects):
    if o.type == "CAMERA":
        b.data.objects.remove(o, do_unlink=True)
for screen in b.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            v = area.spaces.active.region_3d
            v.view_distance = 230
            v.view_location = (0, 0, 91)
b.ops.wm.save_as_mainfile(filepath=str(w / "Slim.blend"), compress=True)

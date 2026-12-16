"""Two local deformations on an independent S. Dimensions are in centimetres."""

import bpy as b, sys, numpy as np
from pathlib import Path

w = Path(__file__).parent
dest = w / sys.argv[-1]
dest.mkdir()
b.ops.wm.open_mainfile(filepath=str(w / "t8/Slim.blend"), load_ui=False)
base = np.load(w / "t8/S.npz")


def smooth(t):
    t = np.clip(t, 0, 1)
    return t * t * (3 - 2 * t)


def gauss(t):
    return np.exp(-t * t)


def shape(k, p, full):
    out = p.copy()
    if k.startswith("Boot") or k == "Face":
        return out
    x, y, z = p.T
    r = np.abs(x)
    side = np.sign(x)
    # The book and pouch remain rigid.
    hip = 1.55 + 1.05 * full
    if k == "Book":
        out[:, 0] += hip * 0.83
        out[:, 1] -= 0.22 + 0.12 * full
        return out
    if k == "Pouches":
        out[:, 0] -= 0.42 * hip
        return out
    if k == "Belt & vials":
        out[:, 0] += side * smooth(r / 15) * 0.20 * hip
        return out
    if k in ("Body", "Tunic", "Trousers", "Clasp"):
        # The maximum is above the flat outer thigh. Fade to zero before the boots and belt.
        mask = smooth((z - 51) / 16) * smooth((116 - z) / 14) * smooth((28 - r) / 5)
        bulge = hip * gauss((z - 90) / 15.4) * mask
        out[:, 0] += side * bulge * smooth((r - 5) / 13)
        out[:, 1] += (
            mask
            * (0.95 + 0.63 * full)
            * gauss((z - 94) / 12)
            * smooth((y - 1) / 9)
            * smooth((r - 1) / 6)
        )
        out[:, 1] -= (
            mask
            * (0.24 + 0.17 * full)
            * gauss((z - 84) / 14)
            * smooth((-y - 5) / 9)
            * smooth((r - 1) / 7)
        )
        if k in ("Body", "Trousers"):
            # Fill the inner thigh without moving the thigh bones or crossing the centre plane.
            inner = (
                gauss((z - 74) / 12.6)
                * smooth((z - 50) / 10)
                * smooth((87 - z) / 7)
                * smooth((9 - r) / 5)
            )
            if k == "Body":
                inner *= 0.42 * smooth((84 - z) / 7)
            out[:, 0] -= side * inner * (0.58 + 0.21 * full) * np.tanh(r / 1.04)
            if k == "Trousers":
                out[:, 2] -= (
                    (1.5 + 0.45 * full) * smooth((8 - r) / 6) * gauss((z - 83) / 9.6)
                )
                out[:, 0] *= 1 - 0.48 * gauss((z - 77) / 12.6) * smooth(
                    (8 - r) / 5
                ) * smooth((z - 49) / 10)
                out[:, 0] *= 1 - 0.23 * gauss((z - 68) / 13) * smooth(
                    (8 - r) / 6
                ) * smooth((z - 50) / 10)
    if k not in ("Body", "Tunic", "Clasp", "Spectacles"):
        return out
    # Fill the hollow under the rib cage while keeping the waist and shoulder seam.
    band = smooth((z - 119) / 6.7) * smooth((142.4 - z) / 5) * smooth((19 - r) / 4)
    front = smooth((-y - 2) / 9)
    chest = band * front
    lift = 1.70 + 1.20 * full
    wide = gauss((r - 6.7) / 8.0)
    if k == "Spectacles":
        out[:, 1] -= lift * 0.96 + 0.16
        out[:, 1] += 0.76 * smooth((135 - z) / 6)
        out[:, 2] -= 0.68 + 0.26 * full
        return out
    out[:, 0] += (
        side
        * band
        * smooth(r / 12)
        * (
            (1.05 + 0.19 * full) * gauss((z - 126) / 4.3)
            + (0.44 + 0.42 * full) * gauss((z - 132.6) / 5.5) * front
        )
    )
    # Continuous rounded lower arc and a gentler upper slope.
    volume = gauss((z - 132.1) / 7.6) * (0.62 + 0.38 * wide)
    if k == "Body":
        volume *= 0.83 + 0.17 * smooth(r / 5)
    under = (0.87 + 0.28 * full) * gauss((z - 128) / 4.4) * (0.45 + 0.55 * wide)
    out[:, 1] -= chest * (lift * volume + under)
    out[:, 2] -= chest * (0.85 + 0.36 * full) * gauss((z - 132.6) / 7.6)
    # Ease the planar transition at the chest front, with continuous support for the fastenings.
    extra = 1 if k != "Body" else 0.70
    swell = gauss((z - 137.6) / 4.4) * (1.02 + 0.32 * full) + gauss((z - 126) / 4.5) * (
        0.87 + 0.25 * full
    )
    out[:, 1] -= (
        extra
        * chest
        * (
            swell * (0.68 + 0.32 * wide)
            - 0.46 * gauss((z - 132.1) / 3.3) * smooth((6 - r) / 4)
        )
    )
    out[:, 1] -= extra * chest * 0.61 * gauss((z - 132) / 5) * gauss((r - 7) / 3.8)
    out[:, 0] += (
        side
        * band
        * smooth(r / 12)
        * (0.47 * gauss((z - 124.6) / 3.7) - 0.56 * gauss((z - 132.5) / 3.7))
    )
    if k == "Tunic":
        tri = base["Tunic_t"]
        edges = np.vstack([tri[:, [0, 1]], tri[:, [1, 2]], tri[:, [2, 0]]])
        i, j = np.vstack((edges, edges[:, ::-1])).T
        influence = band * smooth((r - 2) / 6) * smooth((-y + 1) / 10)
        for _ in range(5):
            wt = 1 / np.maximum(np.linalg.norm(out[i] - out[j], axis=1), 0.2)
            avg = np.column_stack(
                [np.bincount(i, v[j] * wt, minlength=len(p)) for v in out.T]
            )
            avg /= np.maximum(1e-6, np.bincount(i, wt, minlength=len(p)))[:, None]
            out += influence[:, None] * (avg - out) * [0.29, 0.34, 0.085]
    if k == "Body":
        out[:, 0] -= (
            0.69 * side * band * smooth((r - 7) / 6) * front * gauss((z - 134) / 6.7)
        )
        out[:, 1] += 0.76 * chest * smooth((r - 6) / 6) * gauss((z - 134) / 6.5)
    return out


sc = b.context.scene
for o in list(b.data.collections["E"].objects):
    b.data.objects.remove(o, do_unlink=True)
b.data.collections.remove(b.data.collections["E"])
src = {o.name[2:]: o for o in b.data.collections["S"].objects}
assert set(src) == set(k for k in base.files if not k.endswith("_t"))
for label, f in [("T", 0), ("U", 1)]:
    col = b.data.collections.new(label)
    sc.collection.children.link(col)
    for k, obj in src.items():
        v = shape(k, base[k], f)
        o = obj.copy()
        o.data = obj.data.copy()
        col.objects.link(o)
        o.name = label + " " + k
        o.data.vertices.foreach_set("co", v.astype("f").ravel())
        o.data.update()
for i, label in enumerate("STU"):
    for o in b.data.collections[label].objects:
        o.location.x = (i - 1) * 119
for screen in b.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            area.spaces.active.region_3d.view_distance = 305
b.ops.wm.save_as_mainfile(filepath=str(dest / "Curve.blend"), compress=True)

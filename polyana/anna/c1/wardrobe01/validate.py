from pathlib import Path

w = Path(__file__).parent
import bpy as b, json, math, numpy as np
from mathutils import Vector

justcam = True
exec((w / "preview.py").read_text(encoding="utf-8-sig"))
b.ops.wm.open_mainfile(filepath=str(w / "OutfitC.blend"), load_ui=False)
sc = b.context.scene
parts = json.loads((w / "OutfitCParts.json").read_text())
for name, q in parts.items():
    o = b.data.objects[name]
    assert o.parent.name == "root" and o.modifiers[0].object == o.parent
    assert len(o.data.vertices) == q["points"]
    assert all(
        x.image.packed_file
        for x in o.data.materials[0].node_tree.nodes
        if x.type == "TEX_IMAGE"
    )
    print(name, np.round(o.dimensions, 1))
for obj in sc.objects:
    if obj.type == "MESH" and obj.name not in parts:
        obj.hide_render = True
cam(sc, "separate", 0, 80, 170, 960, 1420, -0.35)
for name in parts:
    obj = b.data.objects[name]
    for n in parts:
        b.data.objects[n].hide_render = n != name
    p = np.array([v.co[:] for v in obj.data.vertices])
    c = (p.max(0) + p.min(0)) / 2
    size = np.ptp(p, axis=0).max() * 1.22
    obj.location.x = float(-c[0])
    obj.location.y = float(-c[1])
    cam(
        sc,
        "part" + str(list(parts).index(name)),
        0.0,
        float(c[2]),
        float(size),
        530,
        530,
        -0.84 if name in ["Book", "Pouches"] else -0.22,
    )

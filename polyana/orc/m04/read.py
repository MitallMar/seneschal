"""Blender background. Read independent copies without saving them."""

import sys
from pathlib import Path
import hashlib
import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m03"))
from scan import array


def open_copy(file):
    bpy.ops.wm.open_mainfile(filepath=str(Path(file).resolve()), use_scripts=False)
    return max(
        (o for o in bpy.context.scene.objects if o.type == "MESH"),
        key=lambda o: len(o.data.vertices),
    )


def world(o, key, unit):
    v = array(o.data.shape_keys.key_blocks[key].data, "co", 3)
    m = np.array(o.matrix_world)
    return (v @ m[:3, :3].T + m[:3, 3]) * [unit, -unit, unit]


o = open_copy("Anna_F6.blend")
assert len(o.data.vertices) == 24414 and bpy.context.scene.unit_settings.scale_length == 1
V = world(o, "F6 | Rear", 1000)
o.data.calc_loop_triangles()
T = array(o.data.loop_triangles, "vertices", 3, np.int32)
print("Anna", V.min(0), V.max(0), o.matrix_world, [g.name for g in o.vertex_groups][:25])
print("maxima", V[V.argmax(0)])
for a in bpy.context.scene.objects:
    if a.type == "MESH" and a != o:
        p = np.array([(a.matrix_world @ v.co)[:] for v in a.data.vertices]) * [1000, -1000, 1000]
        print("eye", p.min(0), p.max(0), p[p[:, 0] > 0].mean(0))
np.savez("anna.npz", v=V, t=T)
o = open_copy("Orc_M03_B_Studio.blend")
np.save("M03.npy", world(o, "M03 | B", 300))
o = open_copy("Orc_Smart_1_PBR.blend")
import scan

scan.o, scan.m = o, o.data
assert not o.data.shape_keys and not o.modifiers
base = np.load("base.npz")
for k, v in scan.capture().items():
    assert np.array_equal(base[k], v), k
maps = sorted(
    hashlib.sha256(i.packed_file.data).hexdigest()
    for i in bpy.data.images
    if i.packed_file and tuple(i.size) == (4096, 4096)
)
assert len(maps) == 4
Path("maps.txt").write_text("\n".join(maps))
print("Smart verified", o.matrix_world)

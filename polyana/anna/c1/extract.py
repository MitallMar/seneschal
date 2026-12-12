"""Выгрузка исходного LOD0 с координатами UV на каждом углу."""

import sys
from pathlib import Path

import bpy
import numpy as np

C = Path(sys.argv[-1])
bundle = C.parents[1] / "02_Наша_версия"
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.fbx(
    filepath=str(bundle / "05_MetaHuman/B1_fbx/MHC_Anna_B1_Head.fbx"),
    ignore_leaf_bones=True,
)
s = bpy.context.scene
o = next(o for o in s.objects if o.type == "MESH" and o.name.endswith("LOD0"))
print(o.name, o.dimensions, o.matrix_world)
print(
    [(m.name, i) for i, m in enumerate(o.data.materials)], list(o.data.uv_layers.keys())
)
print([(x.name, len(x.data.vertices)) for x in s.objects if x.type == "MESH"][:10])

me = o.data


def array(seq, key, n, t):
    v = np.empty(len(seq) * n, t)
    seq.foreach_get(key, v)
    return v.reshape(-1, n)


tri = me.loop_triangles
ix = array(tri, "vertices", 3, "i")
uv = array(me.uv_layers["DiffuseUV"].data, "uv", 2, "f")[array(tri, "loops", 3, "i")]
V = array(me.vertices, "co", 3, "f")
M = np.array(o.matrix_world)
V = (V @ M[:3, :3].T + M[:3, 3]) * 1000
mat = array(tri, "material_index", 1, "i").ravel()
for i in np.unique(mat):
    pts = V[ix[mat == i].ravel()]
    print(i, len(pts) // 3, pts.min(0).round(1), pts.max(0).round(1))
skin = np.isin(
    mat,
    [i for i, m in enumerate(me.materials) if m.name.startswith("M_GrayTexture_Head")],
)
assert skin.sum() == 48004 and 340 < np.ptp(V[:, 0]) < 360
np.savez(C / "cache/b1.npz", V=V, F=ix, uv=uv, mat=mat, skin=skin)
with bpy.data.libraries.load(
    str(bundle / "01_Сцены/anna_head_max_v9.blend"), link=False
) as (src, dst):
    dst.objects = ["Anna_TripoHead_clean"]
ob = dst.objects[0]
me = ob.data
ref = array(me.vertices, "co", 3, "f") * 1000
assert 299 < np.ptp(ref[:, 2]) < 315
np.savez(
    C / "cache/reference.npz",
    V=ref,
    N=array(me.vertices, "normal", 3, "f"),
    F=array(me.loop_triangles, "vertices", 3, "i"),
)

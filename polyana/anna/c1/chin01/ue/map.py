"""Blender 5.2.1, read-only isolated scene. Millimetres except output (cm)."""

import bpy, hashlib, json
from pathlib import Path
import numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from mathutils.interpolate import poly_3d_calc
from mathutils.kdtree import KDTree

w = Path(__file__).parent
c = w.parents[1] / "Anna_C1/cache"
scene = Path(bpy.data.filepath)
assert scene.parent.samefile(w / "base")
assert (
    hashlib.sha256(scene.read_bytes()).hexdigest()
    == "737e84ba8320956735e95aec08fbe720237af2cc25285d7aad99a8fe67a2fa03"
)
(obj,) = [o for o in bpy.context.scene.objects if o.type == "MESH" and o.data.shape_keys]
m = obj.data
k = m.shape_keys.key_blocks
assert (
    bpy.context.scene.unit_settings.scale_length == 1
    and not obj.modifiers
    and np.array_equal(obj.matrix_world, np.eye(4))
)
assert {x.name: x.value for x in k[1:] if x.value} == {"F6 | Rear": 1, "Chin 01": 1}
assert k["Chin 01"].relative_key == k[0]


def co(x):
    return np.array([v.co[:] for v in x.data]) * 1000


src = np.load(c / "f6/key.npz")
assert np.array_equal(co(k[0]), src["B"]) and np.array_equal(co(k["F6 | Rear"]), src["F"])
m.calc_loop_triangles()
tri = np.array([t.vertices[:] for t in m.loop_triangles])
uv = np.array([v.uv[:] for v in m.uv_layers.active.data])[
    np.array([t.loops[:] for t in m.loop_triangles])
]
assert np.array_equal(src["tri"], tri) and np.array_equal(src["uv"], uv)
pose = np.load(c / "pose.npz")


def lin(x):
    return (x @ pose["R"] / pose["scale"]) * [1, -1, 1]


v = lin(src["B"] - pose["t"])
dx = co(k["Chin 01"]) - src["B"]
delta = lin(dx)
print("source", len(v), len(tri), abs(dx).max(0), abs(delta).max(0), pose["scale"], flush=True)
affected = np.any(dx != 0, 1)
assert affected.sum() == 1187 and not np.any(affected & np.any(src["F"] != src["B"], 1))


def verts(i):
    return np.array(json.loads((c / f"honey/verts{i}.json").read_text())) * 10


u = verts(0)
tree = KDTree(len(u))
for i, x in enumerate(u):
    tree.insert(x, i)
tree.balance()
index = np.array([tree.find(x)[1] for x in v])
d0 = np.zeros_like(u)
d0[index] = delta
err = abs(u[index] - v).max()
print("basis", len(set(index)), err, flush=True)
assert err < 0.001 and abs(d0[index] - delta).max() < 0.0001
bv = BVHTree.FromPolygons(v.tolist(), tri.tolist(), all_triangles=True)
np.savez(w / "source.npz", v=v, index=index, tri=tri, delta=delta)
for lod in range(8):
    a = verts(lod)
    ds = np.zeros_like(a) if lod else d0
    dist = []
    if lod:
        for i, x in enumerate(a):
            q, _, j, d = bv.find_nearest(x)
            ids = tri[j]
            if d > 7 or not affected[ids].any():
                continue
            ds[i] = np.array(poly_3d_calc([Vector(pt) for pt in v[ids]], q)) @ delta[ids]
            dist.append(d)
    ids = np.flatnonzero(np.any(ds != 0, 1))
    ears = set(map(int, json.loads((c / f"f6/ear{lod}.json").read_text())))
    assert len(ids) > 0 and not set(ids) & ears
    print(
        lod,
        len(a),
        len(ids),
        abs(ds).max(0).round(4),
        a[ids].min(0).round(2),
        a[ids].max(0).round(2),
        max(dist or [0]),
        flush=True,
    )
    (w / f"chin{lod}.json").write_text(json.dumps({int(i): (ds[i] / 10).tolist() for i in ids}))

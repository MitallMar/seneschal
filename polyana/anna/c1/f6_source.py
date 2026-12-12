"""Read the approved F6 key and its rear-skin attribute from an isolated scene."""

import hashlib
import sys
from pathlib import Path

import bpy
import numpy as np

p = Path(sys.argv[-1]) / "cache/f6"
src = p / "source.blend"
assert (
    hashlib.sha256(src.read_bytes()).hexdigest()
    == "8bb500d1c8f62ba7d031d2019837e3bf3faf317c6b9a5781736956cd2bf21d79"
)
bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False)
s = bpy.context.scene
(o,) = [
    o
    for o in s.objects
    if o.type == "MESH"
    and o.data.shape_keys
    and "F6 | Rear" in o.data.shape_keys.key_blocks
]
m = o.data
k = m.shape_keys.key_blocks
assert (
    s.unit_settings.scale_length == 1
    and not o.modifiers
    and np.allclose(o.matrix_world, np.eye(4))
)
assert k["F6 | Rear"].relative_key == k[0] and k["F6 | Rear"].value == 1
assert all(not key.value for key in list(k)[1:] if key.name != "F6 | Rear")


def co(key):
    return np.array([v.co[:] for v in key.data]) * 1000


print("KEYS", [(key.name, key.value) for key in k])
print(
    "NODES",
    [
        (n.name, n.label, n.image.name if n.type == "TEX_IMAGE" else "")
        for n in m.materials[0].node_tree.nodes
    ],
)
for n in m.materials[0].node_tree.nodes:
    if n.type == "MIX_RGB":
        print(
            "BLEND",
            n.label,
            n.blend_type,
            n.inputs[0].default_value,
            list(n.inputs[2].default_value),
        )
m.calc_loop_triangles()
uv = np.array([v.uv[:] for v in m.uv_layers.active.data])
np.savez(
    p / "key.npz",
    B=co(k[0]),
    F=co(k["F6 | Rear"]),
    orig=co(k[1]),
    rear=np.array([v.vector[:] for v in m.attributes["RearSkinXYZ"].data]),
    tri=np.array([t.vertices[:] for t in m.loop_triangles]),
    uv=uv[np.array([t.loops[:] for t in m.loop_triangles])],
)

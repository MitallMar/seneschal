from pathlib import Path
import bpy as b, bmesh, numpy as np
from collections import Counter

w = Path(__file__).parent
b.ops.wm.open_mainfile(filepath=str(w / "anna8k.blend"), load_ui=False)
o = b.data.objects["Anna8K_Body"]
r = b.data.objects["Anna8K_Rig"]
m = o.data
print(
    o.matrix_world,
    r.matrix_world,
    b.context.scene.unit_settings.scale_length,
    [(x.name, x.type) for x in o.modifiers],
    m.shape_keys,
)
print([(x.name, x.tail_local[:]) for x in []])
for x in r.data.bones:
    if not any(
        k in x.name.lower()
        for k in ["finger", "index", "ring", "thumb", "middle", "pinky"]
    ):
        print(x.name, *np.round(100 * np.array(r.matrix_world @ x.head_local), 2))
for mat in m.materials:
    print(
        mat.name,
        [
            (x.name, x.image.name, b.path.abspath(x.image.filepath))
            for x in mat.node_tree.nodes
            if x.type == "TEX_IMAGE" and x.image
        ],
    )
print(
    len(m.vertices),
    len(m.polygons),
    Counter(p.material_index for p in m.polygons),
    m.uv_layers.keys(),
    Counter(len(v.groups) for v in m.vertices),
)
bm = bmesh.new()
bm.from_mesh(m)
print(Counter(len(e.link_faces) for e in bm.edges))
todo = set(bm.verts)
while todo:
    s = [todo.pop()]
    for v in s:
        for e in v.link_edges:
            x = e.other_vert(v)
            if x in todo:
                s.append(x)
                todo.remove(x)
    if len(s) < 12:
        continue
    p = np.array([o.matrix_world @ v.co for v in s]) * 100
    print(
        len(s),
        s[0].index,
        Counter(f.material_index for v in s for f in v.link_faces),
        p.min(0).round(1),
        p.max(0).round(1),
    )

from pathlib import Path

w = Path(__file__).parent
import bpy as b, numpy as np

b.ops.wm.open_mainfile(filepath=str(w / "Outfit.blend"), load_ui=False)
o = b.data.objects["Outfit"]
print(
    [g.name for g in o.vertex_groups if "thigh" in g.name],
    [k.name for k in o.parent.data.bones if "thigh" in k.name],
)
p = np.load(w / "Outfit.npy")
for h in range(50, 76, 2):
    g = p[(abs(p[:, 2] - h) < 1) & (abs(p[:, 0]) < 5)]
    print(h, len(g), g[:, 0].round(1)[:20])
print(
    [
        (
            node.type,
            [
                (s.name, [l.to_node.type for l in s.links])
                for s in node.outputs
                if s.is_linked
            ],
        )
        for node in o.data.materials[0].node_tree.nodes
    ]
)

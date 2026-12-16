from pathlib import Path

w = Path(__file__).parent
import bpy as b, numpy as np

b.ops.wm.open_mainfile(filepath=str(w / "Compare.blend"), load_ui=False)
o = b.data.objects["Anna8K_Body"]
f = next(a for a in b.data.objects if "FaceMesh" in a.name and a.type == "MESH")
for a in [o, f]:
    print(a.name, a.matrix_world.translation[:])
    m = a.data
    m.calc_loop_triangles()
    V = np.array([v.co[:] for v in m.vertices])
    for j in sorted(set(t.material_index for t in m.loop_triangles)):
        tt = np.array(
            [t.vertices[:] for t in m.loop_triangles if t.material_index == j]
        )
        p = V[np.unique(tt)]
        print(j, p.min(0).round(2), p.max(0).round(2))
        if a == o and j == 1 or a == f and j == 0:
            for z in [135, 136, 137, 138, 139] if a == o else [146, 147, 148, 149]:
                pts = p[abs(p[:, 2] - z) < 0.5]
                if len(pts):
                    print(z, pts.min(0), pts.max(0))
for i in [0, 1]:
    q = np.array([x.uv[:] for x in o.data.uv_layers[i].data])
    print(i, q.min(0), q.max(0))
m = o.data
F = np.array([t.vertices[:] for t in m.loop_triangles])
mat = np.array([t.material_index for t in m.loop_triangles])
T = F[mat == 1]
pts = V = np.array([v.co[:] for v in m.vertices])
print("crown", pts[np.unique(T)][pts[np.unique(T)][:, 2].argmax()])
for z in [133, 134, 135]:
    p = pts[np.unique(T)]
    p = p[(p[:, 2] > z - 0.5) & (p[:, 2] < z + 0.5) & (p[:, 1] > -9)]
    print(z, p.min(0), p.max(0))
for i in [3, 4]:
    t = [t.vertices[:] for t in f.data.loop_triangles if t.material_index == i]
print("UV", o.data.uv_layers.active_index, [x.active_render for x in o.data.uv_layers])
(w / "crown.txt").write_text(str(pts[np.unique(T), 2].max()))

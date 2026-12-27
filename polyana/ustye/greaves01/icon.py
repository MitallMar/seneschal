"""One inventory icon from the detailed plates. Show the opening and the ridge."""

import math
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).parent))
import bpy
from equipment.studio import studio, view
from mathutils import Matrix as M
from mathutils import Vector as V

src, dest = map(Path, sys.argv[sys.argv.index("--") + 1 :])
s = studio("paint", dest, 24)
s.cycles.device = "CPU"
s.render.threads_mode = "FIXED"
s.render.threads = 2
bpy.ops.import_scene.gltf(filepath=str(src))
(a,) = [o for o in s.objects if o.type == "MESH"]
b = a.copy()
s.collection.objects.link(b)


def rot(d, k):
    return M.Rotation(math.radians(d), 4, k)


base = a.matrix_world.copy()
for part, x, y, z, yaw, roll in [
    (a, -0.124, -0.044, 0.24, -26, 13),
    (b, 0.124, 0.04, 0.203, -151, 13),
]:
    symmetry = M.Identity(4) if part == a else M.Diagonal((-1.0, 1.0, 1.0, 1.0))
    part.matrix_world = (
        M.Translation((x, y, z))
        @ rot(roll, "Y")
        @ rot(yaw, "Z")
        @ symmetry
        @ M.Translation((0, 0, -0.214))
        @ base
    )
bpy.context.view_layer.update()
az, el = 0, 11
direction = V((0, -math.cos(math.radians(el)), math.sin(math.radians(el))))
basis = (-direction).to_track_quat("-Z", "Y").to_matrix()
pts = [basis.transposed() @ (o.matrix_world @ x.co) for o in (a, b) for x in o.data.vertices]
lo = V([min(x[i] for x in pts) for i in range(3)])
hi = V([max(x[i] for x in pts) for i in range(3)])
view(
    s, dest, az, el, max(hi.x - lo.x, hi.y - lo.y) * 1.09, 1024, 1024, 0, basis @ ((lo + hi) * 0.5)
)
print("EQ14_ICON", flush=True)

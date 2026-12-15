"""Inspect evaluated mesh geometry without modifying the source blend."""
from pathlib import Path
import math
import runpy
import bpy
import bmesh
import numpy as np

api = runpy.run_path(str(Path(__file__).with_name("_review.py")))
p = api["cli"](__doc__)
p.add_argument("--max-tris", type=int)
p.add_argument("--closed", action="store_true", help="Require a closed, consistently wound surface")
p.add_argument("--mm-per-unit", type=float)
opt = api["args"](p)
units = bpy.context.scene.unit_settings
mm = opt.mm_per_unit
if mm is None:
    if units.system == "NONE":
        p.error("Unitless scene: specify --mm-per-unit")
    mm = 1000 * units.scale_length
if not math.isfinite(mm) or mm <= 0 or (opt.max_tris is not None and opt.max_tris <= 0):
    p.error("Scale and budget must be positive")

report, objects = api["objects"](opt)
rows, issues = [], []
lo, hi = np.full(3, np.inf), np.full(3, -np.inf)
for obj in objects:
    me = obj.data
    xyz = np.empty(len(me.vertices) * 3, np.float32)
    me.vertices.foreach_get("co", xyz)
    matrix = np.array(obj.matrix_world, dtype=float)
    points = xyz.reshape(-1, 3) @ matrix[:3, :3].T * mm
    if not np.isfinite(points).all() or not np.isfinite(matrix).all():
        issues.append([obj.name, "non_finite_coordinates"])
        continue
    if len(points):
        offset = matrix[:3, 3] * mm
        lo = np.minimum(lo, points.min(axis=0) + offset)
        hi = np.maximum(hi, points.max(axis=0) + offset)
    idx = np.empty(len(me.loop_triangles) * 3, np.int32)
    me.loop_triangles.foreach_get("vertices", idx)
    a, b, c = points[idx.reshape(-1, 3)].transpose(1, 0, 2)
    area = np.linalg.norm(np.cross(b - a, c - a), axis=1) / 2
    zero = np.flatnonzero(area == 0)
    bm = bmesh.new()
    try:
        bm.from_mesh(me)
        boundary = sum(e.is_boundary for e in bm.edges)
        irregular = sum(not e.is_manifold and not e.is_boundary for e in bm.edges)
        flipped = sum(e.is_manifold and not e.is_contiguous for e in bm.edges)
    finally:
        bm.free()
    rows.append(dict(object=obj.name, vertices=len(points), triangles=len(area),
                     zero_area=len(zero), sample_zero_indices=zero[:8].tolist(),
                     min_area_mm2=float(area.min()) if len(area) else None,
                     boundary_edges=boundary, wire_or_multi_face_edges=irregular,
                     winding_conflicts=flipped, mirrored=bool(np.linalg.det(matrix[:3, :3]) < 0)))
    if not len(area) or len(zero):
        issues.append([obj.name, "empty_mesh" if not len(area) else "zero_area"])
    if opt.closed and (boundary or irregular or flipped):
        issues.append([obj.name, "closed_surface_check"])
total = sum(r["triangles"] for r in rows)
if opt.max_tris and total > opt.max_tris:
    issues.append(["total", "over_budget"])
dims = (hi - lo).tolist() if np.isfinite(lo).all() else None
report.update(mm_per_unit=mm, dimensions_world_mm=dims, triangles=total,
              max_triangles=opt.max_tris, require_closed=opt.closed, objects=rows, issues=issues)
api["save"](opt.out, report)
print("GEOMETRY", total, dims, "issues", len(issues))
if issues:
    raise RuntimeError(f"Geometry check failed: {issues[:5]}")

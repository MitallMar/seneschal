import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59_Amber"
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Only in UE59_Amber 5.9")
out = root.parent / "cache/amber"
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
mesh = lib.load_asset(base + "SKM_MHC_Anna_C1_Full_FaceMesh")

utils = u.GeometryScript_AssetUtils
original = set(map(str, mesh.get_all_morph_target_names()))
assert len(original) == 858 and "AnnaElf" not in original
dm, res = utils.copy_mesh_from_skeletal_mesh(
    mesh,
    u.DynamicMesh(),
    u.GeometryScriptCopyMeshFromAssetOptions(),
    u.GeometryScriptMeshReadLOD(),
)
assert res == u.GeometryScriptOutcomePins.SUCCESS and dm.get_vertex_count() == 33845
data = json.loads((out / "ears.json").read_text())
assert len(data) == 2286
for k, v in data.items():
    i = int(k)
    pos, ok = dm.get_vertex_position(i)
    assert ok
    _, ok = dm.set_vertex_position(i, pos + u.Vector(*v), True)
    assert ok
opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
print("C1CHECK opts", opt)
if hasattr(dm, "recompute_normals"):
    print("C1CHECK normals", dm.recompute_normals.__doc__)
    dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
    opt.set_editor_property("copy_normals", True)
_, res = utils.copy_morph_target_to_skeletal_mesh(
    dm, mesh, "AnnaElf", opt, u.GeometryScriptMeshWriteLOD()
)
assert res == u.GeometryScriptOutcomePins.SUCCESS
actual = set(map(str, mesh.get_all_morph_target_names()))
print("C1CHECK count", len(actual), list(actual - original)[:3])
if actual != original | {"AnnaElf"} or not lib.save_loaded_asset(mesh, False):
    raise RuntimeError("Unexpected morph set")
(out / "original_morphs.json").write_text(json.dumps(sorted(original)))
print("C1CHECK done")

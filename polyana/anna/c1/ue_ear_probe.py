import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name not in ("UE59_Amber", "UE59_Honey")
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Amber and Honey only, 5.9")
out = root.parent / "cache" / root.name[5:].lower()
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
mesh = lib.load_asset(base + "SKM_MHC_Anna_C1_Full_FaceMesh")

utils = u.GeometryScript_AssetUtils
print(
    "C1CHECK",
    utils.copy_mesh_from_skeletal_mesh.__doc__,
    u.GeometryScriptMeshReadLOD(),
    u.GeometryScriptMeshWriteLOD(),
    dir(u.GeometryScriptLODType),
)
print("C1CHECK", len(mesh.get_all_morph_target_names()))
for lod in range(8):
    dm = u.DynamicMesh()
    read = u.GeometryScriptMeshReadLOD()
    read.set_editor_property("lod_index", lod)
    dm, res = utils.copy_mesh_from_skeletal_mesh(
        mesh, dm, u.GeometryScriptCopyMeshFromAssetOptions(), read
    )
    print("C1CHECK", lod, res, dm.get_mesh_info_string())
    assert dm.get_vertex_count() > 100
    data = [
        dm.get_vertex_position(i)[0].to_tuple() for i in range(dm.get_vertex_count())
    ]
    (out / f"verts{lod}.json").write_text(json.dumps(data))
print("C1CHECK done")

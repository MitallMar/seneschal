import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59_Honey"
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Only in UE59_Honey 5.9")
out = root.parent / "cache/honey"
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
mesh = lib.load_asset(base + "SKM_MHC_Anna_C1_Full_FaceMesh")

folder = "/Game/Anna/Eyes"
for name in ["T_AnnaIris_11"]:
    dim = 2048
    dest = folder + "/" + name
    if lib.does_asset_exist(dest):
        raise RuntimeError("Will not replace " + dest)
    task = u.AssetImportTask()
    for k, v in {
        "automated": True,
        "filename": str(out / (name + ".png")),
        "destination_path": folder,
        "destination_name": name,
        "save": True,
        "replace_existing": False,
        "async_": False,
    }.items():
        task.set_editor_property(k, v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    tex = lib.load_asset(dest)
    if (
        not task.imported_object_paths
        or not isinstance(tex, u.Texture2D)
        or not tex.get_editor_property("srgb")
        or (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (dim, dim)
    ):
        raise RuntimeError("Texture import failed")
    print("C1CHECK imported", task.imported_object_paths)


for side in "LR":
    mat = lib.load_asset(folder + "/MI_Anna_" + side)
    tex = lib.load_asset(folder + "/T_AnnaIris_11")
    mat.modify()
    if not mel.set_material_instance_texture_parameter_value(
        mat, "Iris Basecolor Baked", tex
    ):
        raise RuntimeError("slot")
    mel.update_material_instance(mat)
    if not lib.save_loaded_asset(mat, False):
        raise RuntimeError("save")

utils = u.GeometryScript_AssetUtils
original = set(json.loads((out.parent / "amber/original_morphs.json").read_text())) | {
    "AnnaElf"
}
assert set(map(str, mesh.get_all_morph_target_names())) == original
for lod in range(1, 8):
    read = u.GeometryScriptMeshReadLOD()
    read.set_editor_property("lod_index", lod)
    dm, res = utils.copy_mesh_from_skeletal_mesh(
        mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read
    )
    assert res == u.GeometryScriptOutcomePins.SUCCESS
    data = json.loads((out / f"ear{lod}.json").read_text())
    for k, v in data.items():
        i = int(k)
        pos, ok = dm.get_vertex_position(i)
        assert ok
        _, ok = dm.set_vertex_position(i, pos + u.Vector(*v), True)
        assert ok
    opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
    dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
    opt.set_editor_property("copy_normals", True)
    opt.set_editor_property("defer_mesh_post_edit_change", lod < 7)
    write = u.GeometryScriptMeshWriteLOD()
    write.set_editor_property("lod_index", lod)
    _, res = utils.copy_morph_target_to_skeletal_mesh(dm, mesh, "AnnaElf", opt, write)
    print("C1CHECK morph", lod, res, len(data))
    assert res == u.GeometryScriptOutcomePins.SUCCESS
assert set(map(str, mesh.get_all_morph_target_names())) == original
if not lib.save_loaded_asset(mesh, False):
    raise RuntimeError("Save mesh")
print("C1CHECK done")

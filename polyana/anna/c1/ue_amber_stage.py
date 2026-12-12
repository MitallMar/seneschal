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

folder = "/Game/Anna/Eyes"
for name in [f"T_AnnaIris_{i}" for i in range(8, 11)]:
    dim = 4096 if name == "T_AnnaStudy4" else 2048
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
    tex = lib.load_asset(folder + "/T_AnnaIris_8")
    mat.modify()
    if not mel.set_material_instance_texture_parameter_value(
        mat, "Iris Basecolor Baked", tex
    ):
        raise RuntimeError("slot")
    mel.update_material_instance(mat)
    if not lib.save_loaded_asset(mat, False):
        raise RuntimeError("save")
print("C1CHECK done")

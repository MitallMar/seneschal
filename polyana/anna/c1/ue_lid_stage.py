"""Import isolated material studies only in the Anna eyelid test copy."""

from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59_Lids"
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Expected UE59_Lids copy")
lib = u.EditorAssetLibrary
folder = "/Game/Anna/Lids"
for i in range(3):
    name = f"T_Lids_{i}"
    dest = folder + "/" + name
    if lib.does_asset_exist(dest):
        raise RuntimeError("Will not replace " + dest)
    task = u.AssetImportTask()
    for k, v in {
        "automated": True,
        "filename": str(root.parent / "cache/lids" / (name + ".png")),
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
        or (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (2048, 2048)
    ):
        raise RuntimeError("Texture import failed")
    print("C1CHECK imported", task.imported_object_paths)
for lod in ("0", "1", "2", "3", "4", "5to7"):
    m = lib.load_asset(
        "/Game/MetaHumans/MHC_Anna_C1_Full/Face/Materials/MI_Face_Skin_Baked_LOD" + lod
    )
    print(
        "C1CHECK baseline",
        lod,
        u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            m, "Basecolor Baked"
        ),
    )
print("C1CHECK done")

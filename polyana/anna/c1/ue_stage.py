"""Эксперимент с копией B1 в отдельном проекте UE 5.9."""

import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59"
    or not (root / "AnnaC1.uproject").is_file()
    or root.parent.name != "Anna_C1"
):
    raise RuntimeError(f"Unexpected staging project {root}")
if not u.SystemLibrary.get_engine_version().startswith("5.9."):
    raise RuntimeError("Expected UE 5.9")
lib = u.EditorAssetLibrary
folder = "/Game/Anna/C1"
texture_path = folder + "/T_Anna_C1_D"
char_path = folder + "/MHC_Anna_C1"
src = "/Game/Anna/MH_B1/MHC_Anna_B1"
key = u.FaceTextureType.BASECOLOR
png = root.parent / "results/D_anchor.png"
scores = json.loads((png.parent / "metrics.json").read_text())["D"]["masks"]
if len(scores) != 3 or any(
    s["iou"] <= 0.85 or s["max_center_mm"] >= 2 for s in scores.values()
):
    raise RuntimeError("Failed cheek check")
if lib.does_asset_exist(char_path):
    raise RuntimeError("Existing character will not be overwritten")
if not lib.does_asset_exist(texture_path):
    task = u.AssetImportTask()
    for k, v in {
        "automated": True,
        "filename": str(png),
        "destination_path": folder,
        "destination_name": "T_Anna_C1_D",
        "save": True,
        "replace_existing": False,
        "async_": False,
    }.items():
        task.set_editor_property(k, v)
    u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
    print("C1CHECK import", task.imported_object_paths)
tex = lib.load_asset(texture_path)
if not isinstance(tex, u.Texture2D) or not tex.get_editor_property("srgb"):
    raise RuntimeError("Expected sRGB texture")
print("C1CHECK texture", tex.blueprint_get_size_x(), tex.blueprint_get_size_y())
if (tex.blueprint_get_size_x(), tex.blueprint_get_size_y()) != (4096, 4096):
    raise RuntimeError("Invalid texture size")
clone = lib.duplicate_asset(src, char_path)
if (
    not isinstance(clone, u.MetaHumanCharacter)
    or clone.get_path_name().split(".")[0] != char_path
):
    raise RuntimeError("Duplicate failed")
clone.modify()
skin = clone.get_editor_property("skin_settings")
assert skin.texture_material_overrides.enable_texture_overrides
skin.texture_material_overrides.texture_overrides.face[key] = tex


def color(asset):
    return (
        asset.get_editor_property("skin_settings")
        .texture_material_overrides.texture_overrides.face[key]
        .get_path_name()
    )


print("C1CHECK override", color(clone))
if color(clone) != tex.get_path_name() or color(lib.load_asset(src)) == color(clone):
    raise RuntimeError("Unexpected face material override")
if not lib.save_loaded_asset(clone, only_if_is_dirty=False):
    raise RuntimeError("Save failed")

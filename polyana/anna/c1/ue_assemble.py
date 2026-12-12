"""Сборка UE Cine в проекте C1, без запросов облачных сервисов."""

import json
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59"
    or root.parent.name != "Anna_C1"
    or not (root / "AnnaC1.uproject").is_file()
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Expected C1 staging project in UE 5.9")
lib = u.EditorAssetLibrary
sub = u.get_editor_subsystem(u.MetaHumanCharacterEditorSubsystem)
folder = "/Game/MetaHumans"
if lib.does_directory_exist(folder) and lib.list_assets(folder):
    raise RuntimeError("Refusing to overwrite previous build")
asset = lib.load_asset("/Game/Anna/C1/MHC_Anna_C1_Full")
if not asset.get_editor_property(
    "has_face_dna_blendshapes"
) or not asset.get_editor_property("has_high_resolution_textures"):
    raise RuntimeError("Full rig and source textures required")
if not sub.try_add_object_to_edit(asset):
    raise RuntimeError("No editing context")
try:
    if not sub.can_build_meta_human(asset):
        raise RuntimeError("Creator rejected build")
    opts = u.MetaHumanCharacterEditorBuildParameters()
    opts.pipeline_type = u.MetaHumanDefaultPipelineType.CINEMATIC
    opts.absolute_build_path = folder
    opts.common_folder_path = folder + "/Common"
    opts.enable_wardrobe_item_validation = True
    print("C1CHECK building UE Cine")
    try:
        status = sub.build_meta_human(character=asset, params=opts)
    except RuntimeError as err:
        expected = "/Game/MetaHumans/Common/Face/CR_MetaHuman_HeadMovement_IK_Proc : Cannot break link"
        if expected not in str(err) or "RerouteNode_1.Value" not in str(err):
            raise
        # UE 5.9.0 reports this after generating the assets. Keep only a
        # diagnostic build in this empty project for independent rig checks.
        (root / "control_rig_warning.txt").write_text(str(err), encoding="utf-8")
        u.log_warning("C1CHECK diagnostic build only: " + str(err))
        status = "requires rig check"
    print("C1CHECK returned", status)
    if status is False:
        raise RuntimeError("Build failed")
finally:
    if sub.is_object_added_for_editing(asset):
        sub.remove_object_to_edit(asset)
files = lib.list_assets(folder, recursive=True)
bps = [s for s in files if "/BP_MHC_Anna_C1_Full." in s]
print("C1CHECK count, blueprint", len(files), bps)
if (
    not bps
    or not any("/Face/Baked/T_Head_N." in s for s in files)
    or not any("/Face/Baked/T_Head_BC." in s for s in files)
    or not any("SKM_MHC_Anna_C1_Full_FaceMesh" in s for s in files)
    or not lib.save_directory(folder, only_if_is_dirty=True, recursive=True)
):
    raise RuntimeError("No saved assembly")
(root / "assembly.json").write_text(json.dumps(list(files), indent=2))

"""Only for the separate AnnaC1 staging project. No editor or level writes."""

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
version = u.SystemLibrary.get_engine_version()
if not version.startswith("5.9."):
    raise RuntimeError(version)

name = "/Game/Anna/MH_B1/MHC_Anna_B1"
lib = u.EditorAssetLibrary
asset = lib.load_asset(name)
if not isinstance(asset, u.MetaHumanCharacter):
    raise TypeError("MetaHuman asset loading failed")
settings = asset.get_editor_property("skin_settings")
overrides = settings.texture_material_overrides
result = {
    "engine": version,
    "character": asset.get_path_name(),
    "enabled": overrides.enable_texture_overrides,
    "face": {
        str(k): v.get_path_name() if v else None
        for k, v in overrides.texture_overrides.face.items()
    },
    "keys": [x for x in dir(u.FaceTextureType) if x.startswith("BASE")],
    "subsystem": hasattr(u, "MetaHumanCharacterEditorSubsystem"),
    "custom_mesh": hasattr(
        u.MetaHumanCharacterEditorSubsystem, "conform_to_target_meshes"
    ),
}
print(result)
(root / "check.json").write_text(json.dumps(result, indent=2))


copy = "/Game/Anna/C1/MHC_Anna_C1"
if lib.does_asset_exist(copy):
    copy_asset = lib.load_asset(copy)
    overrides = copy_asset.get_editor_property(
        "skin_settings"
    ).texture_material_overrides
    texture = overrides.texture_overrides.face[u.FaceTextureType.BASECOLOR]
    result["copy"] = copy_asset.get_path_name()
    result["high_resolution_sources"] = copy_asset.get_editor_property(
        "has_high_resolution_textures"
    )
    result["rig_tags"] = {
        str(k): str(v)
        for k, v in lib.get_tag_values(copy).items()
        if any(s in str(k).lower() for s in ("rig", "dna", "texture", "blendshape"))
    }
    result["texture"] = texture.get_path_name()
    result["size"] = [texture.blueprint_get_size_x(), texture.blueprint_get_size_y()]
    result["srgb"] = texture.get_editor_property("srgb")
    if not (
        result["size"] == [4096, 4096]
        and result["srgb"]
        and overrides.enable_texture_overrides
        and result["texture"] == "/Game/Anna/C1/T_Anna_C1_D.T_Anna_C1_D"
        and settings.texture_material_overrides.texture_overrides.face[
            u.FaceTextureType.BASECOLOR
        ]
        != texture
    ):
        raise RuntimeError("Reload verification failed")
    print("C1CHECK", result["copy"], result["texture"], result["size"], result["srgb"])
    (root / "verified.json").write_text(json.dumps(result, indent=2))

full = "/Game/Anna/C1/MHC_Anna_C1_Full"
if lib.does_asset_exist(full):
    actor = lib.load_asset(full)
    override = actor.get_editor_property("skin_settings").texture_material_overrides
    texture = override.texture_overrides.face[u.FaceTextureType.BASECOLOR]
    report = {
        "path": actor.get_path_name(),
        "blendshapes": actor.get_editor_property("has_face_dna_blendshapes"),
        "sources": actor.get_editor_property("has_high_resolution_textures"),
        "override": override.enable_texture_overrides,
        "texture": texture.get_path_name(),
    }
    print("C1CHECK Full", report)
    (root / "full.json").write_text(json.dumps(report, indent=2))
    if not (
        report["blendshapes"]
        and report["sources"]
        and report["override"]
        and report["texture"] == result["texture"]
    ):
        raise RuntimeError("Full Rig, sources or override missing")

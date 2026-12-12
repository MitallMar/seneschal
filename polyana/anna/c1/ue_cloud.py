"""Only after explicit approval for MetaHuman Cloud. Operates on a separate C1 copy."""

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
src = "/Game/Anna/C1/MHC_Anna_C1"
dst = "/Game/Anna/C1/MHC_Anna_C1_Full"
if not sub:
    raise RuntimeError("MetaHuman subsystem is unavailable")
if lib.does_asset_exist(dst):
    actor = lib.load_asset(dst)
else:
    actor = lib.duplicate_asset(src, dst)
if (
    not isinstance(actor, u.MetaHumanCharacter)
    or actor.get_path_name().split(".")[0] != dst
):
    raise TypeError("Invalid staging copy")


def validate_color():
    override = actor.get_editor_property("skin_settings").texture_material_overrides
    texture = override.texture_overrides.face[u.FaceTextureType.BASECOLOR]
    if not override.enable_texture_overrides or texture.get_name() != "T_Anna_C1_D":
        raise RuntimeError("Expected D override")


def save():
    validate_color()
    if not lib.save_loaded_asset(actor, only_if_is_dirty=False):
        raise RuntimeError("Save failed")


def rigged():
    return str(actor.get_editor_property("has_face_dna_blendshapes")).lower() == "true"


validate_color()
print(
    "C1CHECK before",
    rigged(),
    actor.get_editor_property("has_high_resolution_textures"),
)
if not sub.try_add_object_to_edit(actor):
    raise RuntimeError("Cannot edit staged character")
try:
    if not rigged():
        request = u.MetaHumanCharacterAutoRiggingRequestParams()
        request.blocking = True
        request.report_progress = False
        request.rig_type = u.MetaHumanRigType.JOINTS_AND_BLEND_SHAPES
        print("C1CHECK requesting full rig")
        sub.request_auto_rigging(actor, request)
        if not rigged():
            raise RuntimeError("No facial blendshapes returned from Full Rig")
        save()
    if not actor.get_editor_property("has_high_resolution_textures"):
        request = u.MetaHumanCharacterTextureRequestParams()
        request.blocking = True
        request.report_progress = False
        print("C1CHECK requesting texture sources")
        sub.request_texture_sources(actor, request)
        if not actor.get_editor_property("has_high_resolution_textures"):
            raise RuntimeError("Texture source request incomplete")
        save()
finally:
    if sub.is_object_added_for_editing(actor):
        sub.remove_object_to_edit(actor)
print(
    "C1CHECK after", rigged(), actor.get_editor_property("has_high_resolution_textures")
)

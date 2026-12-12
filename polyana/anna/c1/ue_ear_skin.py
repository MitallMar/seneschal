"""Apply a local rest-space colour layer to a duplicated skin master in UE 5.9."""

import re
import runpy
import traceback
from pathlib import Path

import unreal as u

a = Path("C:/Polyana/00/03_Codex/Anna_C1")
p = a / "cache/f6skin"
cmd = u.SystemLibrary.get_command_line()
run = re.search(r"-C1Trait=(\w+)", cmd)[1]
lib = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary
folder = "/Game/Anna/EarSkin"
src = "/Game/MetaHumans/Common/Lookdev_UHM/Skin/Materials/M_skin_unified_baked"
dest = folder + "/M_F6_Surface"
mi = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/Materials/MI_Face_Skin_Baked_LOD0"


def import_map(name, ext):
    path = folder + "/" + name
    if not lib.does_asset_exist(path):
        task = u.AssetImportTask()
        for k, v in {
            "automated": True,
            "filename": str(p / (name + ext)),
            "destination_path": folder,
            "destination_name": name,
            "save": False,
            "replace_existing": False,
            "async_": False,
        }.items():
            task.set_editor_property(k, v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        assert task.imported_object_paths
        t = lib.load_asset(path)
        if ext == ".exr":
            t.set_editor_property("srgb", False)
            t.set_editor_property(
                "compression_settings", u.TextureCompressionSettings.TC_HDR
            )
            t.set_editor_property(
                "mip_gen_settings", u.TextureMipGenSettings.TMGS_NO_MIPMAPS
            )
            t.set_editor_property("never_stream", True)
        assert lib.save_loaded_asset(t, False)
    t = lib.load_asset(path)
    print(
        "EAR tex",
        t,
        t.get_editor_property("compression_settings"),
        t.get_editor_property("srgb"),
    )
    return t


def setup():
    assert "-RenderOffscreen" in cmd and "-C1Skin" in cmd and "-unattended" in cmd
    guard = runpy.run_path(
        str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
    )["require_copy"]
    for prefix, paths in [
        (folder, [dest, folder + "/T_EarPoint", folder + "/T_EarPores"]),
        (mi.rsplit("/", 1)[0], [mi]),
    ]:
        guard(
            a / "UE59_F6/AnnaC1.uproject",
            a / "UE59_F6Skin/AnnaC1.uproject",
            "5.9",
            prefix,
            paths,
        )
    parent = lib.load_asset(src)
    child = lib.load_asset(mi)
    if "-ReviseLayer" in cmd:
        mat = lib.load_asset(dest)
        assert child.get_editor_property("parent") == mat
        (shader,) = [
            n
            for n in mel.get_material_expressions(mat)
            if isinstance(n, u.MaterialExpressionCustom)
            and n.get_editor_property("description") == "Ear skin in sculpt space"
        ]
        shader.modify()
        shader.set_editor_property("code", (p / "ear_skin.hlsl").read_text())
        mel.recompile_material(mat)
        assert not mel.get_material_error_expressions(mat)
        assert lib.save_loaded_asset(mat, False)
        print("C1CHECK done", run)
        return
    assert child.get_editor_property("parent") == parent
    point = import_map("T_EarPoint", ".exr")
    donor = import_map("T_EarPores", ".png")
    assert not lib.does_asset_exist(dest)
    mat = lib.duplicate_asset(src, dest)
    assert mat and mat.get_path_name().split(".")[0] == dest

    def fn(name):
        (x,) = [
            x
            for x in mel.get_material_expressions(mat)
            if isinstance(x, u.MaterialExpressionMaterialFunctionCall)
            and x.get_editor_property("material_function").get_name() == name
        ]
        return x

    first = fn("MF_skin_microSkinDetails")
    last = fn("MF_skin_mipmapAdjustments")
    assert mel.get_inputs_for_material_expression(mat, last)[0] == first
    x, y = mel.get_material_expression_node_position(first)

    def create(cls, dx, dy):
        return mel.create_material_expression(mat, cls, x + dx, y + dy)

    def link(a, b, i="", o=""):
        assert mel.connect_material_expressions(a, o, b, i), (a, o, b, i)

    split = create(u.MaterialExpressionBreakMaterialAttributes, 0, 1100)
    join = create(u.MaterialExpressionSetMaterialAttributes, 1300, 800)
    guid = u.Guid()
    guid.import_text("69B8D33616ED4D499AA497292F050F7A")
    print("EAR guid", guid)
    join.set_editor_property("attribute_set_types", [guid])
    pins = list(mel.get_material_expression_input_names(join))
    outs = list(mel.get_material_expression_output_names(split))
    print("EAR pins", pins, outs)
    assert len(pins) == 2 and len(outs) > 5
    link(first, split, "", "Result")
    link(first, join, pins[0], "Result")
    shader = create(u.MaterialExpressionCustom, 900, 1180)
    shader.set_editor_property("description", "Ear skin in sculpt space")
    shader.set_editor_property("code", (p / "ear_skin.hlsl").read_text())
    inputs = []
    for label in ["Col", "UV", "Coords", "Pores", "Strength"]:
        v = u.CustomInput()
        v.set_editor_property("input_name", label)
        inputs.append(v)
    shader.set_editor_property("inputs", inputs)
    print(
        "EAR custom",
        mel.get_material_expression_input_names(shader),
        mel.get_material_expression_output_names(shader),
    )
    link(split, shader, "Col", outs[0])
    link(create(u.MaterialExpressionTextureCoordinate, 400, 1190), shader, "UV")
    for idx, (tex, label, kind) in enumerate(
        [
            (point, "Coords", u.MaterialSamplerType.SAMPLERTYPE_LINEAR_COLOR),
            (donor, "Pores", u.MaterialSamplerType.SAMPLERTYPE_COLOR),
        ]
    ):
        node = create(u.MaterialExpressionTextureObject, 400, 1400 + idx * 320)
        node.set_editor_property("texture", tex)
        node.set_editor_property("sampler_type", kind)
        link(node, shader, label)
    val = create(u.MaterialExpressionScalarParameter, 400, 2090)
    val.set_editor_property("parameter_name", "Ear Skin")
    val.set_editor_property("default_value", 1.0)
    link(val, shader, "Strength")
    link(shader, join, pins[1])
    link(join, last, "Material Attributes")
    print("EAR linked", mel.get_inputs_for_material_expression(mat, last))
    mel.recompile_material(mat)
    assert not mel.get_material_error_expressions(mat)
    assert lib.save_loaded_asset(mat, False)
    child.modify()
    mel.set_material_instance_parent(child, mat)
    mel.update_material_instance(child)
    assert child.get_editor_property("parent") == mat
    assert lib.save_loaded_asset(child, False)
    print("C1CHECK done", run)


try:
    setup()
except Exception:  # noqa: BLE001 - record the full failure before worker exit
    u.log_error(traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()

"""Inventory skin material wiring in the isolated editor."""

import json
from pathlib import Path

import unreal as u

a = Path("C:/Polyana/00/03_Codex/Anna_C1")
assert (
    Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
    == a / "UE59_F6Skin"
)
assert "-RenderOffscreen" in u.SystemLibrary.get_command_line()
mel = u.MaterialEditingLibrary
folder = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/Materials/MI_Face_Skin_Baked_LOD"


def name(n):
    return n.get_name() if n else ""


for s in ("0", "1", "2", "3", "4", "5to7"):
    mi = u.load_asset(folder + s)
    print("PARENT", s, mi.get_editor_property("parent").get_path_name())
m = u.load_asset(
    "/Game/MetaHumans/Common/Lookdev_UHM/Skin/Materials/M_skin_unified_baked"
)
for k in [
    "MP_BASE_COLOR",
    "MP_NORMAL",
    "MP_MATERIAL_ATTRIBUTES",
    "MP_ROUGHNESS",
    "MP_FRONT_MATERIAL",
]:
    try:
        prop = getattr(u.MaterialProperty, k)
        print(
            "PIN",
            k,
            name(mel.get_material_property_input_node(m, prop)),
            mel.get_material_property_input_node_output_name(m, prop),
        )
    except AttributeError as e:
        print(e)
for n in mel.get_material_expressions(m):
    info = []
    for field in ("material_function", "parameter_name", "desc"):
        if hasattr(n, field):
            info.append(str(n.get_editor_property(field)))
    data = list(
        zip(
            mel.get_material_expression_input_names(n),
            map(name, mel.get_inputs_for_material_expression(m, n)),
            mel.get_input_node_output_names_for_material_expression(n),
        )
    )
    print("NODE", json.dumps([name(n), info, data]))
print("C1CHECK done graph")
u.SystemLibrary.quit_editor()

"""Apply the 88% study to the copied skin instances after assembly."""

from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59_Lids"
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Expected UE59_Lids copy")
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
tex = lib.load_asset("/Game/Anna/Lids/T_Lids_1")
original = lib.load_asset(base + "Baked/T_Head_BC")
if not isinstance(tex, u.Texture2D) or not original:
    raise RuntimeError("Texture missing")
key = "Basecolor Baked"
materials = [
    lib.load_asset(base + "Materials/MI_Face_Skin_Baked_LOD" + lod)
    for lod in ("0", "1", "2", "3", "4", "5to7")
]


def get(m):
    return mel.get_material_instance_texture_parameter_value(m, key)


if not all(m and get(m) in (original, tex) for m in materials):
    raise RuntimeError("Unexpected material state")
for m in materials:
    if get(m) != tex:
        m.modify()
        if not mel.set_material_instance_texture_parameter_value(m, key, tex):
            raise RuntimeError("Set failed")
        mel.update_material_instance(m)
        if get(m) != tex or not lib.save_loaded_asset(m, only_if_is_dirty=False):
            raise RuntimeError("Save failed")
    print("C1CHECK saved", m.get_name(), get(m).get_name())
print("C1CHECK done")

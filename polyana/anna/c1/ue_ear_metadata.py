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

sk = mesh.get_editor_property("skeleton")
assert sk.get_path_name().startswith("/Game/MetaHumans/Common/Face/")
a = u.AnimationLibrary
print("C1CHECK api", sk, [x for x in dir(a) if "meta" in x or "morph" in x])
name = "AnnaElf"
assert name in map(str, mesh.get_all_morph_target_names())
sk.modify()
print("C1CHECK add", a.add_curve_meta_data(sk, name, False))
a.set_curve_meta_data_morph_target(sk, name, True)
assert a.get_curve_meta_data_morph_target(sk, name)
if not lib.save_loaded_asset(sk, False):
    raise RuntimeError("save")
print("C1CHECK done")

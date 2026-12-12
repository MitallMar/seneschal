"""Link independent baked eye materials to the two slots of the copied mesh."""

from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59_Eyes"
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("Only in UE59_Eyes 5.9")
out = root.parent / "cache/eyes"
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
mesh = lib.load_asset(base + "SKM_MHC_Anna_C1_Full_FaceMesh")

target = "/Game/Anna/Eyes/"
tex = lib.load_asset(target + "T_AnnaIris_5")
slots = list(mesh.get_editor_property("materials"))
if not tex or any(lib.does_asset_exist(target + "MI_Anna_" + s) for s in "LR"):
    raise RuntimeError("Run once, after staging in a fresh copy")
for index, side, rotation in [(3, "L", 0.009), (4, "R", -0.009)]:
    path = base + "Materials/MI_Eye" + side + "_Baked"
    source = lib.load_asset(path)
    assert slots[index].get_editor_property("material_interface") == source
    m = lib.duplicate_asset(path, target + "MI_Anna_" + side)
    assert m and m != source
    m.modify()
    if not mel.set_material_instance_texture_parameter_value(
        m, "Iris Basecolor Baked", tex
    ):
        raise RuntimeError("Iris slot")
    for k, v in [
        ("Iris Rotation", rotation),
        ("Pupil Dilation", 1.0),
        ("Cornea Size", 0.2),
    ]:
        if not mel.set_material_instance_scalar_parameter_value(m, k, v):
            raise RuntimeError(k)
    mel.update_material_instance(m)
    if not lib.save_loaded_asset(m, False):
        raise RuntimeError("Material save")
    slots[index].set_editor_property("material_interface", m)
    print("C1CHECK saved", m.get_path_name())
mesh.modify()
mesh.set_editor_property("materials", slots)
if not lib.save_loaded_asset(mesh, False):
    raise RuntimeError("Mesh save")
print("C1CHECK done")

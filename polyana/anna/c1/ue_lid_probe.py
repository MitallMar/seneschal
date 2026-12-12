"""Read the skin slots and export a reference of the actual baked color."""

from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if root.name != "UE59" or root.parent.name != "Anna_C1":
    raise RuntimeError("Test project only")
folder = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
mat = u.load_asset(folder + "Materials/MI_Face_Skin_Baked_LOD0")
for k in mel.get_texture_parameter_names(mat):
    tex = mel.get_material_instance_texture_parameter_value(mat, k)
    if tex and tex.get_name() == "T_Head_BC":
        print("C1CHECK texture", k, tex.get_path_name())
mesh = u.load_asset(folder + "SKM_MHC_Anna_C1_Full_FaceMesh")
if mesh:
    for i, slot in enumerate(mesh.get_editor_property("materials")):
        print(
            "SLOT_C1",
            i,
            slot.get_editor_property("material_slot_name"),
            slot.get_editor_property("material_interface").get_name(),
        )
tex = u.load_asset(folder + "Baked/T_Head_BC")
dest = root.parent / "cache/lids"
dest.mkdir(exist_ok=True)
task = u.AssetExportTask()
task.object = tex
task.automated = True
task.prompt = False
task.replace_identical = True
task.filename = str(dest / "T_Head_BC.png")
if not u.Exporter.run_asset_export_task(task):
    raise RuntimeError("Export failed")
print("C1CHECK", task.filename)

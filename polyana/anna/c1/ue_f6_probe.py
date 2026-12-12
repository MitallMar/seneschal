"""Inventory active skin channels in the independent detail study."""

import runpy
from pathlib import Path

import unreal as u

a = Path("C:/Polyana/00/03_Codex/Anna_C1")
folder = "/Game/MetaHumans/MHC_Anna_C1_Full/Face"
m = u.MaterialEditingLibrary
guard = runpy.run_path(
    str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
)["require_copy"]
assert "-RenderOffscreen" in u.SystemLibrary.get_command_line()
seen = set()
for suffix in ("0", "1", "2", "3", "4", "5to7"):
    path = folder + "/Materials/MI_Face_Skin_Baked_LOD" + suffix
    guard(
        a / "UE59_F6/AnnaC1.uproject",
        a / "UE59_F6Skin/AnnaC1.uproject",
        "5.9",
        folder,
        [path],
    )
    mat = u.load_asset(path)
    for param in m.get_texture_parameter_names(mat):
        tex = m.get_material_instance_texture_parameter_value(mat, param)
        if not tex or not isinstance(tex, u.Texture2D):
            continue
        print(
            "F6MAP",
            suffix,
            param,
            tex.get_path_name(),
            tex.blueprint_get_size_x(),
            tex.get_editor_property("compression_settings"),
            tex.get_editor_property("srgb"),
        )
        if tex.get_name() in ("T_Head_N", "T_Head_SRMF") and tex.get_name() not in seen:
            seen.add(tex.get_name())
            task = u.AssetExportTask()
            task.object = tex
            task.automated = True
            task.prompt = False
            task.replace_identical = False
            task.filename = str(a / "cache/f6skin" / (tex.get_name() + ".png"))
            print("F6EXPORT", task.filename, u.Exporter.run_asset_export_task(task))
print("C1CHECK done probe")
u.SystemLibrary.quit_editor()

"""One-shot writer for the isolated F6 copy of UE59_Nose."""

import json
import re
import runpy
import traceback
from pathlib import Path

import unreal as u

base = Path("C:/Polyana/00/03_Codex/Anna_C1")
p = base / "cache/f6"
cmd = u.SystemLibrary.get_command_line()
run = re.search(r"-C1Trait=(\w+)", cmd)[1]
lib = u.EditorAssetLibrary
folder = "/Game/MetaHumans/MHC_Anna_C1_Full/Face"
meshpath = folder + "/SKM_MHC_Anna_C1_Full_FaceMesh"
skin = [
    folder + "/Materials/MI_Face_Skin_Baked_LOD" + i
    for i in ("0", "1", "2", "3", "4", "5to7")
]
tex = "/Game/Anna/F6/T_F6"


def load(path):
    obj = lib.load_asset(path)
    assert obj and obj.get_path_name().split(".")[0] == path
    return obj


def execute():
    assert all(v in cmd for v in ("-RenderOffscreen", "-unattended", "-C1F6"))
    guard = runpy.run_path(
        str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
    )["require_copy"]
    for prefix, paths in [(folder, [meshpath] + skin), ("/Game/Anna/F6", [tex])]:
        print(
            "C1CHECK",
            guard(
                base / "UE59_Nose/AnnaC1.uproject",
                base / "UE59_F6/AnnaC1.uproject",
                "5.9",
                prefix,
                paths,
            ),
        )
    mesh = load(meshpath)
    names = set(json.loads((p.parent / "amber/original_morphs.json").read_text())) | {
        "AnnaElf"
    }
    bp = load(folder + "/ABP_Anna_Trait").generated_class()

    def check():
        assert set(map(str, mesh.get_all_morph_target_names())) == names
        assert mesh.get_editor_property("post_process_anim_blueprint") == bp

    check()
    mel = u.MaterialEditingLibrary
    key = "Basecolor Baked"
    mats = [load(m) for m in skin]
    assert all(
        mel.get_material_instance_texture_parameter_value(m, key)
        == load("/Game/Anna/Nose/T_Ala_88")
        for m in mats
    )
    assert ("-WriteShape" in cmd) != ("-WriteSkin" in cmd)
    if "-WriteShape" in cmd:
        utils = u.GeometryScript_AssetUtils
        for lod in range(8):
            read = u.GeometryScriptMeshReadLOD()
            read.set_editor_property("lod_index", lod)
            dm, res = utils.copy_mesh_from_skeletal_mesh(
                mesh, u.DynamicMesh(), u.GeometryScriptCopyMeshFromAssetOptions(), read
            )
            assert res == u.GeometryScriptOutcomePins.SUCCESS
            ref = json.loads((p.parent / f"honey/verts{lod}.json").read_text())
            assert dm.get_vertex_count() == len(ref)
            data = json.loads((p / f"ear{lod}.json").read_text())
            for i, xyz in enumerate(ref):
                pos, ok = dm.get_vertex_position(i)
                assert (
                    ok and max(abs(x - y) for x, y in zip(pos.to_tuple(), xyz)) < 0.0001
                )
                if str(i) in data:
                    _, ok = dm.set_vertex_position(
                        i, pos + u.Vector(*data[str(i)]), True
                    )
                    assert ok
            opt = u.GeometryScriptCopyMorphTargetToAssetOptions()
            dm.recompute_normals(u.GeometryScriptCalculateNormalsOptions())
            opt.set_editor_property("copy_normals", True)
            opt.set_editor_property("overwrite_existing_target", True)
            opt.set_editor_property("defer_mesh_post_edit_change", lod < 7)
            write = u.GeometryScriptMeshWriteLOD()
            write.set_editor_property("lod_index", lod)
            _, res = utils.copy_morph_target_to_skeletal_mesh(
                dm, mesh, "AnnaElf", opt, write
            )
            print("C1CHECK morph", lod, res, len(data))
            assert res == u.GeometryScriptOutcomePins.SUCCESS
        check()
        assert lib.save_loaded_asset(mesh, False)
    else:
        assert not lib.does_asset_exist(tex)
        task = u.AssetImportTask()
        for k, v in {
            "automated": True,
            "filename": str(p / "T_F6.png"),
            "destination_path": "/Game/Anna/F6",
            "destination_name": "T_F6",
            "save": True,
            "replace_existing": False,
            "async_": False,
        }.items():
            task.set_editor_property(k, v)
        u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
        t = load(tex)
        assert task.imported_object_paths and t.get_editor_property("srgb")
        assert t.blueprint_get_size_x() == t.blueprint_get_size_y() == 2048
        for m in mats:
            m.modify()
            assert mel.set_material_instance_texture_parameter_value(m, key, t)
            mel.update_material_instance(m)
            assert mel.get_material_instance_texture_parameter_value(m, key) == t
            assert lib.save_loaded_asset(m, False)
    print("C1CHECK done", run)


try:
    execute()
except Exception:  # noqa: BLE001 - record failure before terminating this worker
    u.log_error(traceback.format_exc())
finally:
    u.SystemLibrary.quit_editor()

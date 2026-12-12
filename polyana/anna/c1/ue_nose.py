"""Isolated alar base-colour test. Only use in a dedicated offscreen editor."""

import json
import math
import re
import runpy
import traceback
from pathlib import Path

import unreal as u

base = Path("C:/Polyana/00/03_Codex/Anna_C1")
cmd = u.SystemLibrary.get_command_line()
run = re.search(r"-C1Nose=(\w+)", cmd)[1]
assert "-RenderOffscreen" in cmd and "-unattended" in cmd
out = base / "cache/nose" / run
root = base / "UE59_Nose"
texdir = "/Game/Anna/Nose"
mats = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/Materials"
skins = [
    mats + "/MI_Face_Skin_Baked_LOD" + i for i in ("0", "1", "2", "3", "4", "5to7")
]
tex = {n: texdir + "/T_Ala_" + str(n) for n in (65, 88, 100)}
old = "/Game/Anna/Lids/T_Lids_1"
guard = runpy.run_path(
    str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
)["require_copy"]
for prefix, paths in [(texdir, list(tex.values())), (mats, skins)]:
    print(
        "C1CHECK",
        guard(
            base / "UE59_Trait/AnnaC1.uproject",
            root / "AnnaC1.uproject",
            "5.9",
            prefix,
            paths,
        ),
    )
out.mkdir()
lib = u.EditorAssetLibrary
mel = u.MaterialEditingLibrary
key = "Basecolor Baked"


def load(path):
    asset = lib.load_asset(path)
    assert asset and asset.get_path_name() == path + "." + path.split("/")[-1], path
    return asset


def execute():
    for _ in range(12):
        yield
    stage = "-AlaStage" in cmd
    apply = re.search(r"-AlaApply=(65|88|100)\b", cmd)
    final = re.search(r"-AlaFinal=(65|88|100)\b", cmd)
    assert sum(map(bool, (stage, apply, final))) <= 1
    expected = load(tex[int(final[1])] if final else old)
    if apply and "-AlaFrom100" in cmd:
        expected = load(tex[100])
    materials = [load(p) for p in skins]
    assert all(
        mel.get_material_instance_texture_parameter_value(m, key) == expected
        for m in materials
    )
    print("C1CHECK base", len(materials), expected.get_path_name())
    if stage:
        for path in tex.values():
            assert not lib.does_asset_exist(path)
            name = path.split("/")[-1]
            task = u.AssetImportTask()
            for k, v in {
                "automated": True,
                "filename": str(out.parent / (name + ".png")),
                "destination_path": texdir,
                "destination_name": name,
                "save": True,
                "replace_existing": False,
                "async_": False,
            }.items():
                task.set_editor_property(k, v)
            u.AssetToolsHelpers.get_asset_tools().import_asset_tasks([task])
            assert task.imported_object_paths and load(path).get_editor_property("srgb")
    if apply:
        winner = load(tex[int(apply[1])])
        for m in materials:
            m.modify()
            assert mel.set_material_instance_texture_parameter_value(m, key, winner)
            mel.update_material_instance(m)
            assert mel.get_material_instance_texture_parameter_value(m, key) == winner
            assert lib.save_loaded_asset(m, False)
        print("C1CHECK done", run)
        return
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(
        "/Game/Tests/L_Anna_C1"
    )
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    (actor,) = [
        a for a in tools.get_all_level_actors() if "BP_MHC_Anna_C1_Full" in a.get_name()
    ]
    (face,) = [
        c
        for c in actor.get_components_by_class(u.SkeletalMeshComponent)
        if c.get_name() == "Face"
    ]
    assert face.get_skeletal_mesh_asset() == load(
        "/Game/MetaHumans/MHC_Anna_C1_Full/Face/SKM_MHC_Anna_C1_Full_FaceMesh"
    )
    face.set_update_animation_in_editor(True)
    face.set_forced_lod(1)
    player = u.LevelSequenceEditorBlueprintLibrary
    seq = load("/Game/Tests/LS_Anna_Amber")
    (track,) = [
        t
        for b in seq.get_bindings()
        for t in b.get_tracks()
        if isinstance(t, u.MovieSceneSkeletalAnimationTrack)
    ]
    (sec,) = track.get_sections()
    extra = track.add_section()
    extra.set_range(360, 363)
    extra.set_editor_property("params", sec.get_editor_property("params"))
    seq.set_playback_end(363)
    player.open_level_sequence(seq)
    for _ in range(18):
        yield
    player.refresh_current_level_sequence()
    camera = tools.spawn_actor_from_class(
        u.SceneCapture2D, u.Vector(0, 106, 656), u.Rotator(yaw=-90), transient=True
    )
    cc = camera.capture_component2d
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("fov_angle", 3.9)
    target = u.RenderingLibrary.create_render_target2d(
        world, 1200, 600, u.TextureRenderTargetFormat.RTF_RGBA8_SRGB
    )
    cc.set_editor_property("texture_target", target)
    skin = (
        face.create_dynamic_material_instance(0, face.get_material(0))
        if not final
        else None
    )
    tests = (
        [("saved", expected)]
        if final
        else [
            ("before", expected),
            *((str(i), load(t)) for i, t in tex.items()),
            ("repeat", expected),
        ]
    )
    log = []
    for label, texture in tests:
        if skin:
            skin.set_texture_parameter_value(key, texture)
        for _ in range(150 if not log else 42):
            yield
        assert texture.blueprint_get_size_x() == texture.blueprint_get_size_y() == 2048
        print("C1CHECK texture", label, texture.get_path_name())
        for frame in (0, 180):
            player.set_current_time(361)
            yield
            player.set_current_time(frame)
            for _ in range(10):
                yield
            inst = face.get_anim_instance()
            smile = inst.get_curve_value("ctrl_expressions_mouthcornerpulll")
            assert (smile > 0.6) == (frame == 180) and inst.get_curve_value(
                "AnnaElf"
            ) == 1
            for angle in (0, -35, 35):
                aim = u.Vector(0, 12, 656.4)
                rad = math.radians(angle)
                pos = aim + u.Vector(100 * math.sin(rad), 100 * math.cos(rad), -6)
                camera.set_actor_location_and_rotation(
                    pos, u.MathLibrary.find_look_at_rotation(pos, aim), False, False
                )
                for mode in ("SCS_BASE_COLOR", "SCS_FINAL_COLOR_LDR", "SCS_NORMAL"):
                    if mode == "SCS_NORMAL" and (
                        angle or label in ("65", "88", "repeat")
                    ):
                        continue
                    cc.set_editor_property(
                        "capture_source", getattr(u.SceneCaptureSource, mode)
                    )
                    for _ in range(5):
                        yield
                    cc.capture_scene()
                    yield
                    yield
                    path = out / f"{label}_{frame}_{angle}_{mode}.png"
                    u.RenderingLibrary.export_render_target(
                        world, target, str(out), path.name
                    )
                    raw = path.read_bytes()
                    end = b"IEND\xaeB\x60\x82"
                    path.write_bytes(raw[: raw.index(end) + len(end)])
                    log.append(
                        [
                            path.name,
                            smile,
                            face.get_predicted_lod_level(),
                            texture.get_path_name(),
                        ]
                    )
    cc.set_editor_property("texture_target", None)
    player.close_level_sequence()
    (out / "shots.json").write_text(json.dumps(log, indent=2))
    print("C1CHECK done", run)


work = execute()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001 - record failure before exiting this worker
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)

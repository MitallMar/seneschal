"""PIE at real camera distances, followed by forced close views. No asset saves."""

import json
import re
import runpy
import traceback
from pathlib import Path

import unreal as u

base = Path("C:/Polyana/00/03_Codex/Anna_C1")
cmd = u.SystemLibrary.get_command_line()
run = re.search(r"-C1Trait=(\w+)", cmd)[1]
assert "-RenderOffscreen" in cmd and "-unattended" in cmd
lab = "-C1Lab" in cmd
f6 = "-C1F6" in cmd
detail = "-C1Skin" in cmd
root = base / (
    ("UE59_F6Skin" if detail else "UE59_F6" if f6 else "UE59_Trait")
    + ("Lab" if lab else "")
)
folder = "/Game/MetaHumans/MHC_Anna_C1_Full/Face"
mesh_path = folder + "/SKM_MHC_Anna_C1_Full_FaceMesh"
guard = runpy.run_path(
    str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
)["require_copy"]
print(
    "C1CHECK",
    guard(
        base
        / ("UE59_F6" if detail else "UE59_Nose" if f6 else "UE59_Honey")
        / "AnnaC1.uproject",
        root / "AnnaC1.uproject",
        "5.9",
        folder,
        [mesh_path],
    ),
)
out = base / ("cache/f6skin" if detail else "cache/f6" if f6 else "cache/trait") / run
out.mkdir()
level = u.get_editor_subsystem(u.LevelEditorSubsystem)


def wait(n):
    for _ in range(n):
        yield


def play():
    yield from wait(14)
    assert level.load_level("/Game/Tests/L_Anna_C1")
    original = u.EditorAssetLibrary.load_asset(
        "/Game/MetaHumans/Common/Face/ABP_Face_PostProcess"
    )
    assert (
        original.get_path_name()
        == "/Game/MetaHumans/Common/Face/ABP_Face_PostProcess.ABP_Face_PostProcess"
    )
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    camera = tools.spawn_actor_from_class(
        u.CameraActor, u.Vector(0, 106, 660), u.Rotator(yaw=-90)
    )
    camera.tags = ["C1Distance"]
    c = camera.camera_component
    c.set_field_of_view(22.0)
    c.set_editor_property("constrain_aspect_ratio", False)
    yield from wait(20)
    level.editor_request_begin_play()
    for _ in range(500):
        yield
        if level.is_in_play_in_editor():
            world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
            if world and u.GameplayStatics.get_player_controller(world, 0):
                break
    else:
        raise RuntimeError("PIE timeout")
    print("C1CHECK game", world.get_path_name())
    assert "UEDPIE" in world.get_path_name()
    pc = u.GameplayStatics.get_player_controller(world, 0)
    (cam,) = u.GameplayStatics.get_all_actors_with_tag(world, "C1Distance")
    pc.set_view_target_with_blend(cam, 0)
    actors = u.GameplayStatics.get_all_actors_of_class(world, u.Actor)
    (actor,) = [a for a in actors if "BP_MHC_Anna_C1_Full" in a.get_name()]
    (face,) = [
        x
        for x in actor.get_components_by_class(u.SkeletalMeshComponent)
        if x.get_name() == "Face"
    ]
    assert face.get_skeletal_mesh_asset().get_path_name().split(".")[0] == mesh_path
    (sync,) = [
        x
        for x in actor.get_components_by_class(u.ActorComponent)
        if x.get_class().get_name() == "LODSyncComponent"
    ]
    print(
        "C1CHECK sync",
        sync.forced_lod,
        sync.min_lod,
        sync.num_lods,
        face.get_forced_lod(),
        face.post_process_anim_bplod_threshold,
        face.sync_attach_parent_lod,
        sync.get_editor_property("custom_lod_mapping"),
        sync.get_editor_property("components_to_sync"),
    )

    def console(command):
        u.SystemLibrary.execute_console_command(world, command, pc)

    console("DisableAllScreenMessages")
    console("r.ScreenPercentage 100")
    yield from wait(110)
    manager = u.GameplayStatics.get_player_camera_manager(world, 0)
    rows = []

    def photo(label):
        path = out / (label + ".png")
        assert not path.exists()
        if detail:
            # Slate can advance while PIE is paused. Wait for the game camera and render state.
            target_y = cam.get_actor_location().y
            start = u.GameplayStatics.get_time_seconds(world)
            for _ in range(3000):
                yield
                if abs(manager.get_camera_location().y - target_y) > 0.01:
                    continue
                if u.GameplayStatics.get_time_seconds(world) - start < 0.1:
                    continue
                if (
                    sync.forced_lod >= 0
                    and face.get_predicted_lod_level() != sync.forced_lod
                ):
                    continue
                break
            else:
                raise RuntimeError("PIE did not settle on " + label)
        post = face.get_post_process_instance()
        info = {
            "name": label,
            "cm": manager.get_camera_location().to_tuple(),
            "fov": manager.get_fov_angle(),
            "forced": sync.forced_lod,
            "component": face.get_forced_lod(),
            "predict": face.get_predicted_lod_level(),
            "curve": post.get_curve_value("AnnaElf") if post else None,
            "render": list(u.AnnaLabLibrary.sample_face(face)) if lab else None,
        }
        print("C1CHECK view", info)
        console("shot -nosuffix filename=" + path.as_posix())
        for attempt in range(1200 if detail else 150):
            yield
            if path.exists() and path.stat().st_size > 1000:
                break
            if detail and attempt in (250, 600, 950) and not path.exists():
                console("shot -nosuffix filename=" + path.as_posix())
        else:
            raise RuntimeError("Missing game screenshot " + str(path))
        info["after"] = face.get_predicted_lod_level()
        info["render_after"] = list(u.AnnaLabLibrary.sample_face(face)) if lab else None
        rows.append(info)
        (out / "lod.json").write_text(json.dumps(rows, indent=2))

    sync.forced_lod = -1
    console("viewmode lodcoloration")
    yield from wait(160)
    for d in (
        106,
        150,
        200,
        260,
        350,
        460,
        600,
        700,
        800,
        950,
        1100,
        1500,
        1750,
        2000,
        2500,
        3000,
        3250,
        3500,
        3750,
        4000,
        4250,
        4500,
        5250,
        6000,
        6500,
        106,
    ):
        cam.set_actor_location(u.Vector(0, d, 660), False, False)
        console("viewmode lodcoloration")
        yield from wait(28)
        yield from photo("auto" + str(len(rows)) + "_" + str(d))
    for lod in range(8):
        sync.forced_lod = lod
        console("viewmode lodcoloration")
        yield from wait(30)
        yield from photo("index" + str(lod))
        console("viewmode lit")
        yield from wait(28)
        yield from photo("lit" + str(lod))
    # Negative control. Switch only the in-game instance back to the original post process.
    face.set_override_post_process_anim_bp(original.generated_class(), True)
    console("viewmode lodcoloration")
    for lod in range(8):
        sync.forced_lod = lod
        yield from wait(40)
        yield from photo("base" + str(lod))
    level.editor_request_end_play()
    yield from wait(30)
    assert not level.is_in_play_in_editor()
    print("C1CHECK done", run)


work = play()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001 - log the error and shut down only this worker
        u.log_error(traceback.format_exc())
        if level.is_in_play_in_editor():
            level.editor_request_end_play()
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)

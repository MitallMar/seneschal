"""Reopen the saved C1 level and capture frames evaluated in Sequencer."""

import json
import traceback
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
cmd = u.SystemLibrary.get_command_line()
lids = "-C1Lids" in cmd
study = "-C1LidTests" in cmd
smooth = "-C1Smooth" in cmd
if (
    root.name != ("UE59_Lids" if lids else "UE59")
    or (study and not lids)
    or (lids and not smooth)
    or root.parent.name != "Anna_C1"
    or "-AnnaC1Preview" not in u.SystemLibrary.get_command_line()
):
    raise RuntimeError("Only in the dedicated preview instance")
out = root.parent / ("cache/smooth/frames" if smooth else "cache/frames")
if lids:
    out = root.parent / "cache/lids" / ("tests" if study else "frames")
out.mkdir(parents=True, exist_ok=True)


def capture():
    for _ in range(10):
        yield
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    level = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if not level.load_level("/Game/Tests/L_Anna_C1"):
        raise RuntimeError("Could not reload level")
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    actor = next(
        x for x in tools.get_all_level_actors() if "BP_MHC_Anna_C1_Full" in x.get_name()
    )
    face = next(
        x
        for x in actor.get_components_by_class(u.SkeletalMeshComponent)
        if x.get_name() == "Face"
    )
    face.set_update_animation_in_editor(True)
    face.set_forced_lod(1)
    player = u.LevelSequenceEditorBlueprintLibrary
    if smooth:
        # The extra evaluation section exists only in the unsaved render copy.
        seq = u.EditorAssetLibrary.duplicate_asset(
            "/Game/Tests/LS_Anna_Smooth", "/Game/Tests/LS_C1_RenderTemp"
        )
        track = next(
            t
            for b in seq.get_bindings()
            for t in b.get_tracks()
            if isinstance(t, u.MovieSceneSkeletalAnimationTrack)
        )
        sec = track.get_sections()[0]
        extra = track.add_section()
        extra.set_range(360, 363)
        extra.set_editor_property("params", sec.get_editor_property("params"))
        seq.set_playback_end(363)
    else:
        seq = u.load_asset("/Game/Tests/LS_C1_Test")
    player.open_level_sequence(seq)
    for _ in range(16):
        yield
    player.refresh_current_level_sequence()
    camera = tools.spawn_actor_from_class(
        u.SceneCapture2D,
        u.Vector(0.1, 118, 660),
        u.Rotator(roll=0, pitch=0, yaw=-90),
        transient=True,
    )
    cc = camera.capture_component2d
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("fov_angle", 19.7)
    cc.set_editor_property("capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    target = u.RenderingLibrary.create_render_target2d(
        world, 900, 900, u.TextureRenderTargetFormat.RTF_RGBA8_SRGB
    )
    cc.set_editor_property("texture_target", target)
    samples = []
    shots = [(None, f) for f in range(360 if smooth else 180)]
    if study:
        mat = face.get_material(0)
        if not isinstance(mat, u.MaterialInstanceDynamic):
            mat = face.create_dynamic_material_instance(0, mat)
        variants = [u.load_asset(f"/Game/Anna/Lids/T_Lids_{i}") for i in range(3)]
        shots = [(v, f) for v in range(3) for f in (0, 52, 180, 291)]
    elif lids:
        for lod in ("0", "1", "2", "3", "4", "5to7"):
            m = u.load_asset(
                "/Game/MetaHumans/MHC_Anna_C1_Full/Face/Materials/MI_Face_Skin_Baked_LOD"
                + lod
            )
            tex = (
                u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
                    m, "Basecolor Baked"
                )
            )
            print("C1CHECK saved", lod, tex.get_path_name())
            if not tex.get_path_name().startswith("/Game/Anna/Lids/"):
                raise RuntimeError("Missing lid texture")
    for index, (v, frame) in enumerate(shots):
        if study:
            mat.set_texture_parameter_value("Basecolor Baked", variants[v])
        # A non-realtime editor may cache a section's first evaluation.
        # Force a new section evaluation before sampling the requested pose.
        player.set_current_time(361 if smooth else (0 if frame >= 60 else 240))
        yield
        player.set_current_time(frame if smooth else frame * 2)
        for _ in range(130 if index == 0 else (10 if study else 2)):
            yield
        inst = face.get_anim_instance()
        smile = inst.get_curve_value("ctrl_expressions_mouthcornerpulll")
        blink = inst.get_curve_value("ctrl_expressions_eyeblinkl")
        lip = face.get_socket_location("FACIAL_L_LipCorner")
        samples.append([frame, smile, blink, lip.x, lip.y, lip.z])
        if frame % 30 == 0:
            print("C1CHECK frame", frame, smile, blink)
        if (frame == (180 if smooth else 90) and smile < 0.6) or (
            frame == (291 if smooth else 150) and blink < 0.9
        ):
            raise RuntimeError("Animation was not restored")
        cc.capture_scene()
        for _ in range(2):
            yield
        path = out / (f"v{v}_{frame:03d}.png" if study else f"{frame:03d}.png")
        u.RenderingLibrary.export_render_target(world, target, str(out), path.name)
        raw = path.read_bytes()
        iend = b"IEND\xaeB\x60\x82"
        path.write_bytes(raw[: raw.index(iend) + len(iend)])
    cc.set_editor_property("texture_target", None)
    player.close_level_sequence()
    (out / "drivers.json").write_text(json.dumps(samples))
    print("C1CHECK done")


work = capture()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001 - close the dedicated worker on failure
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)

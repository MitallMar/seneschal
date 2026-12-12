"""Test in an isolated offscreen instance. -SaveC1Stage creates a new review level."""

import json
import math
import time
import traceback
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name != "UE59"
    or root.parent.name != "Anna_C1"
    or not (root / "AnnaC1.uproject").is_file()
    or "-AnnaC1Preview" not in u.SystemLibrary.get_command_line()
):
    raise RuntimeError("Preview worker only")
out = root.parent / "results/ue"
out.mkdir(parents=True, exist_ok=True)


def note(*args):
    u.log("C1CHECK " + " ".join(str(a) for a in args))


def xyz(v):
    return [v.x, v.y, v.z]


def video_test():
    for _ in range(10):
        yield
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    persist = "-SaveC1Stage" in u.SystemLibrary.get_command_line()
    level = u.get_editor_subsystem(u.LevelEditorSubsystem)
    if persist:
        if u.EditorAssetLibrary.does_asset_exist(
            "/Game/Tests/L_Anna_C1"
        ) or u.EditorAssetLibrary.does_asset_exist("/Game/Tests/LS_C1_Test"):
            raise RuntimeError("Stage exists")
        if not level.new_level("/Game/Tests/L_Anna_C1"):
            raise RuntimeError("New level failed")
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    files = u.EditorAssetLibrary.list_assets("/Game/MetaHumans", recursive=True)
    sizes = {}
    for path in files:
        if any(
            "/Face/Baked/T_Head_" + tag + "." in path
            for tag in ("BC", "N", "SRMF", "Scatter")
        ):
            tex = u.load_asset(path)
            sizes[tex.get_name()] = [
                tex.blueprint_get_size_x(),
                tex.blueprint_get_size_y(),
            ]
    note("textures", sizes)
    (out / "sizes.json").write_text(json.dumps(sizes, indent=2))
    bps = [s for s in files if "/BP_MHC_Anna_C1_Full." in s]
    note("actor class", bps)
    bp = u.EditorAssetLibrary.load_blueprint_class(bps[0].split(".")[0])
    actor = tools.spawn_actor_from_class(bp, u.Vector(0, 0, 500))

    for location, energy, radius, col in [
        ((-45, 64, 698), 45, 17, (1, 0.89, 0.82)),
        ((58, 55, 665), 23, 21, (0.74, 0.84, 1)),
        ((44, -38, 701), 57, 14, (1, 0.86, 0.72)),
    ]:
        light = tools.spawn_actor_from_class(u.PointLight, u.Vector(*location))
        lc = light.get_component_by_class(u.PointLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_intensity(energy / 64)

        lc.set_light_color(u.LinearColor(*col, 1))
        lc.set_source_radius(radius)
    editor = u.get_editor_subsystem(u.UnrealEditorSubsystem)
    editor.set_level_viewport_camera_info(
        u.Vector(0, 36, 660), u.Rotator(roll=0, pitch=0, yaw=-90)
    )
    components = actor.get_components_by_class(u.SkeletalMeshComponent)
    note(
        "components",
        [(x.get_name(), str(x.get_skeletal_mesh_asset())) for x in components],
    )
    face = next(x for x in components if x.get_name().lower() == "face")
    for mesh in components:
        mesh.set_forced_lod(1)
    for _ in range(10):
        yield
    note("face materials", [str(x) for x in list(face.get_materials())[:3]])
    bones = [
        "head",
        "FACIAL_C_FacialRoot",
        "FACIAL_C_Nose",
        "FACIAL_L_Eye",
        "FACIAL_R_Eye",
        "FACIAL_C_Jaw",
        "FACIAL_L_LipCorner",
        "FACIAL_L_EyelidUpperA",
        "FACIAL_C_LowerLipRotation",
    ]
    bones = [b for b in bones if face.does_socket_exist(b)]

    def positions():
        return {b: xyz(face.get_socket_location(b)) for b in bones}

    info = {"bind": positions()}
    note("bones", info)
    idle = "/MetaHumanCharacter/Optional/Animation/TemplateAnimations/Technical_Loops/Idle/mhc_mh001_fmn_f_idle"
    happy = "/MetaHumanCharacter/Optional/Animation/TemplateAnimations/Expression_Loops/HappyA/mhc_mh002_fmn_f_facialloop_happy_f_s001"
    rom = "/MetaHumanCharacter/Optional/Animation/TemplateAnimations/Technical_Loops/FaceROM/mhc_mh001_fmn_rom_face"
    anims = [u.load_asset(path) for path in (idle, happy, rom)]
    skeleton = face.get_skeletal_mesh_asset().get_editor_property("skeleton")
    note("skeleton", skeleton.get_path_name())
    for anim in anims:
        source = anim.get_editor_property("skeleton")
        note("source skeleton", source.get_path_name())
        if source != skeleton and skeleton.get_path_name().startswith(
            "/Game/MetaHumans/"
        ):
            skeleton.add_compatible_skeleton(source)
    note("sequences", [(a.get_name(), a.get_play_length()) for a in anims])

    def peak(sequence, term, default):
        try:
            curves = [
                str(v)
                for v in u.AnimationLibrary.get_animation_curve_names(
                    sequence, u.RawCurveTrackTypes.RCT_FLOAT
                )
            ]
            names = [v for v in curves if term in v.lower()]
            note("curves", term, names[:6], curves[:3])
            if not names:
                return default
            t, v = u.AnimationLibrary.get_float_keys(sequence, names[0])
            return float(t[max(range(len(v)), key=lambda i: v[i])])
        except (AttributeError, TypeError, ValueError, RuntimeError) as exc:
            note("curve info", exc)
            return default

    poses = [
        ("neutral", anims[0], 0.1),
        (
            "smile",
            anims[1],
            peak(anims[1], "cornerpull", anims[1].get_play_length() * 0.5),
        ),
        ("blink", anims[2], peak(anims[2], "blink", 1.0)),
    ]
    face.set_editor_property(
        "visibility_based_anim_tick_option",
        u.VisibilityBasedAnimTickOption.ALWAYS_TICK_POSE_AND_REFRESH_BONES,
    )
    face = next(
        c
        for c in actor.get_components_by_class(u.SkeletalMeshComponent)
        if c.get_name() == "Face"
    )
    face.set_update_animation_in_editor(True)
    seq = u.AssetToolsHelpers.get_asset_tools().create_asset(
        "LS_C1_Test" if persist else "LS_C1_Temp",
        "/Game/Tests",
        u.LevelSequence,
        u.LevelSequenceFactoryNew(),
    )
    seq.set_display_rate(u.FrameRate(60, 1))
    seq.set_playback_end(360)
    parent = seq.add_possessable(actor)
    bind = seq.add_possessable(face)
    bind.set_parent(parent)
    track = bind.add_track(u.MovieSceneSkeletalAnimationTrack)
    for i, (_, anim, _) in enumerate(poses):
        section = track.add_section()
        section.set_range(i * 120, (i + 1) * 120)
        params = section.get_editor_property("params")
        params.set_editor_property("animation", anim)
        start = max(0, round(poses[i][2] * 60) - 60)
        params.set_editor_property("start_frame_offset", u.FrameNumber(start * 400))
        params.set_editor_property("force_custom_mode", True)
        section.set_editor_property("params", params)
    player = u.LevelSequenceEditorBlueprintLibrary
    player.open_level_sequence(seq)
    for _ in range(10):
        yield
    player.refresh_current_level_sequence()
    note(
        "bindings",
        seq.locate_bound_objects(parent, world),
        seq.locate_bound_objects(bind, actor),
    )
    camera = tools.spawn_actor_from_class(
        u.SceneCapture2D, u.Vector(0, 0, 500), transient=True
    )
    cc = camera.capture_component2d
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("fov_angle", 21.5)
    cc.set_editor_property("capture_source", u.SceneCaptureSource.SCS_BASE_COLOR)
    rt = u.RenderingLibrary.create_render_target2d(
        world, 1080, 1080, u.TextureRenderTargetFormat.RTF_RGBA8_SRGB
    )
    cc.set_editor_property("texture_target", rt)
    for i, (name, anim, t) in enumerate(poses):
        player.set_current_time(i * 120 + min(60, round(t * 60)))
        note("pose", name, t)
        for _ in range(16):
            yield
        if name == "neutral":
            begin = time.monotonic()
            while time.monotonic() - begin < 4:
                yield
        pts = positions()
        inst = face.get_anim_instance()
        note("animation", inst, player.get_current_time())
        note(
            "drivers",
            inst.get_curve_value("ctrl_expressions_mouthcornerpulll"),
            inst.get_curve_value("ctrl_expressions_eyeblinkl"),
        )
        info[name] = {
            "time": t,
            "positions": pts,
            "rotations": {
                b: list(face.get_socket_rotation(b).to_tuple()) for b in bones
            },
        }
        note(name, pts)
        (out / "bones.json").write_text(json.dumps(info, indent=2))
        left = face.get_socket_location("FACIAL_L_Eye")
        right = face.get_socket_location("FACIAL_R_Eye")
        across = left - right
        if not 6 < math.hypot(across.x, across.y) < 10:
            raise RuntimeError("Eye anchors invalid")
        front = u.Vector(across.y, -across.x, 0)
        front = front * (1 / max(0.01, math.hypot(front.x, front.y)))
        center = (left + right) * 0.5
        head = face.get_socket_location("head")
        if (center.x - head.x) * front.x + (center.y - head.y) * front.y < 0:
            front = front * (-1.0)
        aim = center + u.Vector(0, 0, -1.3)
        pos = aim + front * 108.0
        rot = u.MathLibrary.find_look_at_rotation(pos, aim)
        camera.set_actor_location_and_rotation(pos, rot, False, False)
        note("view", pos, rot)
        for suffix, mode in [
            ("", u.SceneCaptureSource.SCS_BASE_COLOR),
            ("_lit", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR),
        ]:
            cc.set_editor_property("capture_source", mode)
            for _ in range(3):
                cc.capture_scene()
                for _ in range(5):
                    yield
            image = out / (name + suffix + ".png")
            u.RenderingLibrary.export_render_target(world, rt, str(out), image.name)
            raw = image.read_bytes()
            iend = b"IEND\xaeB\x60\x82"
            if iend not in raw:
                raise RuntimeError("Missing IEND")
            image.write_bytes(raw[: raw.index(iend) + len(iend)])
    cc.set_editor_property("texture_target", None)
    player.close_level_sequence()
    if persist:
        tools.destroy_actor(camera)
        for _ in range(6):
            yield
        if (
            not u.EditorAssetLibrary.save_loaded_asset(skeleton, False)
            or not u.EditorAssetLibrary.save_loaded_asset(seq, False)
            or not level.save_current_level()
        ):
            raise RuntimeError("Cannot save stage")
    for path in files:
        if any(
            "/Face/Baked/T_Head_" + tag + "." in path
            for tag in ("BC", "N", "SRMF", "Scatter")
        ):
            tex = u.load_asset(path)
            sizes[tex.get_name()] = [
                tex.blueprint_get_size_x(),
                tex.blueprint_get_size_y(),
            ]
    note("textures loaded", sizes)
    (out / "sizes.json").write_text(json.dumps(sizes, indent=2))
    note("done")


work = video_test()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001 - report failure and close the isolated worker
        note(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)
note("registered")

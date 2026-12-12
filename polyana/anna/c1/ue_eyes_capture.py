"""Dedicated offscreen comparisons for the C1 eye study. Does not save level changes."""

import json
import math
import traceback
from pathlib import Path

import unreal as u

root = Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir())).resolve()
if (
    root.name not in ("UE59_Eyes", "UE59_Amber", "UE59_Honey")
    or root.parent.name != "Anna_C1"
    or not u.SystemLibrary.get_engine_version().startswith("5.9.")
):
    raise RuntimeError("C1 eye studies in 5.9 only")
out = root.parent / "cache" / root.name[5:].lower()
base = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mel = u.MaterialEditingLibrary
lib = u.EditorAssetLibrary
mesh = lib.load_asset(base + "SKM_MHC_Anna_C1_Full_FaceMesh")

cmd = u.SystemLibrary.get_command_line()
if "-AnnaC1Preview" not in cmd or "-RenderOffscreen" not in cmd:
    raise RuntimeError("Dedicated offscreen preview only")
mode = next(
    k
    for k in (
        "mesh",
        "forced",
        "sync",
        "lod",
        "elf",
        "ears",
        "before",
        "mask",
        "portrait",
        "detail",
        "color",
        "cal",
        "trial",
        "final",
        "clip",
        "audit",
        "gaze",
    )
    if "-Eyes_" + k in cmd
)
folder = out / mode
folder.mkdir(exist_ok=True)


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
    # The extra evaluation section exists only in the unsaved render copy.
    seq = u.EditorAssetLibrary.duplicate_asset(
        "/Game/Tests/LS_Anna_Gaze"
        if mode == "gaze"
        else "/Game/Tests/LS_Anna_Smooth"
        if root.name == "UE59_Eyes"
        else "/Game/Tests/LS_Anna_Amber",
        "/Game/Tests/LS_C1_RenderTemp",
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

    def target_for(w, h):
        return u.RenderingLibrary.create_render_target2d(
            world, w, h, u.TextureRenderTargetFormat.RTF_RGBA8_SRGB
        )

    if mode == "portrait":
        cc.set_editor_property("fov_angle", 16.7 if root.name == "UE59_Eyes" else 17.4)
    target = (
        target_for(1800, 1800)
        if mode == "portrait"
        else target_for(900, 900)
        if mode == "clip"
        else target_for(1800, 680)
    )
    cc.set_editor_property("texture_target", target)
    eyes = [face.get_material(i) for i in [3, 4]]
    for m in eyes:
        print("C1CHECK material", m.get_path_name())
    if mode in ("clip", "portrait", "final", "gaze", "audit"):
        for i, side in enumerate("LR"):
            saved = lib.load_asset("/Game/Anna/Eyes/MI_Anna_" + side)
            assert (
                saved
                and mesh.get_editor_property("materials")[3 + i].get_editor_property(
                    "material_interface"
                )
                == saved
            )
            assert (
                mel.get_material_instance_texture_parameter_value(
                    saved, "Iris Basecolor Baked"
                )
                .get_name()
                .startswith("T_AnnaIris")
            )
        for lod in ("0", "1", "2", "3", "4", "5to7"):
            m = lib.load_asset(base + "Materials/MI_Face_Skin_Baked_LOD" + lod)
            assert (
                mel.get_material_instance_texture_parameter_value(
                    m, "Basecolor Baked"
                ).get_name()
                == "T_Lids_1"
            )
    if mode in ("trial", "cal", "color"):
        eyes = [
            face.create_dynamic_material_instance(i, face.get_material(i))
            for i in (3, 4)
        ]
    if root.name == "UE59_Honey":
        assert set(map(str, mesh.get_all_morph_target_names())) == set(
            json.loads((out.parent / "amber/original_morphs.json").read_text())
        ) | {"AnnaElf"}
        assert u.AnimationLibrary.get_curve_meta_data_morph_target(
            mesh.get_editor_property("skeleton"), "AnnaElf"
        )
        for i, m in enumerate(eyes):
            assert (
                mel.get_material_instance_texture_parameter_value(
                    m, "Iris Basecolor Baked"
                ).get_name()
                == "T_AnnaIris_11"
            )
    samples = []
    lights = [
        a.get_component_by_class(u.PointLightComponent)
        for a in tools.get_all_level_actors()
        if isinstance(a, u.PointLight)
    ]
    print("C1CHECK lights", len(lights))
    shots = [("front", f, 0) for f in (0, 32, 49, 52, 180, 291)]
    shots += [
        (side, f, angle)
        for side, angle in (("plus", 35), ("minus", -35))
        for f in (0, 32, 52, 180, 291)
    ]
    if mode in ("clip", "portrait"):
        shots = [("clip", f, 0) for f in range(360)]
    if mode == "trial":
        shots = [
            ("v" + str(i), f, angle)
            for i in range(7)
            for f, angle in [(0, 0), (32, 0), (180, 0), (0, 35)]
        ]
    if mode == "cal":
        shots = [("c" + str(i), 0, 0) for i in range(10)]
        for side in "LR":
            m = lib.load_asset(base + "Materials/MI_Eye" + side + "_Baked")
            print(
                "C1CHECK params",
                side,
                [
                    (str(k), mel.get_material_instance_scalar_parameter_value(m, k))
                    for k in (
                        "Iris Rotation",
                        "Pupil Dilation",
                        "Cornea Size",
                        "Pupil Shift X",
                        "Pupil Shift Y",
                    )
                ],
            )
    if mode == "color":
        shots = [
            ("t" + str(i), f, a)
            for i in (range(5, 8) if root.name == "UE59_Eyes" else range(8, 11))
            for f, a in [(0, 0), (32, 0), (180, 0), (0, 35), (0, -35)]
        ]
    if mode in ("elf", "ears"):
        shots = [("ear", f, a) for a in (0, -36, 36, 68, -68) for f in (0, 180)]
    if mode in ("mesh", "forced", "sync", "lod"):
        shots = [("lod" + str(i), f, 0) for i in range(8) for f in (0, 180)]
    if mode == "gaze":
        shots = [
            ("look", f, a)
            for a in (0, 35, -35)
            for f in (0, 30, 52, 90, 150, 180, 210, 270, 291, 330)
        ]
    if mode == "audit":
        shots = [
            (tag, f, a)
            for tag in ("lips", "cheek2", "cheek4")
            for a in (0, 35)
            for f in (0, 180)
        ]
        shots += [
            (tag, 0, a)
            for tag in ("soft", "side", "albedo", "normal", "body")
            for a in (0, 65, -65, 135)
        ]
    if mode == "audit":
        assert len(lights) == 3
    if mode == "detail":
        tex4 = lib.load_asset("/Game/Anna/Eyes/T_AnnaStudy4")
        assert tex4
        shots = [
            (tag, f, a)
            for tag in ("lips", "hidden", "cheek2", "cheek4")
            for a in (0, 35)
            for f in (0, 180)
        ]
        shots += [
            (tag, 0, a)
            for tag in ("soft", "side", "albedo", "normal", "body")
            for a in (0, 65, -65, 135)
        ]
    if mode == "mask":
        tex4 = lib.load_asset("/Game/Anna/Eyes/T_AnnaStudy4")
        skin = face.create_dynamic_material_instance(0, face.get_material(0))
        shots = [
            (tag, f, 0)
            for tag in ("base", "large", "matte", "empty")
            for f in (0, 52, 180, 291)
        ]
    for index, (tag, frame, angle) in enumerate(shots):
        if mode in ("trial", "cal", "color"):
            t = lib.load_asset(
                "/Game/Anna/Eyes/T_AnnaIris_"
                + (
                    tag[1:]
                    if mode == "color" or mode == "trial" and int(tag[1:]) < 5
                    else "0"
                )
            )
            assert t
            for m in eyes:
                m.set_texture_parameter_value("Iris Basecolor Baked", t)
                m.set_scalar_parameter_value(
                    "Cornea Size", {"v5": 0.185, "v6": 0.205}.get(tag, 0.165)
                )
        if mode == "cal":
            for m in eyes:
                j = int(tag[1:])
                m.set_scalar_parameter_value("Cornea Size", 0.2)
                m.set_scalar_parameter_value(
                    "Iris Rotation", [0, 0, 0, 0, 0.125, -0.125, 0.25, -0.25, 0, 0][j]
                )
                m.set_scalar_parameter_value(
                    "Pupil Dilation", [0.95, 1.0, 1.05, 1.15, 1, 1, 1, 1, 0.85, 1.25][j]
                )
        if mode == "color":
            for m, rot in zip(eyes, [0.009, -0.009]):
                m.set_scalar_parameter_value("Cornea Size", 0.2)
                m.set_scalar_parameter_value("Iris Rotation", rot)
                m.set_scalar_parameter_value("Pupil Dilation", 1.0)
        if mode not in ("clip", "portrait"):
            x, y, z, fov = 0.03, 11.4, 661.15, 8.35
            if mode in ("mesh", "forced", "sync"):
                sync = next(
                    c
                    for c in actor.get_components_by_class(u.ActorComponent)
                    if c.get_class().get_name() == "LODSyncComponent"
                )
                sync.forced_lod = int(tag[3:])
                if mode == "mesh":
                    face.sync_attach_parent_lod = False
                    u.SystemLibrary.execute_console_command(
                        world, "r.SkeletalMeshForceLOD " + tag[3:]
                    )
                    face.set_visibility(False, False)
                    yield
                    face.set_visibility(True, False)
                if mode == "forced":
                    face.set_min_lod(int(tag[3:]))
                    u.SystemLibrary.execute_console_command(
                        world, "r.ForceLOD " + tag[3:]
                    )
            if mode in ("mesh", "forced", "sync", "lod"):
                face.set_forced_lod(int(tag[3:]) + 1)
            if mode in ("mesh", "forced", "sync", "lod", "elf", "ears"):
                x, y, z, fov = 0, 0, 660, 17.4
            if mode == "mask":
                skin.set_texture_parameter_value(
                    "Basecolor Baked",
                    tex4
                    if tag == "large"
                    else lib.load_asset("/Game/Anna/Lids/T_Lids_1"),
                )
                if tag in ("matte", "empty"):
                    cc.set_editor_property(
                        "capture_source", u.SceneCaptureSource.SCS_BASE_COLOR
                    )
                if tag == "empty":
                    for slot in (3, 4):
                        face.set_material(
                            slot,
                            lib.load_asset("/Game/MetaHumans/Common/Materials/M_Hide"),
                        )
            if tag in ("lips", "hidden"):
                x, y, z, fov = 0, 12, 652.7, 7.3
                if mode == "detail":
                    cc.set_editor_property(
                        "capture_source", u.SceneCaptureSource.SCS_BASE_COLOR
                    )
                    if tag == "hidden":
                        face.set_material(
                            1,
                            lib.load_asset("/Game/MetaHumans/Common/Materials/M_Hide"),
                        )
            if tag.startswith("cheek"):
                cc.set_editor_property(
                    "capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR
                )
                x, y, z, fov = 4, 10, 657.8, 5
                m = face.get_material(0)
                if not isinstance(m, u.MaterialInstanceDynamic):
                    m = face.create_dynamic_material_instance(0, m)
                texture = lib.load_asset(
                    "/Game/Anna/"
                    + ("Lids/T_Lids_1" if tag == "cheek2" else "Eyes/T_AnnaStudy4")
                )
                assert texture
                m.set_texture_parameter_value("Basecolor Baked", texture)
            if tag in ("soft", "side", "albedo", "normal", "body"):
                face.get_material(0).set_texture_parameter_value(
                    "Basecolor Baked", lib.load_asset("/Game/Anna/Lids/T_Lids_1")
                )
                x, y, z, fov = 0, 0, 643, 26
                if mode == "detail":
                    z = 637
                for l in lights:
                    p = l.get_owner().get_actor_location()
                    l.set_source_radius(42 if tag == "soft" else 6)
                    l.set_intensity(
                        0.52 if tag == "soft" else (1.3 if p.x < 0 else 0.045)
                    )
                if tag == "body":
                    face.set_visibility(False, False)
                source = {
                    "albedo": "SCS_BASE_COLOR",
                    "normal": "SCS_NORMAL",
                    "body": "SCS_BASE_COLOR",
                }.get(tag, "SCS_FINAL_COLOR_LDR")
                cc.set_editor_property(
                    "capture_source", getattr(u.SceneCaptureSource, source)
                )
            aim = u.Vector(x, y, z)
            rad = math.radians(angle)
            pos = aim + u.Vector(106 * math.sin(rad), 106 * math.cos(rad), 0)
            camera.set_actor_location_and_rotation(
                pos, u.MathLibrary.find_look_at_rotation(pos, aim), False, False
            )
            cc.set_editor_property("fov_angle", fov)
        # A non-realtime editor may cache a section's first evaluation.
        # Force a new section evaluation before sampling the requested pose.
        player.set_current_time(361)
        yield
        player.set_current_time(frame)
        for _ in range(
            130 if index == 0 else (2 if mode in ("clip", "portrait") else 9)
        ):
            yield
        if (mode == "detail" and tag == "cheek4") or tag == "large":
            for _ in range(90):
                yield
            print(
                "C1CHECK detail",
                tex4.blueprint_get_size_x(),
                tex4.blueprint_get_size_y(),
            )
        if mode in ("mesh", "forced", "sync"):
            print(
                "C1CHECK LOD",
                tag,
                face.get_forced_lod(),
                sync.get_lod_sync_debug_text()
                if hasattr(sync, "get_lod_sync_debug_text")
                else "",
            )
        inst = face.get_anim_instance()
        smile = inst.get_curve_value("ctrl_expressions_mouthcornerpulll")
        blink = inst.get_curve_value("ctrl_expressions_eyeblinkl")
        lip = face.get_socket_location("FACIAL_L_LipCorner")
        row = [frame, smile, blink, lip.x, lip.y, lip.z]
        for b in [
            "FACIAL_L_Eye",
            "FACIAL_R_Eye",
            "FACIAL_L_EyelidUpperA",
            "FACIAL_R_EyelidUpperA",
            "FACIAL_R_LipCorner",
            "FACIAL_C_Jaw",
        ]:
            row.extend(face.get_socket_rotation(b).to_tuple())
            row.extend(face.get_socket_location(b).to_tuple())
        if root.name != "UE59_Eyes":
            row.extend(
                [inst.get_curve_value("AnnaElf"), face.get_morph_target("AnnaElf")]
            )
        if index == 0 and root.name != "UE59_Eyes":
            print("C1CHECK AnnaElf", row[-2:])
        samples.append(row)
        if frame % 30 == 0:
            print("C1CHECK frame", frame, smile, blink)
        if (frame == 180 and smile < 0.6) or (frame == 291 and blink < 0.9):
            raise RuntimeError("Animation was not restored")
        cc.capture_scene()
        for _ in range(2):
            yield

        path = folder / (
            f"{frame:03d}.png"
            if mode in ("clip", "portrait")
            else f"{tag}_{angle}_{frame}.png"
        )
        u.RenderingLibrary.export_render_target(world, target, str(folder), path.name)
        raw = path.read_bytes()
        iend = b"IEND\xaeB\x60\x82"
        path.write_bytes(raw[: raw.index(iend) + len(iend)])
    cc.set_editor_property("texture_target", None)
    player.close_level_sequence()
    (folder / "drivers.json").write_text(json.dumps(samples))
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

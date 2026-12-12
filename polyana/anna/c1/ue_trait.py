"""C1 ear experiment, dedicated UE 5.9 editor. Never saves the test level."""

import json
import math
import re
import runpy
import traceback
from pathlib import Path

import unreal as u

base = Path("C:/Polyana/00/03_Codex/Anna_C1")
cmd = u.SystemLibrary.get_command_line()
run = re.search(r"-C1Trait=(\w+)", cmd)[1]
assert "-RenderOffscreen" in cmd and "-unattended" in cmd
f6 = "-C1F6" in cmd
if f6:
    assert "-C1Final" in cmd and not any(
        k in cmd for k in ("-C1Strip", "-C1Install", "-C1Probe")
    )
detail = "-C1Skin" in cmd
if detail:
    assert f6 and "-RearSkin" in cmd
root = base / ("UE59_F6Skin" if detail else "UE59_F6" if f6 else "UE59_Trait")
face_dir = "/Game/MetaHumans/MHC_Anna_C1_Full/Face/"
mesh_path = face_dir + "SKM_MHC_Anna_C1_Full_FaceMesh"
abp = face_dir + ("ABP_Probe_" + run if "-C1Probe" in cmd else "ABP_Anna_Trait")
orig = "/Game/MetaHumans/Common/Face/ABP_Face_PostProcess"
amber = "/Game/Tests/A_Anna_Amber"
guard = runpy.run_path(
    str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
)["require_copy"]
for prefix, packages in [(face_dir[:-1], [mesh_path, abp]), ("/Game/Tests", [amber])]:
    print(
        "C1CHECK",
        guard(
            base
            / ("UE59_F6" if detail else "UE59_Nose" if f6 else "UE59_Honey")
            / "AnnaC1.uproject",
            root / "AnnaC1.uproject",
            "5.9",
            prefix,
            packages,
        ),
    )
out = base / ("cache/f6skin" if detail else "cache/f6" if f6 else "cache/trait") / run
out.mkdir()
lib = u.EditorAssetLibrary
player = u.LevelSequenceEditorBlueprintLibrary
trait = "AnnaElf"


def load(path):
    asset = lib.load_asset(path)
    assert asset and asset.get_path_name() == path + "." + path.split("/")[-1], path
    return asset


def curves(asset):
    return set(
        map(
            str,
            u.AnimationLibrary.get_animation_curve_names(
                asset, u.RawCurveTrackTypes.RCT_FLOAT
            ),
        )
    )


def insert(bp):
    editor = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
    print("C1CHECK editor", editor)
    nodes = editor.list_all_nodes()
    print("C1CHECK nodes", [n.get_name() for n in nodes])
    (root_node,) = [
        n for n in nodes if n.get_class().get_name() == "AnimGraphNode_Root"
    ]
    pin = root_node.find_input_pin("Result")
    (previous,) = pin.list_connected_pins()
    pos = root_node.get_node_pos()
    options = [
        str(n)
        for n in editor.list_available_nodes([])
        if "modifycurve" in str(n).lower().replace(" ", "")
    ]
    print("C1CHECK options", options, pos, previous.get_owning_node())
    (option,) = [
        s for s in options if s.lower().replace(" ", "").endswith("|modifycurve")
    ]
    node = editor.create_node_from_name(option, u.Vector2D(pos.x, pos.y), [])
    print("C1CHECK added", node)
    assert node.get_class().get_name() == "AnimGraphNode_ModifyCurve"
    value = node.get_editor_property("node")
    print("C1CHECK settings", value)
    value.set_editor_property("curve_map", {trait: 1.0})
    node.set_editor_property("node", value)
    print("C1CHECK stored", node.get_editor_property("node").export_text())
    print("C1CHECK pins", [str(p.get_pin_name()) for p in node.list_all_pins()])
    root_node.set_node_pos(u.IntPoint(pos.x + 400, pos.y))
    assert pin.break_single_pin_link(previous)
    assert previous.try_create_connection(node.find_input_pin("SourcePose"))
    assert node.find_output_pin("Pose").try_create_connection(pin)
    u.BlueprintEditorLibrary.compile_blueprint(bp)
    assert not editor.list_nodes_with_errors()
    print("C1CHECK compiled", node.get_editor_property("node").export_text())


def execute():
    for _ in range(10):
        yield
    mesh = load(mesh_path)
    assert set(map(str, mesh.get_all_morph_target_names())) == set(
        json.loads((base / "cache/amber/original_morphs.json").read_text())
    ) | {trait}
    assert u.AnimationLibrary.get_curve_meta_data_morph_target(
        mesh.get_editor_property("skeleton"), trait
    )
    for i, side in enumerate("LR"):
        mat = load("/Game/Anna/Eyes/MI_Anna_" + side)
        assert (
            mesh.get_editor_property("materials")[3 + i].get_editor_property(
                "material_interface"
            )
            == mat
        )
        assert u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            mat, "Iris Basecolor Baked"
        ) == load("/Game/Anna/Eyes/T_AnnaIris_11")
    for lod in ("0", "1", "2", "3", "4", "5to7"):
        mat = load(face_dir + "Materials/MI_Face_Skin_Baked_LOD" + lod)
        assert u.MaterialEditingLibrary.get_material_instance_texture_parameter_value(
            mat, "Basecolor Baked"
        ) == load(
            ("/Game/Anna/F6/T_F6" if "-RearSkin" in cmd else "/Game/Anna/Nose/T_Ala_88")
            if f6
            else "/Game/Anna/Lids/T_Lids_1"
        )
    print("C1CHECK mesh", mesh.get_editor_property("post_process_anim_blueprint"))
    for name in ("Amber", "Smooth", "Gaze"):
        names = curves(load("/Game/Tests/A_Anna_" + name))
        print("C1CHECK curves", name, len(names), trait in names)
    if "-C1Probe" in cmd:
        assert not lib.does_asset_exist(abp)
        assert lib.duplicate_asset(orig, abp)
        insert(load(abp))
        print("C1CHECK done", run)
        return
    if "-C1Install" in cmd:
        assert not lib.does_asset_exist(abp)
        assert (
            mesh.get_editor_property("post_process_anim_blueprint")
            == load(orig).generated_class()
        )
        bp = lib.duplicate_asset(orig, abp)
        assert bp and bp == load(abp)
        insert(bp)
        assert lib.save_loaded_asset(bp, False)
        mesh.modify()
        mesh.set_editor_property("post_process_anim_blueprint", bp.generated_class())
        assert (
            mesh.get_editor_property("post_process_anim_blueprint")
            == bp.generated_class()
        )
        assert lib.save_loaded_asset(mesh, False)
        print("C1CHECK done", run)
        return
    if "-C1Strip" in cmd:
        assert (
            mesh.get_editor_property("post_process_anim_blueprint")
            == load(abp).generated_class()
        )
        anim = load(amber)
        before = curves(anim)
        assert len(before) == 127 and trait in before
        anim.modify()
        u.AnimationLibrary.remove_curve(anim, trait, False)
        assert curves(anim) == before - {trait}
        assert u.AnimationLibrary.get_curve_meta_data_morph_target(
            mesh.get_editor_property("skeleton"), trait
        )
        assert lib.save_loaded_asset(anim, False)
        print("C1CHECK done", run)
        return
    portrait = "-C1Portrait" in cmd
    if "-C1Final" in cmd or portrait:
        bp = load(abp)
        assert (
            mesh.get_editor_property("post_process_anim_blueprint")
            == bp.generated_class()
        )
        editor = u.BlueprintGraphEditor.get_graph_editor_by_name(bp, "AnimGraph")
        (node,) = [
            n
            for n in editor.list_all_nodes()
            if n.get_class().get_name() == "AnimGraphNode_ModifyCurve"
        ]
        (end,) = node.find_output_pin("Pose").list_connected_pins()
        (start,) = node.find_input_pin("SourcePose").list_connected_pins()
        assert end.get_owning_node().get_class().get_name() == "AnimGraphNode_Root"
        assert (
            start.get_owning_node().get_class().get_name()
            == "AnimGraphNode_BlendListByBool"
        )
        state = node.get_editor_property("node")
        assert (
            state.alpha == 1
            and state.curve_map[trait] == 1
            and "ApplyMode=Blend" in state.export_text()
        )
        print("C1CHECK restored", state.export_text())
        assert curves(load(amber)) == curves(load("/Game/Tests/A_Anna_Smooth"))
        assert trait not in curves(load(amber))
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    assert u.get_editor_subsystem(u.LevelEditorSubsystem).load_level(
        "/Game/Tests/L_Anna_C1"
    )
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    (actor,) = [
        a for a in tools.get_all_level_actors() if "BP_MHC_Anna_C1_Full" in a.get_name()
    ]
    (face,) = [
        c
        for c in actor.get_components_by_class(u.SkeletalMeshComponent)
        if c.get_name() == "Face"
    ]
    assert face.get_skeletal_mesh_asset() == mesh
    print(
        "C1CHECK face",
        face.get_path_name(),
        [k for k in dir(face) if "post_process" in k or "lod" in k],
    )
    face.set_update_animation_in_editor(True)
    face.set_forced_lod(1)
    camera = tools.spawn_actor_from_class(
        u.SceneCapture2D, u.Vector(0, 106, 660), u.Rotator(yaw=-90), transient=True
    )
    cc = camera.capture_component2d
    cc.set_editor_property("capture_every_frame", False)
    cc.set_editor_property("capture_on_movement", False)
    cc.set_editor_property("fov_angle", 17.4)
    cc.set_editor_property("capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    target = u.RenderingLibrary.create_render_target2d(
        world,
        1800,
        1800 if portrait else 1250 if f6 and "-F6Wide" in cmd else 680,
        u.TextureRenderTargetFormat.RTF_RGBA8_SRGB,
    )
    cc.set_editor_property("texture_target", target)
    samples = []

    def shot(tag, frame=0, angle=0, warm=10):
        eye = tag in ("matte", "empty", "repeat", "close")
        aim = u.Vector(0.03, 11.4, 661.15) if eye else u.Vector(0, 0, 660)
        if tag in ("Ear", "Rear"):
            aim = u.Vector(math.copysign(10.5, angle), -3.4, 659)
        if tag.startswith("Study"):
            aim = u.Vector(
                math.copysign(13.45, angle), -3.7, 661.6 if angle < 0 else 661
            )
        r = math.radians(angle)
        pos = aim + u.Vector(106 * math.sin(r), 106 * math.cos(r), 0)
        if portrait:
            pos = u.Vector(0.1, 118, 660)
            aim = u.Vector(0.1, 0, 660)
        camera.set_actor_location_and_rotation(
            pos, u.MathLibrary.find_look_at_rotation(pos, aim), False, False
        )
        if tag == "Reference":
            # Blender F6 front view expressed in the neutral UE coordinate frame.
            forward = u.Vector(0.02228157, -0.99926733, 0.03111795)
            up = u.Vector(0.01794850, 0.03152049, 0.99934194)
            camera.set_actor_location_and_rotation(
                u.Vector(-0.01344, 1.42863, 661.40330) - forward * 150,
                u.MathLibrary.make_rot_from_xz(forward, up),
                False,
                False,
            )
            cc.set_editor_property(
                "projection_type", u.CameraProjectionMode.ORTHOGRAPHIC
            )
            cc.set_editor_property("ortho_width", 41.2 / 0.94587)
        cc.set_editor_property(
            "fov_angle",
            12.5
            if tag in ("Ear", "Rear")
            else 8.35
            if eye
            else 23.5
            if tag == "Wide"
            else 17.4,
        )
        if f6 and "-F6Wide" in cmd and not eye:
            cc.set_editor_property(
                "fov_angle", 22 if portrait else 18 if tag in ("Ear", "Rear") else 23.5
            )
        if tag.startswith("Study"):
            cc.set_editor_property("fov_angle", 7.5)
        for _ in range(warm):
            yield
        inst = face.get_anim_instance()
        post = face.get_post_process_instance()
        row = {
            "tag": tag,
            "frame": frame,
            "angle": angle,
            "warm": warm,
            "main": inst.get_class().get_path_name() if inst else None,
            "post": post.get_class().get_path_name() if post else None,
            "curve": inst.get_curve_value(trait) if inst else None,
            "post_curve": post.get_curve_value(trait) if post else None,
            "override": face.get_morph_target(trait),
            "predicted": face.get_predicted_lod_level(),
            "smile": inst.get_curve_value("ctrl_expressions_mouthcornerpulll")
            if inst
            else None,
            "blink": inst.get_curve_value("ctrl_expressions_eyeblinkl")
            if inst
            else None,
            "lip": face.get_socket_location("FACIAL_L_LipCorner").to_tuple(),
            "eye": face.get_socket_rotation("FACIAL_L_Eye").to_tuple(),
        }
        samples.append(row)
        print("C1CHECK sample", row)
        cc.capture_scene()
        yield
        yield
        path = out / (f"{frame:03d}.png" if portrait else f"{tag}_{angle}_{frame}.png")
        assert not path.exists()
        u.RenderingLibrary.export_render_target(world, target, str(out), path.name)
        raw = path.read_bytes()
        iend = b"IEND\xaeB\x60\x82"
        path.write_bytes(raw[: raw.index(iend) + len(iend)])
        if tag == "Reference":
            cc.set_editor_property(
                "projection_type", u.CameraProjectionMode.PERSPECTIVE
            )

    if not portrait:
        yield from shot("Neutral", warm=140)
        yield from shot("Again")
    if detail and "-Details" in cmd:
        old = face.get_material(0)
        print("EAR active", old, old.get_editor_property("parent"))
        base_skin = load(face_dir + "Materials/MI_Face_Skin_Baked_LOD0")
        assert base_skin.get_editor_property("parent") == load(
            "/Game/Anna/EarSkin/M_F6_Surface"
        )
        assert old == base_skin or old.get_editor_property("parent") == base_skin
        for label in ("saved", "off", "half", "on"):
            if label != "saved":
                inst = (
                    old
                    if isinstance(old, u.MaterialInstanceDynamic)
                    else face.create_dynamic_material_instance(0, old)
                )
                inst.set_scalar_parameter_value(
                    "Ear Skin", {"off": 0, "half": 0.65, "on": 1}[label]
                )
            for mode, source in (
                ("lit", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR),
                ("base", u.SceneCaptureSource.SCS_BASE_COLOR),
            ):
                cc.set_editor_property("capture_source", source)
                for angle in (-30, 30, 137):
                    yield from shot("Study" + label + mode, 0, angle, warm=18)
        (out / "shots.json").write_text(json.dumps(samples, indent=2))
        print("C1CHECK done", run)
        return
    for clip in (
        ("Amber",) if portrait else ("Amber", "Gaze", "Smooth", "Blend", "Amber")
    ):
        blend = clip == "Blend"
        if blend:
            clip = "Amber"
        seq = load("/Game/Tests/LS_Anna_" + clip)
        (track,) = [
            t
            for b in seq.get_bindings()
            for t in b.get_tracks()
            if isinstance(t, u.MovieSceneSkeletalAnimationTrack)
        ]
        (sec,) = track.get_sections()
        params = sec.get_editor_property("params")
        assert params.get_editor_property("animation") == load(
            "/Game/Tests/A_Anna_" + clip
        )
        # Work only in memory. Do not duplicate or save sequences.
        extra = track.add_section()
        extra.set_range(360, 363)
        extra.set_editor_property("params", params)
        if blend:
            # Crossfade between two full-length clips at equal local times.
            second = track.add_section()
            second.set_range(0, 360)
            settings = second.get_editor_property("params")
            settings.set_editor_property("animation", load("/Game/Tests/A_Anna_Gaze"))
            settings.set_editor_property("force_custom_mode", True)
            second.set_editor_property("params", settings)
            for section, weights in ((sec, (1.0, 0.0)), (second, (0.0, 1.0))):
                (channel,) = section.get_channels_by_type(
                    u.MovieSceneScriptingFloatChannel
                )
                assert not channel.get_keys()
                for n, value in zip((22, 38), weights):
                    channel.add_key(
                        u.FrameNumber(n),
                        value,
                        interpolation=u.MovieSceneKeyInterpolation.LINEAR,
                    )
        seq.set_playback_end(363)
        player.open_level_sequence(seq)
        for _ in range(16):
            yield
        player.refresh_current_level_sequence()

        def seek(f):
            player.set_current_time(361)
            yield
            player.set_current_time(f)

        last = clip == "Amber" and len(samples) > 3
        if portrait:
            for f in range(360):
                yield from seek(f)
                yield from shot("Portrait", f, warm=130 if f == 0 else 2)
        elif blend:
            for f in range(21, 40):
                yield from seek(f)
                yield from shot("Blend", f)
        elif not last:
            for f in [0, 52, 180, 291] if clip == "Amber" else [0, 30, 180]:
                yield from seek(f)
                yield from shot(clip, f)
            if clip == "Amber":
                yield from seek(0)
                for angle in (-68, 68, 135, 180):
                    yield from shot(clip, 0, angle)
                if f6:
                    yield from shot("Wide")
                    yield from shot("Reference", warm=30)
                    if "-F6Wide" in cmd:
                        fill = tools.spawn_actor_from_class(
                            u.PointLight, u.Vector(-52, -53, 684), transient=True
                        )
                        lc = fill.get_component_by_class(u.PointLightComponent)
                        lc.set_mobility(u.ComponentMobility.MOVABLE)
                        lc.set_intensity(38 / 64)
                        lc.set_source_radius(22)
                    for angle in (-38, 38, -137, 137):
                        yield from shot("Ear", 0, angle)
                    cc.set_editor_property(
                        "capture_source", u.SceneCaptureSource.SCS_BASE_COLOR
                    )
                    for angle in (-137, 137):
                        yield from shot("Rear", 0, angle)
                    cc.set_editor_property(
                        "capture_source", u.SceneCaptureSource.SCS_FINAL_COLOR_LDR
                    )
                    if "-F6Wide" in cmd:
                        tools.destroy_actor(fill)
        else:
            yield from seek(0)
            yield from shot("Return")
            yield from shot("close")
            cc.set_editor_property(
                "capture_source", u.SceneCaptureSource.SCS_BASE_COLOR
            )
            for tag in ("matte", "repeat", "empty"):
                if tag == "empty":
                    for i in (3, 4):
                        face.set_material(
                            i, load("/Game/MetaHumans/Common/Materials/M_Hide")
                        )
                for f in [0] if tag == "repeat" else [0, 52, 180, 291]:
                    yield from seek(f)
                    yield from shot(tag, f)
        player.close_level_sequence()
        if blend:
            track.remove_section(second)
            (channel,) = sec.get_channels_by_type(u.MovieSceneScriptingFloatChannel)
            for k in channel.get_keys():
                channel.remove_key(k)
        track.remove_section(extra)
        seq.set_playback_end(360)
        for _ in range(10):
            yield
    cc.set_editor_property("texture_target", None)
    (out / "shots.json").write_text(json.dumps(samples, indent=2))
    print("C1CHECK done", run)


work = execute()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:  # noqa: BLE001 - log the error and shut down only this worker
        u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
    u.SystemLibrary.quit_editor()


handle = u.register_slate_post_tick_callback(tick)

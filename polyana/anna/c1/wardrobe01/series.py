import math, json, traceback

level = u.get_editor_subsystem(u.LevelEditorSubsystem)


def wait(n):
    for _ in range(n):
        yield


def play():
    out = w / run
    out.mkdir()
    for a in tools.get_all_level_actors():
        if "StudyCam" in [str(t) for t in a.tags]:
            tools.destroy_actor(a)
    cam = tools.spawn_actor_from_class(
        u.CameraActor, u.Vector(0, 320, 587), u.Rotator(yaw=-90)
    )
    cam.tags = ["StudyCam"]
    cam.camera_component.set_field_of_view(47.0)
    cam.camera_component.set_editor_property("constrain_aspect_ratio", False)
    yield from wait(10)
    level.editor_request_begin_play()
    for j in range(600):
        yield
        game = editor.get_game_world()
        if (
            level.is_in_play_in_editor()
            and game
            and u.GameplayStatics.get_player_controller(game, 0)
        ):
            break
    else:
        raise RuntimeError("PIE timeout")
    assert "UEDPIE" in game.get_path_name()
    pc = u.GameplayStatics.get_player_controller(game, 0)
    (cam,) = u.GameplayStatics.get_all_actors_with_tag(game, "StudyCam")
    pc.set_view_target_with_blend(cam, 0)
    (actor,) = [
        a
        for a in u.GameplayStatics.get_all_actors_of_class(game, u.Actor)
        if "BP_MHC_Anna_C1_Full" in a.get_name()
    ]
    parts = {
        c.get_name(): c for c in actor.get_components_by_class(u.SkeletalMeshComponent)
    }
    body = parts["Body"]
    face = parts["Face"]
    (suit,) = u.GameplayStatics.get_all_actors_with_tag(game, "Travel")
    coat = suit.get_component_by_class(u.SkeletalMeshComponent)
    print("initial", coat.leader_pose_component)
    coat.set_leader_pose_component(body, True, False)
    assert coat.leader_pose_component == body
    assert coat.get_skinned_asset().skeleton == body.get_skinned_asset().skeleton
    (hair,) = [
        x
        for x in actor.get_components_by_class(u.GroomComponent)
        if x.get_name() == "Hair"
    ]
    print(
        "Hair",
        *[
            hair.get_editor_property(k)
            for k in ["groom_asset", "binding_asset", "physics_asset"]
        ],
    )

    def console(cmd):
        u.SystemLibrary.execute_console_command(game, cmd, pc)

    console("DisableAllScreenMessages")
    console("r.ExposureOffset -1.65")
    console("r.ScreenPercentage 100")
    if probe:
        body.set_material(0, u.load_asset("/Game/Wardrobe/" + probe))
    yield from wait(140)
    manager = u.GameplayStatics.get_player_camera_manager(game, 0)
    rows = []

    def view(angle, d=427, z=587):
        a = math.radians(angle)
        target = u.Vector(0, 0, z)
        pos = target + u.Vector(d * math.sin(a), d * math.cos(a), 0)
        cam.set_actor_location_and_rotation(
            pos, u.MathLibrary.find_look_at_rotation(pos, target), False, False
        )
        yield from wait(28)
        assert (manager.get_camera_location() - pos).length() < 0.02

    def photo(name):
        post = face.get_post_process_instance()
        sk = ["upperarm_l", "lowerarm_l", "hand_l", "foot_l", "foot_r", "pelvis"]
        data = dict(
            name=name,
            loc=[body.get_socket_location(k).to_tuple() for k in sk],
            follow=[coat.get_socket_location(k).to_tuple() for k in sk],
            lod=[x.get_predicted_lod_level() for x in [body, coat, face]],
            elf=post.get_curve_value("AnnaElf"),
            chin=post.get_curve_value("AnnaChin01B"),
            jaw=post.get_curve_value("CTRL_expressions_jawOpen"),
            eye=face.get_socket_rotation("FACIAL_L_Eye").to_tuple(),
            hair=sum(
                n.is_active() for n in actor.get_components_by_class(u.NiagaraComponent)
            ),
            cam=manager.get_camera_location().to_tuple(),
        )
        rows.append(data)
        console("shot -nosuffix filename=" + (out / (name + ".png")).as_posix())
        yield from wait(1)

    for angle, n in [(0, "front"), (-38, "three"), (-90, "side"), (180, "back")]:
        yield from view(angle)
        yield from photo(n)
    load = u.load_asset
    for c, n in [(face, "Anna/Lips/Gaze_Anim"), (body, "BenchAnna/WalkStable")]:
        anim = load("/Game/" + n)
        assert anim.get_editor_property("skeleton") == c.get_skinned_asset().skeleton
        c.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        c.set_animation(anim)
        c.set_position(0, False)
    for label, angle in [("walk", -34), ("rear", 140)]:
        yield from view(angle)
        body.set_position(0, False)
        face.set_position(10.5, False)
        yield from wait(70)
        for i in range(count):
            body.set_position(i * 1.5 / count, False)
            face.set_position(10.5 + i * 1.5 / count, False)
            yield from wait(1)
            yield from photo(label + "%03d" % i)
    yield from view(-39, 208, 624)
    body.set_animation(load("/Game/BenchAnna/MF_Unarmed_Jog_Fwd"))
    body.set_position(0, False)
    yield from wait(70)
    for i in range(53):
        body.set_position(i / 30, False)
        face.set_position(10.5 + i / 30, False)
        yield from wait(1)
        yield from photo("elbow%03d" % i)
    (out / "data.json").write_text(json.dumps(rows, indent=2))
    assert len(rows) == len(list(out.glob("*.png")))
    level.editor_request_end_play()
    yield from wait(55)
    assert not level.is_in_play_in_editor()
    tools.destroy_actor(
        next(
            a
            for a in tools.get_all_level_actors()
            if "StudyCam" in [str(t) for t in a.tags]
        )
    )
    print("STUDY DONE", run, len(rows))


work = play()


def tick(dt):
    try:
        next(work)
        return
    except StopIteration:
        pass
    except Exception:
        u.log_error(traceback.format_exc())
        if level.is_in_play_in_editor():
            level.editor_request_end_play()
    u.unregister_slate_post_tick_callback(handle)


handle = u.register_slate_post_tick_callback(tick)

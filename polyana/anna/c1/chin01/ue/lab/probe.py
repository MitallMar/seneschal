level = u.get_editor_subsystem(u.LevelEditorSubsystem)


def wait(n):
    for _ in range(n):
        yield


def task():
    yield
    yield from wait(14)
    assert level.load_level("/Game/Tests/L_Anna_C1")
    original = u.EditorAssetLibrary.load_asset("/Game/MetaHumans/Common/Face/ABP_Face_PostProcess")
    assert (
        original.get_path_name()
        == "/Game/MetaHumans/Common/Face/ABP_Face_PostProcess.ABP_Face_PostProcess"
    )
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    camera = tools.spawn_actor_from_class(
        u.CameraActor, u.Vector(0, 118, 657.5), u.Rotator(yaw=-90)
    )
    camera.tags = ["C1Distance"]
    c = camera.camera_component
    c.set_field_of_view(30.0)
    c.set_editor_property("constrain_aspect_ratio", False)
    yield from wait(10)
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
        x for x in actor.get_components_by_class(u.SkeletalMeshComponent) if x.get_name() == "Face"
    ]
    assert face.get_skeletal_mesh_asset().get_path_name().split(".")[0] == mp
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
    for k in range(16000):
        if u.GameplayStatics.get_time_seconds(world) >= 1.85:
            break
        yield
    else:
        raise RuntimeError("No game time")
    print("G11 ready", k, u.GameplayStatics.get_time_seconds(world))
    manager = u.GameplayStatics.get_player_camera_manager(world, 0)

    rows = []
    (hair,) = [x for x in actor.get_components_by_class(u.GroomComponent) if x.get_name() == "Hair"]
    g = load(prefix + "/Anna12D")
    bind = load(prefix + "/Bind12D")
    verify12(g, bind)
    assert (
        hair.get_editor_property("binding_asset") == bind
        and hair.get_editor_property("groom_asset") == g
    )
    assert hair.get_editor_property("physics_asset") == load(prefix + "/PA_Hair")
    assert [p.export_text() for p in g.get_editor_property("hair_groups_physics")] == json.loads(
        (w.parents[2] / "Anna_Hair/10/build/after.json").read_text()
    )

    def active():
        return sum(
            1
            for n in actor.get_components_by_class(u.NiagaraComponent)
            if "Hair_" in n.get_name() and n.is_active()
        )

    assert active() == 5
    mesh = load(mp)
    skel = mesh.get_editor_property("skeleton")
    lib = u.AnimationLibrary
    chin = "AnnaChin01B"
    has = chin in set(map(str, mesh.get_all_morph_target_names()))
    names = set(json.loads((base / "cache/amber/original_morphs.json").read_text())) | {"AnnaElf"}
    if has:
        names.add(chin)
    assert set(map(str, mesh.get_all_morph_target_names())) == names
    assert all(
        lib.get_curve_meta_data_morph_target(skel, k) for k in ["AnnaElf", chin] if k in names
    )
    print("CHIN mesh", has, len(names), skel, face.get_post_process_instance())

    def view(az, el=0, d=106):
        a, b = math.radians(az), math.radians(el)
        t = u.Vector(0, 3, 656.5)
        p = t + u.Vector(
            d * math.sin(a) * math.cos(b), d * math.cos(a) * math.cos(b), d * math.sin(b)
        )
        cam.set_actor_location_and_rotation(
            p, u.MathLibrary.find_look_at_rotation(p, t), False, False
        )
        yield from wait(35)
        assert (manager.get_camera_location() - p).length() < 0.02

    def photo(name):
        post = face.get_post_process_instance()
        curve = lambda k: post.get_curve_value("CTRL_expressions_" + k)
        info = dict(
            name=name,
            cam=manager.get_camera_location().to_tuple(),
            rot=manager.get_camera_rotation().to_tuple(),
            lod=face.get_predicted_lod_level(),
            elf=post.get_curve_value("AnnaElf"),
            chin=post.get_curve_value(chin) if has else 0,
            jaw=curve("jawOpen"),
            smile=curve("mouthCornerPullL"),
            blink=curve("eyeBlinkL"),
            blinkR=curve("eyeBlinkR"),
            up=curve("mouthUpperLipRaiseL"),
            low=curve("mouthLowerLipDepressL"),
            seal=curve("mouthLipsTogetherDL"),
            left=face.get_socket_rotation("FACIAL_L_Eye").to_tuple(),
            right=face.get_socket_rotation("FACIAL_R_Eye").to_tuple(),
            lip=[face.get_socket_location("FACIAL_" + s + "_LipCorner").to_tuple() for s in "LR"],
            mandible=face.get_socket_transform(
                "FACIAL_C_Jaw", u.RelativeTransformSpace.RTS_WORLD
            ).rotation.to_tuple(),
        )
        if not name.startswith("speak") or len(rows) % 80 == 0:
            print(
                "CHIN pose",
                name,
                info["lod"],
                info["elf"],
                info["chin"],
                info["jaw"],
                info["smile"],
            )
        rows.append(info)
        console("shot -nosuffix filename=" + (out / (name + ".png")).as_posix())

    assert has

    def measure(tag, dump=False):
        before = list(u.AnnaLabLibrary.sample_face(face))
        assert len(before) == 4 and before[0] == before[1] and before[2:] == [10000, 10000], (
            tag,
            before,
        )
        photo(tag)
        rows[-1]["render"] = before
        yield from wait(5)
        assert before == list(u.AnnaLabLibrary.sample_face(face))
        if dump:
            assert u.AnnaLabLibrary.dump_pose(face, run + "_" + tag)
        (out / "data.json").write_text(json.dumps(rows, indent=2))

    sync.forced_lod = -1
    for i, d in enumerate(
        [
            106,
            350,
            460,
            550,
            700,
            850,
            1000,
            1200,
            1400,
            1600,
            1800,
            2000,
            2350,
            2600,
            2850,
            3100,
            3450,
            3700,
            4050,
            4600,
            5250,
            6100,
            7000,
            8200,
            9600,
            11000,
            106,
        ]
    ):
        yield from view(0, 0, d)
        yield from measure("auto%02d" % i)
    yield from view(-37)
    for i in range(8):
        sync.forced_lod = i
        yield from wait(30)
        yield from measure("lod" + str(i), True)
    sync.forced_lod = -1
    yield from wait(35)
    console("viewmode unlit")
    yield from view(-15, -31)
    yield from measure("underUnlit")
    console("viewmode lit")
    yield from view(-37)
    face.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)

    def pose(anim, t):
        face.set_animation(anim)
        face.set_position(t, False)
        yield from wait(35)

    yield from pose(load("/Game/Tests/A_Anna_Amber"), 3)
    yield from measure("smile", True)
    yield from pose(load("/Game/Anna/Lips/Gaze_Anim"), 0)
    for i in range(406):
        face.set_position(i / 30, False)
        yield from wait(2)
        assert u.AnnaLabLibrary.dump_pose(face, run + "_speech%03d" % i)
    factory = u.AnimSequenceFactory()
    factory.set_editor_property("target_skeleton", skel)
    anim = u.AssetToolsHelpers.get_asset_tools().create_asset(
        "Stress", "/Game/Anna/Lips", u.AnimSequence, factory
    )
    ctrl = anim.controller
    ctrl.open_bracket("Jaw test", False)
    try:
        ctrl.set_frame_rate(u.FrameRate(30, 1), False)
        ctrl.set_number_of_frames(u.FrameNumber(60), False)
        key = "CTRL_expressions_jawOpen"
        lib.add_curve(anim, key, u.RawCurveTrackTypes.RCT_FLOAT, False)
        lib.add_float_curve_keys(
            anim, key, [i / 30 for i in range(61)], [1 - abs(i - 30) / 30 for i in range(61)]
        )
    finally:
        ctrl.close_bracket(False)
    yield from wait(20)
    yield from pose(anim, 0)
    for i in range(0, 61, 3):
        face.set_position(i / 30, False)
        yield from wait(6)
        yield from measure("jaw%02d" % i, True)
    level.editor_request_end_play()
    yield from wait(50)
    assert not level.is_in_play_in_editor()

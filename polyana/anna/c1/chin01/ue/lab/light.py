level = u.get_editor_subsystem(u.LevelEditorSubsystem)


def wait(n):
    for _ in range(n):
        yield


def task():
    yield
    yield from wait(14)
    enabled = run.startswith("withChin")
    if not enabled:
        abp = load(mp.rsplit("/", 1)[0] + "/ABP_Anna_Trait")
        editor = u.BlueprintGraphEditor.get_graph_editor_by_name(abp, "AnimGraph")
        (node,) = [
            n
            for n in editor.list_all_nodes()
            if n.get_class().get_name() == "AnimGraphNode_ModifyCurve"
        ]
        val = node.get_editor_property("node")
        assert val.curve_map["AnnaChin01B"] == 1 and val.curve_map["AnnaElf"] == 1
        val.set_editor_property("curve_map", {"AnnaElf": 1.0, "AnnaChin01B": 0.0})
        node.set_editor_property("node", val)
        u.BlueprintEditorLibrary.compile_blueprint(abp)
        assert not editor.list_nodes_with_errors()
    assert level.load_level("/Game/Tests/L_Anna_C1")
    original = u.EditorAssetLibrary.load_asset("/Game/MetaHumans/Common/Face/ABP_Face_PostProcess")
    assert (
        original.get_path_name()
        == "/Game/MetaHumans/Common/Face/ABP_Face_PostProcess.ABP_Face_PostProcess"
    )
    tools = u.get_editor_subsystem(u.EditorActorSubsystem)
    lamp = tools.spawn_actor_from_class(u.PointLight, u.Vector(0, 51, 608))
    light = lamp.get_component_by_class(u.PointLightComponent)
    light.set_mobility(u.ComponentMobility.MOVABLE)
    light.set_intensity(2.0)
    light.set_cast_shadows(False)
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

    def record(tag):
        yield from wait(30)
        r = list(u.AnnaLabLibrary.sample_face(face))
        assert r == [0, 0, 10000, 10000 * int(enabled)], (tag, r)
        photo(tag)
        yield from wait(6)

    (body,) = [
        s for s in actor.get_components_by_class(u.SkeletalMeshComponent) if s.get_name() == "Body"
    ]
    yield from view(-15, -31)
    yield from record("fill")
    console("viewmode unlit")
    yield from record("unlit")
    body.set_visibility(False, False)
    yield from record("noBody")
    console("viewmode lit")
    yield from record("skin")
    body.set_visibility(True, False)
    console("viewmode lightingonly")
    yield from record("lighting")
    console("viewmode unlit")
    grooms = actor.get_components_by_class(u.GroomComponent)
    visible = [x for x in grooms if x.is_visible()]
    print("CHIN grooms", [x.get_name() for x in visible])
    for x in visible:
        x.set_visibility(False, False)
    yield from record("noGrooms")
    console("viewmode lit")
    yield from record("litNoGrooms")
    for x in visible:
        x.set_visibility(True, False)
    yield from view(90)
    yield from record("profile")
    yield from view(-37)
    face.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    face.set_animation(load("/Game/Anna/Lips/Gaze_Anim"))
    face.set_position(348 / 30, False)
    yield from record("speech")
    yield from view(-15, -31)
    yield from record("talkUnder")
    (out / "data.json").write_text(json.dumps(rows, indent=2))
    level.editor_request_end_play()
    yield from wait(50)
    assert not level.is_in_play_in_editor()

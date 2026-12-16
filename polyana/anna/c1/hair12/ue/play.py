detail=True
lab=False
level = u.get_editor_subsystem(u.LevelEditorSubsystem)


def wait(n):
    for _ in range(n):
        yield


def smooth(t):
 return .5-.5*math.cos(math.pi*max(0,min(t,1)))
def angle(i):return 37*smooth((i-24)/31)-74*smooth((i-72)/42)+37*smooth((i-135)/27)
def nod(i):return 12*smooth((i-166)/16)-12*smooth((i-182)/19)
def task():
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
        u.CameraActor, u.Vector(0, 118, 660), u.Rotator(yaw=-90)
    )
    camera.tags = ["C1Distance"]
    c = camera.camera_component
    c.set_field_of_view(43.0)
    c.set_editor_property("constrain_aspect_ratio", False)
    yield from wait(10)
    actor,=[a for a in tools.get_all_level_actors() if 'BP_MHC_Anna_C1_Full' in a.get_name()]
    body,=[c for c in actor.get_components_by_class(u.SkeletalMeshComponent) if c.get_name()=='Body']
    print('G12 body',body,body.get_anim_instance(),body.get_parent_bone('head'),body.get_socket_transform('head',u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE))
    print('G12 func',u.AnimSequence.__doc__[:130],u.AnimSequenceFactory)
    guard(prefix,[prefix+'/TurnCheck'])
    factory=u.AnimSequenceFactory()
    factory.set_editor_property('target_skeleton',body.get_skeletal_mesh_asset().get_editor_property('skeleton'))
    anim=u.AssetToolsHelpers.get_asset_tools().create_asset('TurnCheck',prefix,u.AnimSequence,factory)
    ctrl=anim.controller
    print('G12 controller',ctrl.set_bone_track_keys.__doc__)
    tr=body.get_socket_transform('head',u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
    ctrl.open_bracket('check',False)
    try:
     ctrl.set_frame_rate(u.FrameRate(60,1),False)
     ctrl.set_number_of_frames(u.FrameNumber(240),False)
     assert ctrl.add_bone_curve('head',False)
     qs=[tr.rotation*u.Rotator(roll=angle(i),yaw=nod(i)).quaternion() for i in range(241)]
     assert ctrl.set_bone_track_keys('head',[tr.translation]*241,qs,[u.Vector(1,1,1)]*241,False)
    finally:ctrl.close_bracket(False)
    yield from wait(30)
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
        if u.GameplayStatics.get_time_seconds(world)>=1.85:break
        yield
    else:raise RuntimeError('No game time')
    print('G12 ready',k,u.GameplayStatics.get_time_seconds(world))
    manager = u.GameplayStatics.get_player_camera_manager(world, 0)
    rows = []


    body,=[c for c in actor.get_components_by_class(u.SkeletalMeshComponent) if c.get_name()=='Body']
    hair,=[c for c in actor.get_components_by_class(u.GroomComponent) if c.get_name()=='Hair']
    print('G12 binding',hair.get_editor_property('binding_asset'),hair.get_editor_property('groom_asset'),load(prefix+'/Bind12D').get_editor_property('group_infos'))
    assert hair.get_editor_property('binding_asset')==load(prefix+'/Bind12D')
    print('G12 phys',hair.get_editor_property('physics_asset'),hair.get_editor_property('simulation_settings').export_text())
    print('G12 sim',[x.get_editor_property('solver_settings').export_text() for x in load(prefix+'/Anna12D').get_editor_property('hair_groups_physics')])
    body.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    body.set_animation(anim)
    body.set_position(0,False)
    yield from wait(85)
    def report():
        print('G12 active',[(x.get_name(),str(x.get_editor_property('asset')),x.is_active()) for x in actor.get_components_by_class(u.NiagaraComponent)])
    report()
    g=load(prefix+'/Anna12D')
    assert hair.get_editor_property('groom_asset')==g
    verify12(g,load(prefix+'/Bind12D'))
    groups=g.get_editor_property('hair_groups_physics')
    assert [p.export_text() for p in groups]==json.loads((w.parent/'10'/'build'/'after.json').read_text())
    assert hair.get_editor_property('physics_asset')==load(prefix+'/PA_Hair')
    assert [p.get_editor_property('num_guides') for p in g.get_editor_property('hair_groups_info')]==[2305,163,48,270,116]
    assert len([n for n in actor.get_components_by_class(u.NiagaraComponent) if 'Hair_' in n.get_name() and n.is_active()])==5
    print('G12 verified',hair)
    def photo(name):
        post=face.get_post_process_instance()
        info=dict(name=name,time=u.GameplayStatics.get_time_seconds(world),dt=u.GameplayStatics.get_world_delta_seconds(world),q=face.get_socket_transform('head',u.RelativeTransformSpace.RTS_WORLD).rotation.to_tuple(),hair=hair.get_world_rotation().to_tuple(),elf=post.get_curve_value('AnnaElf') if post else None,lod=face.get_predicted_lod_level(),eye=face.get_socket_location('FACIAL_L_Eye').to_tuple())
        rows.append(info)
        console('shot -nosuffix filename='+(out/(name+'.png')).as_posix())
    for i in range(241):
        body.set_position(i/60,False)
        yield
        photo('f%03d'%i)
    yield from wait(45)
    report()

    for angle_cam,tag in [(90,'r'),(-90,'l'),(150,'b')]:
        p=u.Vector(118*math.sin(math.radians(angle_cam)),118*math.cos(math.radians(angle_cam)),660)
        cam.set_actor_location_and_rotation(p,u.MathLibrary.find_look_at_rotation(p,u.Vector(0,0,660)),False,False)
        yield from wait(56)
        print('G12 camera',tag,manager.get_camera_location())
        assert (manager.get_camera_location()-p).length()<.02
        for i in range(241):
            body.set_position(i/60,False)
            yield
            photo(tag+'%03d'%i)
        yield from wait(55)
    (out/'data.json').write_text(json.dumps(rows,indent=2))
    print('G12 records',len(rows),len(list(out.glob('*.png'))))
    assert len(list(out.glob('*.png')))==964
    level.editor_request_end_play()
    yield from wait(50)
    assert not level.is_in_play_in_editor()

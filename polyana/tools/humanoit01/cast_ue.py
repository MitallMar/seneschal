# Static and posed validation of a combined GLB in a disposable PIE world.
import math,traceback
dest=lab/'evidence'/run
dest.mkdir(exist_ok=False)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
def wait(n):
    for i in range(n):yield
def main():
    case={'cast':'CinderPlay','streetcast':'CinderStreet','capture':'CinderAssembly'}[job]
    mesh=load(f'/Game/Humanoit/{case}/{case}/SkeletalMeshes/{case}')
    morphs=[str(x) for x in mesh.get_all_morph_target_names()]
    assert len(morphs)==51 and {'eyeBlinkLeft','eyeBlinkRight','jawOpen'}.issubset(morphs)
    assert level.load_level('/Game/Tests/L_Anna_C1')
    yield from wait(30)
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Tests/L_Anna_C1.L_Anna_C1'
    tools=u.get_editor_subsystem(u.EditorActorSubsystem)
    camera=tools.spawn_actor_from_class(u.CameraActor,u.Vector(0,320,585),u.Rotator(yaw=-90))
    camera.tags=['HLTest']
    camera.camera_component.set_field_of_view(58)
    props(camera.camera_component,constrain_aspect_ratio=False)
    test=tools.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(0,0,500),u.Rotator())
    test.tags=['HLImported']
    ac=test.skeletal_mesh_component
    ac.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
    ac.set_skeletal_mesh_asset(mesh)
    ac.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    yield from wait(20)
    n=ac.get_num_bones()
    names=[str(ac.get_bone_name(i)) for i in range(n)]
    bone,=[v for v in names if v.endswith('Head')]
    (dest/'bones.json').write_text(json.dumps(names))
    tr=ac.get_socket_transform(bone,u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
    target=ac.get_socket_transform(bone,u.RelativeTransformSpace.RTS_WORLD)
    factory=props(u.AnimSequenceFactory(),target_skeleton=get(mesh,'skeleton'))
    anim=u.AssetToolsHelpers.get_asset_tools().create_asset('HLGame',base,u.AnimSequence,factory)
    exact(anim,base+'/HLGame')
    ctrl=anim.controller
    ctrl.open_bracket('Humanoit character check',False)
    poses=[0,32,-32,0,0]
    try:
        ctrl.set_frame_rate(u.FrameRate(30,1),False)
        ctrl.set_number_of_frames(u.FrameNumber(len(poses)-1),False)
        assert ctrl.add_bone_curve(bone,False)
        q=target.rotation
        qs=[tr.rotation*q.inversed()*u.Rotator(yaw=a).quaternion()*q for a in poses]
        assert ctrl.set_bone_track_keys(bone,[tr.translation]*len(qs),qs,[tr.scale3d]*len(qs),False)
    finally:ctrl.close_bracket(False)
    yield from wait(24)
    level.editor_request_begin_play()
    for _ in range(1200):
        yield
        world=u.get_editor_subsystem(u.UnrealEditorSubsystem).get_game_world()
        if world and u.GameplayStatics.get_player_controller(world,0):break
    else: raise RuntimeError('No play world')
    assert 'UEDPIE' in world.get_path_name() and 'L_Anna_C1' in world.get_path_name()
    pc=u.GameplayStatics.get_player_controller(world,0)
    cam,=u.GameplayStatics.get_all_actors_with_tag(world,'HLTest')
    pc.set_view_target_with_blend(cam,0)
    actor,=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if 'BP_MHC_Anna_C1_Full' in a.get_name()]
    actor.set_actor_hidden_in_game(True)
    npc,=u.GameplayStatics.get_all_actors_with_tag(world,'HLImported')
    body=npc.skeletal_mesh_component
    assert body.get_skeletal_mesh_asset()==mesh
    for cmd in ('DisableAllScreenMessages','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.DepthOfFieldQuality 0','r.AntiAliasingMethod 2'):
        u.SystemLibrary.execute_console_command(world,cmd,pc)
    body.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    body.set_animation(anim);body.stop();body.set_play_rate(0.0);body.set_position(0,False)
    yield from wait(110)
    rows=[]
    for tag,i,ang,z,r,fov,jaw,blink in [
        ('front',0,0,585,330,58,0,0),('three',0,35,585,330,58,0,0),
        ('town',0,-20,585,600,58,0,0),('far',0,-20,585,1200,58,0,0),
        ('face',0,0,658,122,36,0,0),('turn',1,0,658,122,36,0,0),('return',2,0,658,122,36,0,0),
        ('jaw',3,0,658,122,36,.58,.94),('rest',4,0,658,122,36,0,0),
        ('back',4,160,590,340,58,0,0)]:
        body.set_position(i/30,False)
        for key,val in [('eyeBlinkLeft',blink),('eyeBlinkRight',blink),('jawOpen',jaw)]:
            body.set_morph_target(key,val)
        cam.camera_component.set_field_of_view(fov)
        focus=u.Vector(0,0,z)
        pos=focus+u.Vector(r*math.sin(math.radians(ang)),r*math.cos(math.radians(ang)),0)
        cam.set_actor_location_and_rotation(pos,u.MathLibrary.find_look_at_rotation(pos,focus),False,False)
        yield from wait(50)
        # Shader tasks can trigger Slate ticks before a new PIE camera frame.
        for _ in range(600):
            actual=u.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
            if (actual-pos).length()<.1:break
            yield
        else:raise RuntimeError('Camera not ready at '+tag)
        yield from wait(10)
        assert (u.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()-pos).length()<.1
        rows.append(dict(name=tag,time=u.GameplayStatics.get_time_seconds(world),camera=actual.to_tuple(),
            head=body.get_socket_transform(bone,u.RelativeTransformSpace.RTS_WORLD).rotation.to_tuple(),
            jaw=body.get_morph_target('jawOpen'),blink=body.get_morph_target('eyeBlinkLeft'),
            lod=body.get_predicted_lod_level(),materials=body.get_num_materials()))
        u.SystemLibrary.execute_console_command(world,'shot -nosuffix filename='+(dest/(tag+'.png')).as_posix(),pc)
        yield from wait(10)
    (dest/'frames.json').write_text(json.dumps(rows,indent=2))
    assert len(list(dest.glob('*.png')))==len(rows)
    level.editor_request_end_play()
    yield from wait(42)
    assert not level.is_in_play_in_editor()
    (dest/'complete.txt').write_text('verified %d frames'%len(rows))
work=main()
def tick(dt):
    try:
        next(work)
        return
    except StopIteration:pass
    except Exception:
        msg=traceback.format_exc()
        (dest/'error.txt').write_text(msg,encoding='utf8')
        u.log_error(msg)
        if level.is_in_play_in_editor():level.editor_request_end_play()
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

# Invoked inside a dedicated offscreen editor via ue_scene.py.
import math,traceback
dest=lab/'evidence'/run
dest.mkdir(exist_ok=False)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
def wait(n):
    for i in range(n):yield
def find(actor,kind,name):
    x,=[x for x in actor.get_components_by_class(kind) if x.get_name()==name]
    return x
def test():
    g,b=pair()
    assert level.load_level('/Game/Tests/L_Anna_C1')
    yield from wait(30)
    assert u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world().get_path_name()=='/Game/Tests/L_Anna_C1.L_Anna_C1'
    tools=u.get_editor_subsystem(u.EditorActorSubsystem)
    camera=tools.spawn_actor_from_class(u.CameraActor,u.Vector(0,118,660),u.Rotator(yaw=-90))
    camera.tags=['HLTest']
    camera.camera_component.set_field_of_view(36)
    props(camera.camera_component,constrain_aspect_ratio=False)
    actor,=[a for a in tools.get_all_level_actors() if 'BP_MHC_Anna_C1_Full' in a.get_name()]
    body=find(actor,u.SkeletalMeshComponent,'Body')
    factory=props(u.AnimSequenceFactory(),target_skeleton=get(body.get_skeletal_mesh_asset(),'skeleton'))
    seq=u.AssetToolsHelpers.get_asset_tools().create_asset('HLTurn',base,u.AnimSequence,factory)
    exact(seq,base+'/HLTurn')
    tr=body.get_socket_transform('head',u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
    ctrl=seq.controller
    ctrl.open_bracket('Humanoit turn',False)
    poses=[(0,0),(18,0),(36,0),(0,0),(-36,0),(-18,0),(0,0),(0,13),(0,-10),(0,0),(0,0)]
    try:
        ctrl.set_frame_rate(u.FrameRate(30,1),False)
        ctrl.set_number_of_frames(u.FrameNumber(len(poses)-1),False)
        assert ctrl.add_bone_curve('head',False)
        qs=[tr.rotation*u.Rotator(roll=a,yaw=n).quaternion() for a,n in poses]
        assert ctrl.set_bone_track_keys('head',[tr.translation]*len(qs),qs,[u.Vector(1,1,1)]*len(qs),False)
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
    face=find(actor,u.SkeletalMeshComponent,'Face')
    assert face.get_skeletal_mesh_asset()==load(mp)
    body=find(actor,u.SkeletalMeshComponent,'Body')
    hair=find(actor,u.GroomComponent,'Hair')
    def console(cmd):u.SystemLibrary.execute_console_command(world,cmd,pc)
    console('DisableAllScreenMessages')
    console('r.ScreenPercentage 100')
    console('r.MotionBlurQuality 0')
    console('r.DepthOfFieldQuality 0')
    console('r.AntiAliasingMethod 2')
    yield from wait(95)
    eye=face.get_socket_location('FACIAL_L_Eye')
    focus=u.Vector(0,eye.y-8,eye.z+1)
    def camera_at(angle):
        r=math.radians(angle)
        pos=focus+u.Vector(110*math.sin(r),110*math.cos(r),1)
        cam.set_actor_location_and_rotation(pos,u.MathLibrary.find_look_at_rotation(pos,focus),False,False)
        return pos
    cam_pos=camera_at(0)
    body.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    body.set_animation(seq);body.stop();body.set_play_rate(0.0);body.set_position(0,False)
    yield from wait(75)
    data=[]
    def photo(tag):
        actual=u.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
        assert (actual-cam_pos).length()<0.1
        data.append(dict(name=tag,time=u.GameplayStatics.get_time_seconds(world),camera=actual.to_tuple(),
            eye=face.get_socket_location('FACIAL_L_Eye').to_tuple(),head=face.get_socket_transform('head',u.RelativeTransformSpace.RTS_WORLD).rotation.to_tuple(),
            lod=face.get_predicted_lod_level(),groom=get(hair,'groom_asset').get_path_name(),visible=hair.is_visible()))
        console('shot -nosuffix filename='+(dest/(tag+'.png')).as_posix())
    photo('baseline')
    yield from wait(12)
    print('HL simulation',get(g,'hair_groups_physics')[0].export_text()[:250])
    hair.set_binding_asset(None)
    hair.set_groom_asset(g)
    hair.set_binding_asset(b)
    hair.set_material(0,load('/Game/Anna/HairE/MI_Chestnut'))
    hair.set_visibility(False)
    yield from wait(32)
    photo('off')
    yield from wait(12)
    hair.set_visibility(True)
    yield from wait(70)
    for i,p in enumerate(poses):
        assert get(hair,'binding_asset')==b and get(hair,'groom_asset')==g
        body.set_position(i/30,False)
        yield from wait(32)
        photo('f%02d'%i)
        yield from wait(8)
    for i in (-90,45,90,160):
        cam_pos=camera_at(i)
        yield from wait(40)
        photo('side'+str(i))
        yield from wait(8)
    yield from wait(25)
    (dest/'frames.json').write_text(json.dumps(data,indent=2))
    assert len(list(dest.glob('*.png')))==len(data)
    level.editor_request_end_play()
    yield from wait(45)
    assert not level.is_in_play_in_editor()
    (dest/'complete.txt').write_text('verified %d frames'%len(data))
work=test()
def tick(dt):
    try:
        next(work)
        return
    except StopIteration:pass
    except Exception:
        msg=traceback.format_exc()
        (dest/'error.txt').write_text(msg,encoding='utf8')
        u.log_error(msg)
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

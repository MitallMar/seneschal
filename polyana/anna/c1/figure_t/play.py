import json,traceback
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
stage=w.name=="Anna_T01"
out=w/run
out.mkdir()
def wait(n):
    for _ in range(n): yield

def play():
    label="FigureCam"+run
    cam=tools.spawn_actor_from_class(u.CameraActor,u.Vector(-35,128,664),u.Rotator(yaw=-75))
    cam.tags=[label]
    cam.camera_component.set_field_of_view(31)
    cam.camera_component.set_editor_property("constrain_aspect_ratio",False)
    yield from wait(10)
    level.editor_request_begin_play()
    for _ in range(600):
        yield
        game=editor.get_game_world()
        if game and u.GameplayStatics.get_player_controller(game,0): break
    assert game and "UEDPIE" in game.get_path_name()
    pc=u.GameplayStatics.get_player_controller(game,0)
    camera,=u.GameplayStatics.get_all_actors_with_tag(game,label)
    pc.set_view_target_with_blend(camera,0)
    actor,=[a for a in u.GameplayStatics.get_all_actors_of_class(game,u.Actor) if "BP_MHC_Anna_C1_Full" in a.get_name()]
    parts={c.get_name():c for c in actor.get_components_by_class(u.SkeletalMeshComponent)}
    body,face=parts["Body"],parts["Face"]
    sync,=[c for c in actor.get_components_by_class(u.ActorComponent) if c.get_class().get_name()=="LODSyncComponent"]
    hair,=[c for c in actor.get_components_by_class(u.GroomComponent) if c.get_name()=="Hair"]
    for key,n in [("groom_asset","Anna12D"),("binding_asset","Bind12D"),("physics_asset","PA_Hair")]:
        assert hair.get_editor_property(key)==u.load_asset("/Game/Anna/HairE/"+n)
    def cmd(s):u.SystemLibrary.execute_console_command(game,s,pc)
    cmd("DisableAllScreenMessages")
    cmd("r.ScreenPercentage 100")
    yield from wait(150)
    abp=body.get_post_process_instance()
    post=face.get_post_process_instance()
    print("FIGURE active",abp,post)
    assert "ABP_Anna_T_C" in abp.get_path_name() and "ABP_Anna_Trait" in post.get_path_name()
    rows=[]
    def record(n,dump=False,shot=False):
        post=face.get_post_process_instance()
        def joint(c,k):
            m=c.get_socket_transform(k,u.RelativeTransformSpace.RTS_COMPONENT)
            return [*m.translation.to_tuple(),*m.scale3d.to_tuple()]
        row=dict(name=n,body={k:joint(body,k) for k in ("head","pelvis","neck_01","neck_02","foot_l","foot_r","calf_l","thigh_l")},
            face={k:joint(face,k) for k in ("head","neck_01","neck_02")},
            curves=[abp.get_curve_value(k) for k in ("AnnaBustE","Slimt8","Curvea4T")],
            traits=[post.get_curve_value(k) for k in ("AnnaElf","AnnaChin01B")],
            lod=[c.get_predicted_lod_level() for c in (body,face)],
            jaw=post.get_curve_value("CTRL_expressions_jawOpen"),
            blink=post.get_curve_value("CTRL_expressions_eyeBlinkL"),
            eye=face.get_socket_rotation("FACIAL_L_Eye").to_tuple(),
            right=face.get_socket_rotation("FACIAL_R_Eye").to_tuple(),
            hair=sum(c.is_active() for c in actor.get_components_by_class(u.NiagaraComponent) if "Hair_" in c.get_name()))
        if stage and dump:
            row["render"]=[list(u.AnnaLabLibrary.sample_face(c)) for c in (body,face)]
            row["dump"]=[u.AnnaLabLibrary.dump_pose(c,run+"_"+n+p) for c,p in ((body,"b"),(face,"f"))]
        if not n.startswith("gaze"): print("FIGURE pose",n,row["lod"],row["body"]["head"],row["curves"],row["traits"],row["hair"])
        rows.append(row)
        if shot and not stage:cmd("shot -nosuffix filename="+(out/(n+".png")).as_posix())
    record("default")
    for lod in list(range(8))+[0]:
        sync.forced_lod=lod
        yield from wait(40)
        record("Tfront" if lod==0 and len(rows)==9 else f"lod{lod}",True)
    anim=u.load_asset("/Game/Anna/Lips/Gaze_Anim")
    assert anim.get_editor_property("skeleton")==face.get_skinned_asset().skeleton
    face.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
    face.set_animation(anim)
    face.set_position(0,False)
    yield from wait(60)
    for i in range(406):
        face.set_position(i/30,False)
        yield from wait(1)
        record(f"gaze{i:03}",i in (48,172,348),True)
        yield from wait(1)
    yield from wait(12)
    (out/"data.json").write_text(json.dumps(rows,indent=1))
    level.editor_request_end_play()
    yield from wait(55)
    assert not level.is_in_play_in_editor()
    tools.destroy_actor(cam)
    print("FIGURE DONE",run,len(rows))

task=play()
def tick(dt):
    try:
        next(task)
        return
    except StopIteration: pass
    except Exception:
        u.log_error(traceback.format_exc())
        if level.is_in_play_in_editor():level.editor_request_end_play()
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

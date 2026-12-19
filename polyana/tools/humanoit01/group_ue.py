"""Short PIE experiment with matched skeletal meshes, lights, material slots and animation.
Use on the disposable Anna W copy only, launched with -Realtime and a fresh run ID.
No editor level or animation is saved. The Unreal CSV profiler writes in Saved/Profiling/CSV.
"""
import math,time,traceback
dest=lab/'evidence'/run
dest.mkdir(exist_ok=False)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def wait(n):
    for _ in range(n):yield
def clip(case,sk):
    factory=props(u.AnimSequenceFactory(),target_skeleton=get(sk.get_skeletal_mesh_asset(),'skeleton'))
    name='HL'+case
    anim=exact(u.AssetToolsHelpers.get_asset_tools().create_asset(name,base,u.AnimSequence,factory),base+'/'+name)
    ctrl=anim.controller
    ctrl.open_bracket('Humanoit idle test',False)
    frames=90
    try:
        ctrl.set_frame_rate(u.FrameRate(30,1),False)
        ctrl.set_number_of_frames(u.FrameNumber(frames),False)
        for tag in ('Head','Spine1','LeftArm','RightArm','LeftForeArm','RightForeArm'):
            bone='mixamorig'+tag
            assert sk.get_bone_index(bone)>=0 and ctrl.add_bone_curve(bone,False)
            local=sk.get_socket_transform(bone,u.RelativeTransformSpace.RTS_PARENT_BONE_SPACE)
            q=sk.get_socket_transform(bone,u.RelativeTransformSpace.RTS_WORLD).rotation
            side=1 if sk.get_socket_location(bone).x>0 else -1
            keys=[]
            for i in range(frames+1):
                t=i*math.tau/frames
                if tag=='Head': angles=dict(yaw=24*math.sin(t),roll=4*math.sin(2*t))
                elif tag=='Spine1': angles=dict(yaw=5*math.sin(t-.1),pitch=1.5*math.cos(t))
                elif 'Fore' in tag: angles=dict(roll=-9+3*math.sin(t*2))
                else: angles=dict(pitch=-side*(22+1.6*math.cos(t)),roll=side*4*math.sin(t))
                keys.append(local.rotation*q.inversed()*u.Rotator(**angles).quaternion()*q)
            assert ctrl.set_bone_track_keys(bone,[local.translation]*len(keys),keys,[local.scale3d]*len(keys),False)
    finally:ctrl.close_bracket(False)
    return anim
def main():
    assert '-UseFixedTimeStep' not in u.SystemLibrary.get_command_line()
    cases=['CinderPlay','CinderFull','CinderStreet']
    meshes={case:load(f'{base}/{case}/{case}/SkeletalMeshes/{case}') for case in cases}
    m=meshes[cases[0]]
    slots=lambda mesh:[str(get(v,'material_slot_name')) for v in get(mesh,'materials')]
    mats=[get(v,'material_interface') for v in get(m,'materials')]
    assert len(mats)==13 and all(x.get_path_name().startswith(base+'/CinderPlay/') for x in mats)
    outfits={cases[0]:mats,cases[1]:mats,cases[2]:mats[:6]+[get(v,'material_interface') for v in get(meshes[cases[2]],'materials')[6:]]}
    for case,mesh in meshes.items():
        assert slots(mesh)==(slots(m) if case!=cases[2] else slots(m)[:6]+['Pleats','Knit'])
        assert all(get(get(mat,'parent'),'parent').get_path_name().startswith(base+'/CinderPlay/LocalMaterial/') for mat in outfits[case])
        assert len(mesh.get_all_morph_target_names())==51
    assert level.load_level('/Game/Tests/L_Anna_C1')
    yield from wait(30)
    assert editor.get_editor_world().get_path_name()=='/Game/Tests/L_Anna_C1.L_Anna_C1'
    tools=u.get_editor_subsystem(u.EditorActorSubsystem)
    camera=tools.spawn_actor_from_class(u.CameraActor,u.Vector(0,1150,1365),u.Rotator())
    camera.tags=['HLTest']
    camera.camera_component.set_field_of_view(58)
    props(camera.camera_component,constrain_aspect_ratio=False)
    # A distant key and a soft fill avoid the tight pool of the portrait lights.
    for j,(angle,yaw,intensity) in enumerate([(-40,-63,3.8),(-22,-150,1.8),(-38,84,1.9)]):
        light=tools.spawn_actor_from_class(u.DirectionalLight,u.Vector(0,0,1200+j*90),u.Rotator(pitch=angle,yaw=yaw))
        light.tags=['HLKey']
        lc=light.get_component_by_class(u.DirectionalLightComponent)
        lc.set_mobility(u.ComponentMobility.MOVABLE)
        lc.set_intensity(intensity)
        lc.set_cast_shadows(j==0)
    clips={}
    for i,case in enumerate(cases):
        sample=tools.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(0,0,500),u.Rotator())
        sample.tags=['HLProto']
        sk=sample.skeletal_mesh_component
        sk.set_skeletal_mesh_asset(meshes[case])
        sk.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        yield from wait(15)
        assert sk.get_num_bones()==52
        clips[case]=clip(case,sk)
        sample.set_actor_hidden_in_game(True)
        sk.set_visibility(False)
    coords=[(i,j) for i in range(8) for j in range(6)]
    coords.sort(key=lambda ij:(ij[0]!=3 or ij[1]!=0, (ij[0]+3*ij[1])%5,ij[1]))
    for n,(i,j) in enumerate(coords):
        pos=u.Vector((i-3.5)*116+(-1)**j*14, (2.5-j)*151,500)
        test=tools.spawn_actor_from_class(u.SkeletalMeshActor,pos,u.Rotator(yaw=(n*43%81)-40))
        test.tags=['HLGroup','HL%02d'%n]
        ac=test.skeletal_mesh_component
        ac.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        ac.set_skeletal_mesh_asset(m)
        ac.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        test.set_actor_hidden_in_game(True)
    yield from wait(32)
    level.editor_request_begin_play()
    for _ in range(1200):
        yield
        world=editor.get_game_world()
        if world and u.GameplayStatics.get_player_controller(world,0):break
    else: raise RuntimeError('No play world')
    assert 'UEDPIE' in world.get_path_name() and 'L_Anna_C1' in world.get_path_name()
    pc=u.GameplayStatics.get_player_controller(world,0)
    pawn=u.GameplayStatics.get_player_pawn(world,0)
    if pawn:pawn.set_actor_hidden_in_game(True)
    cam,=u.GameplayStatics.get_all_actors_with_tag(world,'HLTest')
    pc.set_view_target_with_blend(cam,0)
    actor,=[a for a in u.GameplayStatics.get_all_actors_of_class(world,u.Actor) if 'BP_MHC_Anna_C1_Full' in a.get_name()]
    actor.set_actor_hidden_in_game(True)
    for light in u.GameplayStatics.get_all_actors_of_class(world,u.Light):
        if not light.actor_has_tag('HLKey'):
            light.get_component_by_class(u.LightComponent).set_visibility(False)
    crowd=sorted(u.GameplayStatics.get_all_actors_with_tag(world,'HLGroup'),key=lambda a:str(a.tags[1]))
    assert len(crowd)==48
    pos=u.Vector(0,1150,1365)
    cam.set_actor_location_and_rotation(pos,u.MathLibrary.find_look_at_rotation(pos,u.Vector(0,0,585)),False,False)
    def cmd(s):u.SystemLibrary.execute_console_command(world,s,pc)
    for s in ('DisableAllScreenMessages','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.DepthOfFieldQuality 0','r.AntiAliasingMethod 2','t.MaxFPS 0','r.VSync 0','r.VSyncEditor 0','t.IdleWhenNotForeground 0'):
        cmd(s)
    yield from wait(90)
    pilot=job=='pilot'
    one=[(0,0),(0,1),(2,1),(1,1),(1,16),(2,16),(0,16),(0,48),(2,48),(1,48)]
    order=[(0,0),(0,48),(1,48),(2,48)] if pilot else one+list(reversed(one))+[one[i] for i in [5,6,4,9,7,8,2,3,1,0]]
    def set_group(case,n):
        outfit=outfits[case]
        for i,a in enumerate(crowd):
            body=a.skeletal_mesh_component
            active=i<n
            a.set_actor_hidden_in_game(not active)
            body.set_visibility(active)
            body.set_component_tick_enabled(active)
            if not active:continue
            body.set_editor_property('override_materials',[])
            if body.get_skeletal_mesh_asset()!=meshes[case]:
                body.set_skeletal_mesh_asset(meshes[case])
            body.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
            body.set_animation(clips[case])
            for j,mat in enumerate(outfit):body.set_material(j,mat)
            assert body.get_num_materials()==len(outfit)
            body.play(True)
            body.set_play_rate(.9+.02*(i%11))
            body.set_position((i*.371)%3,False)
            assert all(body.get_material(j)==mat for j,mat in enumerate(outfit))
    def check(n,case):
        bodies=[a.skeletal_mesh_component for a in crowd if a.skeletal_mesh_component.is_visible()]
        assert len(bodies)==n
        assert all(ac.get_predicted_lod_level()==0 and ac.is_playing() and ac.get_skeletal_mesh_asset()==meshes[case] for ac in bodies)
        actual=u.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
        assert (actual-pos).length()<.1
        return [b.get_position() for b in bodies]
    results=[]
    frames=110 if pilot else 200
    if not pilot:
        for i in (0,1,2):
            set_group(cases[i],48)
            yield from wait(190)
            check(48,cases[i])
    for step,(k,n) in enumerate(order):
        case=cases[k]
        set_group(case,n)
        tag=f'{run}_{step:02d}_{case}_{n}'
        (dest/'progress.txt').write_text(tag)
        yield from wait(124 if step==0 or pilot else 85)
        phases=check(n,case)
        def poses():
            return [a.skeletal_mesh_component.get_socket_transform('mixamorigHead',u.RelativeTransformSpace.RTS_WORLD).rotation.to_tuple() for a in crowd[:n]]
        before=poses()
        if pilot or step<len(one):
            cmd('shot -nosuffix filename='+(dest/(tag+'.png')).as_posix())
            yield from wait(35)
        cmd('csvprofile startfile='+tag)
        cmd('csvprofile frames='+str(frames))
        yield from wait(5)
        stamps=[]
        for _ in range(frames-10):
            stamps.append(time.perf_counter())
            yield
        after=check(n,case)
        moved=[sum((x-y)**2 for x,y in zip(a,b))**.5 for a,b in zip(before,poses())]
        yield from wait(45)
        results.append(dict(tag=tag,case=case,count=n,frames=frames,phases=phases,after=after,head_delta=moved,
            host_ms=[round((b-a)*1000,4) for a,b in zip(stamps,stamps[1:])]))
        (dest/'series.json').write_text(json.dumps(results))
    level.editor_request_end_play()
    yield from wait(48)
    assert not level.is_in_play_in_editor()
    (dest/'complete.txt').write_text('finished %d groups'%len(results))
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

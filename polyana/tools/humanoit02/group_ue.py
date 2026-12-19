"""Short PIE experiment with matched skeletal meshes, lights, material slots and animation.
Use on the disposable Anna W copy only, launched with -Realtime and a fresh run ID.
The benchmark does not save levels or animation. The Unreal CSV profiler writes in Saved/Profiling/CSV.
"""
import math,time,traceback
dest=lab/'evidence'/run
dest.mkdir(exist_ok=False)
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
def wait(n):
    for _ in range(n):yield
dispatch('stage.py')
def main():
    assert '-UseFixedTimeStep' not in u.SystemLibrary.get_command_line()
    meshes={case:mesh(case) for case in cases}
    m=meshes[cases[0]]
    outfits={}
    for case,asset in meshes.items():
        outfits[case]=[get(v,'material_interface') for v in get(asset,'materials')]
        assert len(outfits[case])==(7 if case.startswith('R02') else 8)
        assert all(mat.get_path_name().startswith(base+'/'+case+'/') for mat in outfits[case])
        for mat in outfits[case]:
            parent=get(mat,'parent')
            if mat.get_name()=='Trim':assert parent.get_path_name()==base+'/Shared/M_Trim.M_Trim'
            else:assert get(parent,'parent').get_path_name().startswith(base+'/Shared/')
        assert len(asset.get_all_morph_target_names())==51
    assert level.load_level('/Game/Tests/L_Anna_C1')
    yield from wait(30)
    assert editor.get_editor_world().get_path_name()=='/Game/Tests/L_Anna_C1.L_Anna_C1'
    tools=u.get_editor_subsystem(u.EditorActorSubsystem)
    camera=tools.spawn_actor_from_class(u.CameraActor,u.Vector(0,1150,1365),u.Rotator())
    camera.tags=['HLTest']
    camera.camera_component.set_field_of_view(58)
    props(camera.camera_component,constrain_aspect_ratio=False)
    stage(tools)
    clips={}
    for i,case in enumerate(cases):
        sample=tools.spawn_actor_from_class(u.SkeletalMeshActor,u.Vector(0,0,500),u.Rotator())
        sample.tags=['HLProto']
        sk=sample.skeletal_mesh_component
        sk.set_skeletal_mesh_asset(meshes[case])
        sk.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        yield from wait(15)
        assert sk.get_num_bones()==52
        check_scope([base+'/HL'+case])
        clips[case]=clip(case,sk)
        sample.set_actor_hidden_in_game(True)
        sk.set_visibility(False)
    coords=[(i,j) for i in range(8) for j in range(6)]
    coords.sort(key=lambda ij:(ij[1],ij[0]))
    for n,(i,j) in enumerate(coords):
        pos=u.Vector((i-3.5)*116+(-1)**j*14, (2.5-j)*151,500)
        test=tools.spawn_actor_from_class(u.SkeletalMeshActor,pos,u.Rotator(yaw=(n*43%81)-40))
        test.skeletal_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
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
    for s in ('r.BloomQuality 0','r.EyeAdaptationQuality 0','r.DynamicRes.OperationMode 0','DisableAllScreenMessages','r.ScreenPercentage 100','r.MotionBlurQuality 0','r.DepthOfFieldQuality 0','r.AntiAliasingMethod 2','t.MaxFPS 0','r.VSync 0','r.VSyncEditor 0','t.IdleWhenNotForeground 0'):
        cmd(s)
    yield from wait(90)
    pilot=job=='pilot'
    seed=19122026
    import random
    rnd=random.Random(seed)
    layouts=[10,48]
    # Two positions per block. Over five blocks each citizen occupies every column
    # of the ten-person group once. Every wide shot contains 4 or 5 of each citizen.
    sequence=[]
    for rep in range(1 if pilot else 5):
        for size in (layouts if rep%2==0 else layouts[::-1]):
            entries=[('empty',0,0),('mix',size,rep),('mix',size,rep+5)]
            entries.extend([(name,size,0) for name in (cases[:2] if pilot else cases)])
            if not pilot:rnd.shuffle(entries)
            sequence.extend([(rep,size,*v) for v in entries])
    def ids(name,n,shift):
        if name=='mix':return [cases[(i+shift)%len(cases)] for i in range(n)]
        return [name]*n
    def layout(size):
        if size==10:
            pos=u.Vector(0,832,951)
            coords=[u.Vector((i%5-2)*146+(-1)**(i//5)*26,(.5-i//5)*275,500) for i in range(10)]
        else:
            pos=u.Vector(0,1240,1435)
            coords=[u.Vector((i%8-3.5)*116+(-1)**(i//8)*14,(2.5-i//8)*151,500) for i in range(48)]
        cam.set_actor_location_and_rotation(pos,u.MathLibrary.find_look_at_rotation(pos,u.Vector(0,0,585)),False,False)
        for i,p in enumerate(coords):
            crowd[i].set_actor_location_and_rotation(p,u.Rotator(yaw=(i*43%61)-30),False,True)
            assert (crowd[i].get_actor_location()-p).length()<.1
        return pos
    def set_group(names):
        for i,a in enumerate(crowd):
            body=a.skeletal_mesh_component
            active=i<len(names)
            a.set_actor_hidden_in_game(not active)
            body.set_visibility(active)
            body.set_component_tick_enabled(active)
            if not active:continue
            case=names[i]
            body.set_editor_property('override_materials',[])
            if body.get_skeletal_mesh_asset()!=meshes[case]:
                body.set_skeletal_mesh_asset(meshes[case])
            body.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
            body.set_animation(clips[case])
            assert body.get_num_materials()==len(outfits[case])
            body.play(True)
            body.set_play_rate(.9+.02*(i%11))
            body.set_position((i*.371)%3,False)
            assert all(body.get_material(j)==mat for j,mat in enumerate(outfits[case]))
    def check(names,pos):
        bodies=[a.skeletal_mesh_component for a in crowd if a.skeletal_mesh_component.is_visible()]
        assert len(bodies)==len(names)
        for body,name in zip(bodies,names):
            assert body.get_predicted_lod_level()==0 and body.is_playing()
            assert body.get_skeletal_mesh_asset()==meshes[name]
            assert body.get_num_bones()==52
        actual=u.GameplayStatics.get_player_camera_manager(world,0).get_camera_location()
        assert (actual-pos).length()<.1
        return [b.get_position() for b in bodies]
    def poses(n):
        return [a.skeletal_mesh_component.get_socket_transform('mixamorigHead',u.RelativeTransformSpace.RTS_WORLD).rotation.to_tuple() for a in crowd[:n]]
    results=[]
    frames=110 if pilot else 200
    pos=layout(48)
    names=ids('mix',48,0)
    set_group(names)
    yield from wait(270)
    check(names,pos)
    if not pilot:
        for name in cases:
            names=ids(name,48,0)
            set_group(names)
            yield from wait(65)
            check(names,pos)
    for step,(rep,size,case,n,shift) in enumerate(sequence):
        pos=layout(size)
        names=ids(case,n,shift)
        set_group(names)
        tag=f'{run}_{step:03d}_{size}_{case}_{shift}'
        (dest/'progress.txt').write_text(tag)
        yield from wait(120 if pilot else 85)
        phases=check(names,pos)
        image=pilot or rep==0
        if image:
            cmd('shot -nosuffix filename='+(dest/(tag+'.png')).as_posix())
            yield from wait(42)
        before=poses(n)
        cmd('csvprofile startfile='+tag)
        cmd('csvprofile frames='+str(frames))
        yield from wait(5)
        stamps=[]
        for _ in range(frames-10):
            stamps.append(time.perf_counter())
            yield
        after=check(names,pos)
        moved=[sum((x-y)**2 for x,y in zip(a,b))**.5 for a,b in zip(before,poses(n))]
        yield from wait(42)
        results.append(dict(tag=tag,case=case,count=n,frames=frames,phases=phases,after=after,head_delta=moved,
              rep=rep,layout=size,shift=shift,names=names,shot=image,camera=pos.to_tuple(),seed=seed,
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

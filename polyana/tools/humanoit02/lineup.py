"""Persist the laboratory lineups and private, reusable idle sequences in the copy only."""
import traceback
dispatch('stage.py')
level=u.get_editor_subsystem(u.LevelEditorSubsystem)
editor=u.get_editor_subsystem(u.UnrealEditorSubsystem)
tools=u.get_editor_subsystem(u.EditorActorSubsystem)
def layouts():
    yield 'TownLineup',10,cases
    yield 'TownCrowd',48,[cases[i%10] for i in range(48)]
    for size in (10,48):
        yield 'Empty'+str(size),size,[]
        for case in cases:
            yield 'Only'+case+'x'+str(size),size,[case]*size
def new_level(name):
    target=base+'/'+name
    check_scope([target])
    assert not (lab/'UE59/Content'/(target[6:]+'.umap')).exists()
    assert not u.EditorAssetLibrary.does_asset_exist(target)
    assert level.new_level(target,False)
    assert editor.get_editor_world().get_path_name()==target+'.'+name
def make_camera(size):
    pos=u.Vector(0,832,951) if size==10 else u.Vector(0,1240,1435)
    rotation=u.MathLibrary.find_look_at_rotation(pos,u.Vector(0,0,585))
    camera=tools.spawn_actor_from_class(u.CameraActor,pos,rotation)
    camera.tags=['HLTest']
    camera.set_actor_label('Town viewpoint')
    props(camera,auto_activate_for_player=u.AutoReceiveInput.PLAYER0)
    camera.camera_component.set_field_of_view(58)
    props(camera.camera_component,constrain_aspect_ratio=False)
    pp=get(camera.camera_component,'post_process_settings')
    props(pp,override_auto_exposure_method=True,auto_exposure_method=u.AutoExposureMethod.AEM_MANUAL,
          override_auto_exposure_apply_physical_camera_exposure=True,auto_exposure_apply_physical_camera_exposure=False,
          override_auto_exposure_bias=True,auto_exposure_bias=0.,override_bloom_intensity=True,bloom_intensity=0.)
    props(camera.camera_component,post_process_settings=pp)
    return camera
def point(size,i):
    if size==10:return u.Vector((i%5-2)*146+(-1)**(i//5)*26,(.5-i//5)*275,500)
    return u.Vector((i%8-3.5)*116+(-1)**(i//8)*14,(2.5-i//8)*151,500)
def anim_path(name):return base+'/Idle'+name
def populate(size,names,create):
    stage(tools)
    make_camera(size)
    for i,case in enumerate(names):
        p=point(size,i)
        actor=tools.spawn_actor_from_class(u.SkeletalMeshActor,p,u.Rotator(yaw=(i*43%61)-30))
        body=actor.skeletal_mesh_component
        body.set_mobility(u.ComponentMobility.MOVABLE)
        body.set_collision_enabled(u.CollisionEnabled.NO_COLLISION)
        body.set_skeletal_mesh_asset(mesh(case))
        body.set_animation_mode(u.AnimationMode.ANIMATION_SINGLE_NODE)
        assert body.get_num_bones()==52
        actor.tags=['HLGroup','HL%02d'%i,case]
        actor.set_actor_label('%02d %s'%(i+1,case))
        path=anim_path(case)
        if create:
            check_scope([path])
            assert not u.EditorAssetLibrary.does_asset_exist(path)
            anim=clip(case,body,'Idle')
            save(anim,path)
        else:anim=load(path)
        data=props(u.SingleAnimationPlayData(),anim_to_play=anim,saved_looping=True,saved_playing=True,
                    saved_position=(i*.371)%3,saved_play_rate=.9+.02*(i%11))
        props(body,animation_data=data)
        assert (actor.get_actor_location()-p).length()<.02
def verify(name,size,names):
    world=editor.get_editor_world()
    assert world.get_path_name()==base+'/'+name+'.'+name
    actors=sorted(u.GameplayStatics.get_all_actors_with_tag(world,'HLGroup'),key=lambda a:str(a.tags[1]))
    assert len(actors)==len(names)
    cam,=u.GameplayStatics.get_all_actors_with_tag(world,'HLTest')
    assert get(cam,'auto_activate_for_player')==u.AutoReceiveInput.PLAYER0
    floor,=u.GameplayStatics.get_all_actors_with_tag(world,'HLFloor')
    assert floor.static_mesh_component.get_material(0)==load(floor_path)
    for i,(actor,case) in enumerate(zip(actors,names)):
        body=actor.skeletal_mesh_component
        assert (actor.get_actor_location()-point(size,i)).length()<.02
        assert body.get_skeletal_mesh_asset()==mesh(case)
        data=get(body,'animation_data')
        assert get(data,'anim_to_play')==load(anim_path(case))
        assert get(data,'saved_playing') and get(data,'saved_looping')
        assert abs(get(data,'saved_play_rate')-(.9+.02*(i%11)))<1e-4
        assert abs(get(data,'saved_position')-(i*.371)%3)<1e-4
    return dict(name=name,actors=len(actors),camera=cam.get_actor_location().to_tuple(),checked=True)
def production():
    reports=[]
    for name,size,names in layouts():
        target=base+'/'+name
        if job=='scene':
            (out/f'{run}-scene-created.txt').write_text(name,encoding='utf8')
            new_level(name)
            for _ in range(4):yield
            populate(size,names,name=='TownLineup')
            for _ in range(22 if name=='TownLineup' else 3):yield
            verify(name,size,names)
            assert level.save_current_level()
        else:
            assert level.load_level(target)
            for _ in range(3):yield
        reports.append(verify(name,size,names))
        (out/f'{run}-scene-progress.txt').write_text(name,encoding='utf8')
        yield
    assert level.load_level('/Engine/Maps/Entry')
    record(reports)
work=production()
def tick(dt):
    try:
        next(work)
        return
    except StopIteration:pass
    except Exception:
        msg=traceback.format_exc()
        (out/f'{run}_{job}.error').write_text(msg,encoding='utf8')
        u.log_error(msg)
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

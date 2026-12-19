"""PIE in a dedicated editor. Use the actual third-person pawn and camera."""
import traceback,math
g=u.GameplayStatics
world=editor.get_game_world()
assert world and 'L_TerrainTest' in world.get_path_name()
pc=g.get_player_controller(world,0)
p=g.get_player_character(world,0)
a,=g.get_all_actors_with_tag(world,'AnnaW')
parts={c.get_name():c for c in a.get_components_by_class(u.SkeletalMeshComponent)}
body,face,coat=[parts[k] for k in ('Body','Face','TravelW')]
out=work/'route'
out.mkdir()
rows=[]
def shoot(name):
    u.SystemLibrary.execute_console_command(world,'shot -nosuffix filename='+(out/(name+'.png')).as_posix(),pc)
def wait(n):
    for i in range(n):yield
def film():
    assert not p.mesh.is_visible() and coat.leader_pose_component==body
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages',pc)
    yield from wait(12)
    start=p.get_actor_location()
    def key(name,down):
        u.SystemLibrary.execute_console_command(world,'Input.'+('+' if down else '-')+'key '+name,pc)
    keys={0:['+A','+W'],17:['-A','+LeftShift'],36:['+SpaceBar'],39:['-SpaceBar'],54:['-W','+D'],74:['-D','+S'],97:['-LeftShift'],106:['-S']}
    shoot("start")
    yield from wait(6)
    capture=work.name=="Live"
    if capture:
        pc.set_control_rotation(u.Rotator(yaw=pc.get_control_rotation().yaw,pitch=-16))
        yield from wait(15)
    for i in range(126):
        for command in keys.get(i,[]):key(command[1:],command[0]=='+')
        yield
        assert coat.leader_pose_component==body and not p.mesh.is_visible()
        def bone(c,k):return c.get_socket_transform(k,u.RelativeTransformSpace.RTS_COMPONENT).translation.to_tuple()
        feet=[bone(body,k) for k in ['foot_l','foot_r']]
        row=dict(time=g.get_time_seconds(world),limit=p.character_movement.max_walk_speed,frame=i,loc=p.get_actor_location().to_tuple(),speed=p.get_velocity().length(),yaw=p.get_actor_rotation().yaw,
            air=p.character_movement.is_falling(),feet=feet,head=bone(body,'head'),face=bone(face,'head'),
            match=(body.get_socket_location('hand_l')-coat.get_socket_location('hand_l')).length(),
            drape=[coat.get_morph_target('Fitv10'+k) for k in 'LR'],
            w=body.get_post_process_instance().get_curve_value('AnnaFormW'),
            hair=sum(c.is_active() for c in a.get_components_by_class(u.NiagaraComponent)))
        rows.append(row)
        if capture or i in (0,10,19,30,39,48,58,66,74,90,100,119):shoot("move%03d"%i)
    yield from wait(15)
    (out/'run.json').write_text(json.dumps(rows,indent=1))
    print("ANNA RUN DONE",len(rows),start,p.get_actor_location())
task=film()
def tick(dt):
    try:
        next(task)
        return
    except StopIteration:pass
    except Exception:u.log_error(traceback.format_exc())
    for k in ('A','D','S','W','SpaceBar','LeftShift'):
        u.SystemLibrary.execute_console_command(world,'Input.-key '+k,pc)
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

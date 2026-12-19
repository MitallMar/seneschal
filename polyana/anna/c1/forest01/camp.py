"""Short PIE control at the original spawn. No changes to the level."""
import traceback
world=editor.get_game_world()
g=u.GameplayStatics
p=g.get_player_character(world,0)
pc=g.get_player_controller(world,0)
assert p.get_name().startswith("BP_ThirdPersonCharacter_C")
tag='Quinn' if p.mesh.is_visible() else 'Anna'
path=work/(tag+'Camp.json')
assert not path.exists()
def film():
    rows=[]
    p.character_movement.stop_movement_immediately()
    p.set_actor_location_and_rotation(u.Vector(-150,180,119.27),u.Rotator(yaw=64.35),False,True)
    for i in range(24):yield
    forward=u.MathLibrary.get_forward_vector(u.Rotator(yaw=64.35))
    jumped=False
    for i in range(100):
        v=p.get_velocity().length()
        q=p.get_actor_location()
        rows.append((i,v,*q.to_tuple(),p.character_movement.is_falling()))
        if q.y<530:p.add_movement_input(forward,1.,False)
        if q.y>377 and not jumped:
            p.jump()
            jumped=True
        yield
    p.stop_jumping()
    path.write_text(json.dumps(rows))
    print("CAMP",tag,max(row[1] for row in rows))
task=film()
def tick(dt):
    try:
        next(task)
        return
    except StopIteration:pass
    except Exception:u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

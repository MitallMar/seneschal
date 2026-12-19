"""Temporary views in PIE only. Restore the actual gameplay camera."""
import traceback
g=u.GameplayStatics
world=editor.get_game_world()
assert world and 'L_TerrainTest' in world.get_path_name()
pc=g.get_player_controller(world,0)
p=g.get_player_character(world,0)
a,=g.get_all_actors_with_tag(world,'AnnaW')
orig=pc.get_view_target()
path=work/"views"
path.mkdir(exist_ok=True)
assert not list(path.iterdir())
def wait(n):
    for i in range(n):yield
def film():
    u.SystemLibrary.execute_console_command(world,'DisableAllScreenMessages',pc)
    cam,=[x for x in g.get_all_actors_of_class(world,u.SceneCapture2D) if x.get_actor_label()=="GF_Capture"]
    saved=cam.get_actor_transform()
    try:
        pc.set_view_target_with_blend(cam,0)
        for k,ang,d,z,pitch in [('front',0,258,4,0),('three',-36,268,5,12),('side',82,265,4,12),('portrait',24,139,52,18),('rear',172,255,6,9)]:
            center=p.get_actor_location()+u.Vector(0,0,z)
            eye=center+u.MathLibrary.get_forward_vector(u.Rotator(yaw=p.get_actor_rotation().yaw+ang))*d+u.Vector(0,0,pitch)
            cam.set_actor_location_and_rotation(eye,u.MathLibrary.find_look_at_rotation(eye,center),False,True)
            yield from wait(24)
            u.SystemLibrary.execute_console_command(world,'shot -nosuffix filename='+(path/(k+'.png')).as_posix(),pc)
            yield from wait(2)
    finally:
        pc.set_view_target_with_blend(orig,0)
        cam.set_actor_transform(saved,False,True)
    print("ANNA CAMERA DONE")
task=film()
def tick(dt):
    try:
        next(task)
        return
    except StopIteration:pass
    except Exception:u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

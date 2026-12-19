"""Light isolation on a frozen pose in the temporary game world. No asset writes."""
import traceback
g=u.GameplayStatics
world=editor.get_game_world()
assert world and 'L_TerrainTest' in world.get_path_name()
pc=g.get_player_controller(world,0)
p=g.get_player_character(world,0)
a,=g.get_all_actors_with_tag(world,'AnnaW')
orig=pc.get_view_target()
path=work/"pearl"
path.mkdir()
def wait(n):
    for i in range(n):yield
def cmd(s):u.SystemLibrary.execute_console_command(world,s,pc)
def film():
    hair,=[h for h in a.get_components_by_class(u.GroomComponent) if h.get_name()=="Hair"]
    print("PEARL slots",[hair.get_material(i).get_name() if hair.get_material(i) else "-" for i in range(hair.get_num_materials())])
    for n in ('Pearl','Chestnut','Honey','Gold','Violet'):
        m=u.load_asset('/Game/Anna/HairE/MI_'+n)
        print("PEARL tint",n,m.get_vector_parameter_value('Tint'))
    cam,=[x for x in g.get_all_actors_of_class(world,u.SceneCapture2D) if x.get_actor_label()=="GF_Capture"]
    saved=cam.get_actor_transform()
    rate=p.mesh.get_editor_property('global_anim_rate_scale')
    p.mesh.set_editor_property('global_anim_rate_scale',0.)
    cmd('DisableAllScreenMessages')
    try:
        pc.set_view_target_with_blend(cam,0)
        center=p.get_actor_location()+u.Vector(0,0,57)
        eye=center+u.MathLibrary.get_forward_vector(u.Rotator(yaw=p.get_actor_rotation().yaw+24))*119+u.Vector(0,0,16)
        cam.set_actor_location_and_rotation(eye,u.MathLibrary.find_look_at_rotation(eye,center),False,True)
        yield from wait(35)
        for tag,flag in [('lit',''),('noPoint','PointLights'),('noSun','DirectionalLights'),('noSky','SkyLighting'),('noPost','PostProcessing'),('noDirect','DirectLighting'),('noSpec','Specular'),('again','')]:
            if flag:cmd('ShowFlag.'+flag+' 0')
            yield from wait(25)
            cmd('shot -nosuffix filename='+(path/(tag+'.png')).as_posix())
            yield from wait(3)
            if flag:cmd('ShowFlag.'+flag+' 2')
        print("PEARL DONE")
    finally:
        pc.set_view_target_with_blend(orig,0)
        cam.set_actor_transform(saved,False,True)
        p.mesh.set_editor_property('global_anim_rate_scale',rate)
task=film()
def tick(dt):
    try:
        next(task)
        return
    except StopIteration:pass
    except Exception:u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

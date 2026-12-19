"""Transient Groom slot 1 comparison in L_TerrainTest. Run via control.py."""
import traceback
g=u.GameplayStatics
world=editor.get_game_world()
assert world and 'L_TerrainTest' in world.get_path_name()
pc=g.get_player_controller(world,0)
p=g.get_player_character(world,0)
a,=g.get_all_actors_with_tag(world,'AnnaW')
orig=pc.get_view_target()
path=work/"fringe"
path.mkdir()
def wait(n):
    for i in range(n):yield
def cmd(s):u.SystemLibrary.execute_console_command(world,s,pc)
def film():
    hair,=[h for h in a.get_components_by_class(u.GroomComponent) if h.get_name()=="Hair"]
    pearl=hair.get_material(1)
    assert pearl.get_name()=='MI_Pearl'
    slots=[hair.get_material(i) for i in range(5)]
    def params(m):
        return [[getattr(m.get_vector_parameter_value("Tint"),c) for c in "rgba"]]+[m.get_scalar_parameter_value(k) for k in ("Roughness","Specular","Scatter")]
    print("FRINGE source",params(pearl))
    variants=[("O",pearl)]
    for tag,tint,values in [('A',(1,1,1),None),('B',(1,1,1),(.72,.12,.17)),('C',(.77,.89,1),(.72,.12,.055))]:
        m=u.MaterialLibrary.create_dynamic_material_instance(world,pearl)
        m.set_vector_parameter_value('Tint',u.LinearColor(*tint,1.))
        if values:
            for k,v in zip(("Roughness","Specular","Scatter"),values):m.set_scalar_parameter_value(k,v)
        print("FRINGE variant",tag,params(m))
        variants.append((tag,m))
    variants.append(('R',pearl))
    cam,=[x for x in g.get_all_actors_of_class(world,u.SceneCapture2D) if x.get_actor_label()=="GF_Capture"]
    saved=cam.get_actor_transform()
    rate=p.mesh.get_editor_property('global_anim_rate_scale')
    start=p.get_actor_transform()
    p.mesh.set_editor_property('global_anim_rate_scale',0.)
    cmd('DisableAllScreenMessages')
    rows=[]
    try:
        pc.set_view_target_with_blend(cam,0)
        for label,x,y,z,yaw in [('camp',-150,180,119.27,64.35),('bank',354,1210,59,-115.65),('path',181,572,58,64.35)]:
            p.set_actor_location_and_rotation(u.Vector(x,y,z),u.Rotator(yaw=yaw),False,True)
            yield from wait(35)
            center=p.get_actor_location()+u.Vector(0,0,57)
            eye=center+u.MathLibrary.get_forward_vector(u.Rotator(yaw=p.get_actor_rotation().yaw+24))*119+u.Vector(0,0,16)
            cam.set_actor_location_and_rotation(eye,u.MathLibrary.find_look_at_rotation(eye,center),False,True)
            yield from wait(65)
            for tag,m in variants:
                hair.set_material(1,m)
                yield from wait(28)
                assert hair.get_material(1)==m and all(hair.get_material(i)==slots[i] for i in (0,2,3,4))
                name=label+tag
                rows.append(dict(name=name,parameters=params(m),eye=cam.get_actor_location().to_tuple(),actor=p.get_actor_location().to_tuple(),head=p.mesh.get_socket_location('head').to_tuple()))
                cmd('shot -nosuffix filename='+(path/(name+'.png')).as_posix())
                yield from wait(3)
    finally:
        hair.set_material(1,pearl)
        pc.set_view_target_with_blend(orig,0)
        cam.set_actor_transform(saved,False,True)
        p.mesh.set_editor_property('global_anim_rate_scale',rate)
        p.set_actor_transform(start,False,True)
        cmd("EnableAllScreenMessages")
    assert len(rows)==len(list(path.glob('*.png')))==15 and hair.get_material(1)==pearl
    (path/'data.json').write_text(json.dumps(rows,indent=2))
    print("FRINGE DONE",len(rows))
task=film()
def tick(dt):
    try:
        next(task)
        return
    except StopIteration:pass
    except Exception:u.log_error(traceback.format_exc())
    u.unregister_slate_post_tick_callback(handle)
handle=u.register_slate_post_tick_callback(tick)

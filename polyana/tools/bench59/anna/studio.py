mat = u.load_asset(base + "/M_Suit")
assert mat


def paint(c, color):
    mi = c.create_dynamic_material_instance(0, mat)
    assert mi
    mi.set_vector_parameter_value("Color", u.LinearColor(*color, 1.0))
    return mi


suit = paint(body, (0.018, 0.075, 0.105))


def block(loc, scale, color):
    cube = spawn(u.StaticMeshActor, loc, {})
    mc = cube.static_mesh_component
    mc.set_mobility(u.ComponentMobility.MOVABLE)
    cube.set_actor_enable_collision(False)
    mc.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube"))
    cube.set_actor_scale3d(u.Vector(*scale))
    paint(mc, color)
    return cube


# Studio floor
floor = block((0, 0, 494.9), (22, 60, 0.1), (0.105, 0.13, 0.16))
back = block((-260, 0, 670), (0.1, 60, 4), (0.075, 0.12, 0.15))
cmd("DisableAllScreenMessages")
cmd("r.ScreenPercentage 100")
[str(body.get_material(0)), str(pc.get_view_target()), str(floor), str(back)]

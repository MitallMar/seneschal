def details(world):
    s = capture(world)
    s["actors"] = []
    for a in g.get_all_actors_of_class(world, u.Actor):
        for c in a.get_components_by_class(u.SkeletalMeshComponent):
            m = c.get_editor_property("skeletal_mesh_asset")
            if m:
                s["actors"].append(
                    (a.get_actor_label(), m.get_name(), c.get_num_bones())
                )
    return s


def camera(world):
    c = g.get_player_camera_manager(world, 0)
    if c:
        x = c.get_camera_location()
        r = c.get_camera_rotation()
        return [x.x, x.y, x.z, r.pitch, r.yaw, c.get_fov_angle()]
    return []


def mark(world, name):
    row = [time.time(), g.get_time_seconds(world), camera(world)]
    u.log("S59 " + name + " " + json.dumps(row))
    return row

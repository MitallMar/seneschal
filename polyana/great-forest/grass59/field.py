data = json.loads((work / "forest.json").read_text())
groups = data["groups"]
sub = u.get_engine_subsystem(u.SubobjectDataSubsystem)
V, R = u.Vector, u.Rotator
pose = V(119.033916, 839.202653, 46.968847), R(pitch=1.75, yaw=-49.228258)
wide = V(-310, 1390, 275), R(pitch=-16, yaw=-49.228258)


def spawn(cls, loc=V(), rot=R()):
    return act.spawn_actor_from_class(cls, loc, rot)


def add(g, index, mode):
    a = spawn(u.Actor, V(*g["loc"]))
    a.set_actor_label("Swamp_%03d" % index)
    h = sub.k2_gather_subobject_data_for_instance(a)[0]
    params = u.AddNewSubobjectParams(
        parent_handle=h, new_class=u.InstancedStaticMeshComponent
    )
    handle, reason = sub.add_new_subobject(params)
    c = a.get_component_by_class(u.InstancedStaticMeshComponent)
    assert c, str(reason)
    k = target(g["mesh"].split(".")[0], mode)
    assert c.set_static_mesh(u.load_asset(k))
    c.set_editor_property("instancing_random_seed", g["seed"])
    c.set_cast_shadow(True)
    c.set_cull_distances(*g["cull"])
    c.set_evaluate_world_position_offset(True)
    c.set_world_position_offset_disable_distance(g["wpo"])
    ts = []
    for row in g["rows"]:
        t = u.Transform()
        t.translation = V(*row[:3])
        t.rotation = u.Quat(*row[3:7])
        t.scale3d = V(*row[7:])
        ts.append(t)
    c.add_instances(ts, False, True, False)
    assert c.get_instance_count() == len(ts)
    return c


def new(mode):
    p = "/Game/Lab/L_" + mode
    check("/Game/Lab", [p])
    assert not (lab / "Content" / ("Lab/L_" + mode + ".umap")).exists()
    assert lev.new_level(p)
    assert ed.get_editor_world().get_path_name().split(".")[0] == p


def setup():
    ground = spawn(u.StaticMeshActor).static_mesh_component
    ground.set_static_mesh(u.load_asset("/Game/Lab/Ground"))
    ground.set_cast_shadow(False)
    sun = spawn(u.DirectionalLight, V(0, 0, 500), R(pitch=-9, yaw=110)).light_component
    sun.set_mobility(u.ComponentMobility.MOVABLE)
    sun.set_intensity(7)
    sun.set_editor_property("atmosphere_sun_light", True)
    spawn(u.SkyAtmosphere)
    sky = spawn(u.SkyLight, V(0, 0, 400)).light_component
    sky.set_mobility(u.ComponentMobility.MOVABLE)
    sky.set_real_time_capture(True)
    sky.set_intensity(1.2)
    point = spawn(u.PointLight, V(-4, 484, 3)).light_component
    point.set_mobility(u.ComponentMobility.MOVABLE)
    point.set_intensity(0.06)
    point.set_attenuation_radius(284.7)
    point.set_light_color(u.LinearColor(1, 0.45, 0.15, 1))
    for label, view in [("Close", pose), ("Wide", wide)]:
        cam = spawn(u.CameraActor, *view)
        cam.set_actor_label(label)
        if label == "Close":
            cam.set_editor_property(
                "auto_activate_for_player", u.AutoReceiveInput.PLAYER0
            )
        cc = cam.get_component_by_class(u.CameraComponent)
        cc.set_field_of_view(80)
        pp = cc.post_process_settings
        for key, v in [
            ("auto_exposure_min_brightness", 2.0),
            ("auto_exposure_max_brightness", 2.0),
            ("auto_exposure_bias", 3.75),
            ("motion_blur_amount", 0.0),
        ]:
            pp.set_editor_property("override_" + key, True)
            pp.set_editor_property(key, v)
        cc.set_editor_property("post_process_settings", pp)
    ed.set_level_viewport_camera_info(*wide)


def populate(mode):
    for i, g in enumerate(groups):
        add(g, i, mode)
    act.set_selected_level_actors([])
    assert lev.save_current_level()

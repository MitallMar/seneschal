# Выполняется в UE вместе с qa.py и tele.py. Камера и компоненты только из PIE.
def trial(tag, plan):
    world = ed.get_game_world()
    assert (
        world
        and world.get_path_name()
        == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
    )
    pc = g.get_player_controller(world, 0)
    assert pc and all(
        s.startswith("/Game/__ExternalActors__/Polyana/Maps/L_TerrainTest/")
        for s in dirty()
    )
    (cam,) = [
        a
        for a in g.get_all_actors_of_class(world, u.SceneCapture2D)
        if a.get_actor_label() == "GF_Capture"
    ]
    names = ["GF_WindTrees", "GF_StaticTrees", "Far_Forest_1"]
    groups = {
        a.get_actor_label(): a.get_components_by_class(u.InstancedSkinnedMeshComponent)
        for a in g.get_all_actors_of_class(world, u.Actor)
        if a.get_actor_label() in names
    }
    near, extra, far = [groups[k] for k in names]
    assert all(c.get_owner().get_world() == world for c in near + extra + far)
    wind = near[0].get_transform_provider()
    assert wind.get_name() == "Wind_TransformProvider"
    bias = "r.Shadow.Virtual.ResolutionLodBiasDirectional"
    acc = "r.Shadow.Virtual.AccumulateStats"
    gpu = "r.GPUCsvStatsEnabled"
    speed = "t.OverrideFPS"
    assert cv(gpu) == cv(speed) == cv(acc) == cv("r.DynamicRes.OperationMode") == 0
    assert cv("r.Shadow.Virtual.Enable") == cv("r.Shadow.Virtual.Cache") == 1
    assert cv("r.Nanite") == 1
    initial = capture(world)
    assert initial["data"]["GF_StaticTrees"] == [583, 583, 0, 24]
    assert initial["data"]["Far_Forest_1"] == [1226, 1226, 0, 7]
    lights = g.get_all_actors_of_class(world, u.DirectionalLight)

    def sun():
        return [
            (
                a.get_actor_label(),
                [getattr(a.get_actor_rotation(), k) for k in ("pitch", "yaw", "roll")],
                a.get_component_by_class(
                    u.DirectionalLightComponent
                ).get_editor_property("intensity"),
            )
            for a in lights
        ]

    light = sun()
    assert light
    out = work / tag
    out.mkdir()

    def savefile(name, obj):
        (out / name).write_text(json.dumps(obj))

    savefile(
        "plan.json", dict(plan=plan, light=light, initial=initial, play_dirty=dirty())
    )
    poses = [
        (420, 1080, 240, -18, -125),
        (119.033916, 839.202653, 46.968847, 1.75, -49.228258),
    ]
    moves = [(0, 0, 0, 0, 0), (34, 26, 34, 3, 14)]

    def cmd(s):
        u.SystemLibrary.execute_console_command(world, s, pc)

    def setwind(number, distant):
        for group, on in [(near, number > 0), (extra, number == 783), (far, distant)]:
            target = wind if on else None
            for c in group:
                if c.get_transform_provider() != target:
                    c.set_transform_provider(target)

    def verify(mode, number):
        local = mode in "GH"
        s = capture(world)
        a = s["data"]
        assert a["GF_WindTrees"] == [200, 200, min(200, number), 24], s
        assert a["GF_StaticTrees"] == [583, 583, max(0, number - 200), 24], s
        assert a["Far_Forest_1"] == (
            [1226, 1226, 0, 7]
            if local
            else [15717, 15717, 15717 if mode == "F" else 0, 7]
        ), s
        assert a["Far_Forest_2"] == (
            [124915, 0, 0, 7] if local else [110424, 110424, 0, 7]
        ), s
        assert (
            a["Far_Forest_3"] == [153275, 0 if local else 153275, 0, 7]
            and a["Far_Forest_4"][1] == 0
        ), s
        assert s["cv"] == [0 if local else 2, -1 if mode in "GL" else -1.5, 1], s
        assert cv(acc) == 0 and cv(speed) == 30 and cv(gpu) == 1 and sun() == light, (
            sun(),
            light,
        )
        return s

    def finish():
        u.unregister_slate_post_tick_callback(handle)
        if ed.get_game_world() == world:
            setwind(200, False)
            for key, v in [
                (acc, 0),
                (gpu, 0),
                (speed, 0),
                ("gf.Light.Mode", 0),
                (bias, -1.5),
            ]:
                cmd(f"{key} {v}")

    j = 0
    start = time.monotonic()
    rows = []

    def tick(dt):
        nonlocal j
        try:
            assert ed.get_game_world() == world and time.monotonic() - start < 600
            ix, n = divmod(j, 220)
            view, mode, number = plan[ix]
            key = f"{tag}{ix:02}"
            if n == 0:
                if j == 0:
                    cmd(speed + " 30")
                    cmd(gpu + " 1")
                    pc.set_view_target_with_blend(cam, 0)
                cmd("gf.Light.Mode " + ("0" if mode in "GH" else "2"))
                cmd(bias + (" -1" if mode in "GL" else " -1.5"))
            if n == 6:
                setwind(number, mode == "F")
            frac = min(1, max(0, (n - 80) / 89))
            target = [v + frac * m for v, m in zip(poses[view], moves[view])]
            x, y, z, p, yaw = target
            cam.set_actor_location_and_rotation(
                u.Vector(x, y, z), u.Rotator(pitch=p, yaw=yaw), False, True
            )
            rows.append(
                [
                    j,
                    g.get_time_seconds(world),
                    camera(world),
                    list(pc.get_viewport_size()),
                    target,
                    time.perf_counter(),
                ]
            )
            if n == 60:
                savefile(key + ".json", verify(mode, number))
            if n == 80:
                mark(world, "BW_START_" + key)
                cmd("csvprofile frames=90")
            if n == 170:
                mark(world, "BW_END_" + key)
            if n == 178:
                verify(mode, number)
                cmd("shot -nosuffix filename=" + (out / (key + ".png")).as_posix())
            if n == 190:
                cmd(acc + " -1")
            if n == 210:
                cmd(acc + " 0")
            j += 1
            if j == 220 * len(plan):
                finish()
                savefile("rows.json", rows)
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            finish()

    handle = u.register_slate_post_tick_callback(tick)


trial(tag, plan)

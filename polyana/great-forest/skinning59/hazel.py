def hazel(tag):
    w = validate()
    out = work / tag
    out.mkdir()
    folder = Path("C:/Polyana/_work/Skin59_1612") / tag
    folder.mkdir(parents=True)
    k = "t.OverrideFPS"
    old = cv(k)
    u.SystemLibrary.execute_console_command(w, k + " 30")
    start = time.monotonic()
    j = 0
    cam = None
    rows = []
    providers = []

    def tick(dt):
        nonlocal cam, j
        try:
            if time.monotonic() - start > 230:
                raise TimeoutError()
            world = ed.get_game_world()
            if not world or g.get_time_seconds(world) < 0.15:
                return
            assert "UEDPIE_0_L_TerrainTest" in world.get_path_name()
            pc = g.get_player_controller(world, 0)
            cmd = lambda x: u.SystemLibrary.execute_console_command(world, x, pc)
            if j == 0:
                cam = next(
                    a
                    for a in g.get_all_actors_of_class(world, u.SceneCapture2D)
                    if a.get_actor_label() == "GF_Capture"
                )
                pc.set_view_target_with_blend(cam, 0)
            if j == 0:
                assert cv("DynamicWind.OverrideAmplitude") < 0
                cam.set_actor_location_and_rotation(
                    u.Vector(440, 1080, 110), u.Rotator(pitch=12, yaw=23), False, True
                )
                mark(world, tag + " hazel")
            if j in (0, 155, 310):
                actor = next(
                    a
                    for a in g.get_all_actors_of_class(world, u.Actor)
                    if a.get_actor_label() == "GF_WindTrees"
                )
                comps = actor.get_components_by_class(u.InstancedSkinnedMeshComponent)
                if j == 0:
                    providers.extend(c.get_transform_provider() for c in comps)
                if j:
                    for c, p in zip(comps, providers):
                        c.set_transform_provider(p if j == 310 else None)
                assert all(
                    bool(c.get_transform_provider()) == (j != 155) for c in comps
                )
                mark(world, tag + " wind " + str(j))
            rows.append([j, time.time(), camera(world)])
            if j % 155 >= 65 and j % 155 % 10 == 5:
                cmd(f"shot -nosuffix filename={folder.as_posix()}/h{j}.png")
            if j == 464:
                (out / "rows.json").write_text(json.dumps(rows))
                stop()
            j += 1
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        u.SystemLibrary.execute_console_command(w, k + " " + str(old))
        lev.editor_request_end_play()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

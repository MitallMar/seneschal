def play(tag):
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
    poses = [
        (420, 1080, 240, -18, -125),
        (119.033916, 839.202653, 46.968847, 1.75, -49.228258),
        (250, 1150, 20, -12, 70),
        (420, 1080, 240, -18, -125),
    ]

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
            ix, n = divmod(j, 205)
            x, y, z, p, yaw = poses[ix]
            dx, dy, dz, dp, da = [
                (0, 0, 0, 0, 0),
                (34, 26, 34, 3, 14),
                (-68, 40, 58, 8, 20),
                (90, -95, -48, 5, 12),
            ][ix]
            q = min(1, max(0, (n - 66) / 95))
            cam.set_actor_location_and_rotation(
                u.Vector(x + q * dx, y + q * dy, z + q * dz),
                u.Rotator(pitch=p + q * dp, yaw=yaw + q * da),
                False,
                True,
            )
            rows.append([j, time.time(), camera(world), pc.get_viewport_size()])
            if n == 60:
                assert max(abs(a - b) for a, b in zip(rows[-1][2], poses[ix])) < 0.02, (
                    rows[-1]
                )
                mark(world, tag + " view " + str(ix))
                if ix == 0:
                    s = details(world)
                    check(s, True)
                    (out / "play.json").write_text(json.dumps(s))
            if n == 66:
                cmd("csvprofile frames=96")
            if n in (170, 180, 190, 200):
                cmd(f"shot -nosuffix filename={folder.as_posix()}/v{ix}_{n}.png")
            if j == 819:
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

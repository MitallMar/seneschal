def pose(tag):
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
            pawn = g.get_player_character(world, 0)
            loc = pawn.get_actor_location()
            mesh = pawn.mesh
            if j == 0:
                cam.set_actor_location_and_rotation(
                    u.Vector(loc.x + 350, loc.y + 80, loc.z + 80),
                    u.Rotator(pitch=-6, yaw=-167),
                    False,
                    True,
                )
                mark(world, tag + " Quinn")
            if j == 70:
                pawn.jump()
            if j == 77:
                pawn.stop_jumping()
            if j == 132:
                cam.set_actor_location_and_rotation(
                    u.Vector(420, 1080, 240), u.Rotator(pitch=27, yaw=-125), False, True
                )
                mark(world, tag + " crown")

            def bone(key):
                assert mesh.get_bone_index(key) >= 0
                x = mesh.get_bone_transform(key).translation
                return [x.x - loc.x, x.y - loc.y, x.z - loc.z]

            rows.append(
                [
                    j,
                    time.time(),
                    camera(world),
                    loc.z,
                    bone("hand_l"),
                    bone("foot_r"),
                    bone("head"),
                ]
            )
            if j in [60, 75, 82, 89, 99, 120] or (182 <= j <= 290 and j % 6 == 0):
                cmd(f"shot -nosuffix filename={folder.as_posix()}/p{j}.png")
            if j == 300:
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

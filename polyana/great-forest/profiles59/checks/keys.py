def hotkey(tag):
    w = validate()
    out = work / tag
    out.mkdir()
    start = time.monotonic()
    steps = [
        (1.7, "start"),
        (2, "down"),
        (2.4, "up"),
        (3, "flight"),
        (3.2, "down"),
        (3.5, "up"),
        (4.2, "ground"),
    ]

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        lev.editor_request_end_play()

    def tick(dt):
        try:
            if time.monotonic() - start > 160:
                raise TimeoutError()
            world = ed.get_game_world()
            if not world or g.get_time_seconds(world) < steps[0][0]:
                return
            assert (
                world.get_path_name()
                == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            )
            pc = g.get_player_controller(world, 0)
            _, op = steps.pop(0)
            if op in ("up", "down"):
                cmd = "Input.+key L 1" if op == "down" else "Input.-key L"
                u.SystemLibrary.execute_console_command(world, cmd, pc)
            else:
                status = capture(world)
                (out / (op + ".json")).write_text(json.dumps(status))
                check(status, op != "flight")
            if not steps:
                stop()
                (out / "ok").write_text("ok")
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

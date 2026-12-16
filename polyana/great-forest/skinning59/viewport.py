def viewport(tag):
    out = work / tag
    out.mkdir(parents=True)

    cmd = lambda x: u.SystemLibrary.execute_console_command(w, x)
    rows = []
    u.log("S59 viewport " + tag + " " + str(state()))

    def tick(dt):
        n = len(rows)
        poses = [
            (420, 1080, 240, -18, -125),
            (14570.8887, -10655.752, 11000, -3.5, 140),
            (420, 1080, 240, 27, -125),
        ]
        i, j = divmod(n, 190)
        if j == 0:
            x, y, z, p, yaw = poses[i]
            ed.set_level_viewport_camera_info(
                u.Vector(x, y, z), u.Rotator(pitch=p, yaw=yaw)
            )
        lev.editor_invalidate_viewports()
        rows.append([time.time(), ed.get_level_viewport_camera_info().__str__()])
        if j == 55:
            u.log("S59 " + tag + " " + str(i) + " " + str(rows[-1]))
            cmd("csvprofile frames=96")
        if n == 569:
            u.unregister_slate_post_tick_callback(handle)
            ed.set_level_viewport_camera_info(
                u.Vector(420, 1080, 240), u.Rotator(pitch=-18, yaw=-125)
            )
            cmd("rhi.DumpResourceMemory all Name=Skinning.Bone")
            (out / "rows.json").write_text(json.dumps(rows))

    handle = u.register_slate_post_tick_callback(tick)

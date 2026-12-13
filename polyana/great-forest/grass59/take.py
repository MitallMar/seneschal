"""Выполняется через client.py в отдельном редакторе. Каждый дубль в своей папке."""

import ctypes, time, traceback


def active():
    p = ctypes.c_ulong()
    api = ctypes.windll.user32
    api.GetWindowThreadProcessId(api.GetForegroundWindow(), ctypes.byref(p))
    return p.value == os.getpid()


def start(mode, tag, film=False):
    assert mode in ("Base", "Nano", "Area") and tag.isalnum()
    assert not lev.is_in_play_in_editor()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_map_packages()
    assert not u.EditorLoadingAndSavingUtils.get_dirty_content_packages()
    previous = u.SystemLibrary.get_console_variable_float_value("t.OverrideFPS")
    path = "/Game/Lab/L_" + mode
    assert lev.load_level(path)
    assert ed.get_editor_world().get_path_name().split(".")[0] == path
    out = work / (tag + mode)
    out.mkdir()
    u.SystemLibrary.execute_console_command(ed.get_editor_world(), "t.OverrideFPS 30")
    now = time.monotonic()
    rows = []

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        world = ed.get_game_world()
        if world:
            pc = u.GameplayStatics.get_player_controller(world, 0)
            for x in (
                "viewmode lit",
                "r.Nanite.Visualize None",
                "r.BufferVisualizationTarget None",
                "r.Shadow.Virtual.AccumulateStats 0",
                f"t.OverrideFPS {previous}",
            ):
                u.SystemLibrary.execute_console_command(world, x, pc)
            lev.editor_request_end_play()
        else:
            u.SystemLibrary.execute_console_command(
                ed.get_editor_world(), f"t.OverrideFPS {previous}"
            )

    def tick(dt):
        try:
            if time.monotonic() - now > 120:
                raise TimeoutError("PIE")
            world = ed.get_game_world()
            if not world:
                return
            assert world.get_path_name().endswith("_L_" + mode + ".L_" + mode)
            pc = u.GameplayStatics.get_player_controller(world, 0)
            if not pc:
                return
            cam = u.GameplayStatics.get_player_camera_manager(world, 0)

            def cmd(x):
                u.SystemLibrary.execute_console_command(world, x, pc)

            seconds = u.GameplayStatics.get_time_seconds(world)
            if seconds < 0.09 or (rows and seconds <= rows[-1][1] + 0.001):
                return
            i = len(rows)
            xyz = cam.get_camera_location()
            rows.append(
                [
                    i,
                    u.GameplayStatics.get_time_seconds(world),
                    active(),
                    xyz.x,
                    xyz.y,
                    xyz.z,
                    cam.get_fov_angle(),
                    *pc.get_viewport_size(),
                ]
            )
            if i == 0:
                cmd("r.Nanite.Visualize None")
                cmd("viewmode lit")
            if i == 10:
                cs = [
                    c
                    for a in u.GameplayStatics.get_all_actors_of_class(world, u.Actor)
                    for c in a.get_components_by_class(u.InstancedStaticMeshComponent)
                ]
                assert (
                    len(cs) == 500 and sum(c.get_instance_count() for c in cs) == 31783
                )
                assert all(
                    c.cast_shadow
                    and c.evaluate_world_position_offset
                    and (c.static_mesh.get_num_nanite_vertices() > 0)
                    == (mode != "Base")
                    for c in cs
                )
                cv = u.SystemLibrary.get_console_variable_int_value
                (out / "meta.json").write_text(
                    json.dumps(
                        dict(
                            pid=os.getpid(),
                            version=u.SystemLibrary.get_engine_version(),
                            world=world.get_path_name(),
                            count=len(cs),
                            cvars={
                                k: cv(k)
                                for k in (
                                    "r.Shadow.Virtual.Enable",
                                    "r.Nanite",
                                    "sg.ShadowQuality",
                                    "r.Shadow.Virtual.Cache",
                                    "r.ScreenPercentage",
                                    "r.VSync",
                                )
                            },
                            meshes=sorted(
                                set(c.static_mesh.get_path_name() for c in cs)
                            ),
                        ),
                        indent=2,
                    )
                )
            if tag.startswith("mask"):
                if i == 40:
                    cmd("viewmode visualizebuffer")
                    cmd("r.BufferVisualizationTarget ShadingModel")
                if i == 150:
                    wide = next(
                        a
                        for a in u.GameplayStatics.get_all_actors_of_class(
                            world, u.CameraActor
                        )
                        if a.get_actor_label() == "Wide"
                    )
                    pc.set_view_target_with_blend(wide, 0)
                if i in (90, 105, 120, 135, 210, 225, 240, 255):
                    cmd("shot -nosuffix filename=" + out.as_posix() + "/%03d.png" % i)
                if i == 260:
                    cmd("viewmode lit")
                    cmd("r.BufferVisualizationTarget None")
                end = 270
            elif film:
                if i == 150:
                    wide = next(
                        a
                        for a in u.GameplayStatics.get_all_actors_of_class(
                            world, u.CameraActor
                        )
                        if a.get_actor_label() == "Wide"
                    )
                    pc.set_view_target_with_blend(wide, 0)
                if 90 <= i < 150 or 210 <= i < 270:
                    cmd("shot -nosuffix filename=" + out.as_posix() + "/%03d.png" % i)
                if i == 276:
                    cmd("viewmode visualizenanite")
                if i == 277:
                    cmd("r.Nanite.Visualize Triangles")
                if i == 310:
                    cmd("shot -nosuffix filename=" + out.as_posix() + "/path.png")
                if i == 314:
                    cmd("r.Nanite.Visualize None")
                    cmd("viewmode lit")
                end = 320
            else:
                j = i % 430
                if i == 430:
                    wide = next(
                        a
                        for a in u.GameplayStatics.get_all_actors_of_class(
                            world, u.CameraActor
                        )
                        if a.get_actor_label() == "Wide"
                    )
                    pc.set_view_target_with_blend(wide, 0)
                if j == 130:
                    cmd("csvprofile frames=180")
                if j == 335:
                    cmd("r.Shadow.Virtual.AccumulateStats -1")
                if j == 405:
                    cmd("r.Shadow.Virtual.AccumulateStats 0")
                end = 855
            if i >= end:
                (out / "frames.json").write_text(json.dumps(rows))
                stop()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

"""Временные изменения камеры только в Play. Раздельные серии CSV, VSM и кадров."""

import ctypes, time, traceback

poses = [
    (119.033916, 839.202653, 46.968847, 1.75, -49.228258),
    (250, 1150, 20, -12, 70),
    (420, 1080, 240, -18, -125),
]


def focus():
    p = ctypes.c_ulong()
    api = ctypes.windll.user32
    api.GetWindowThreadProcessId(api.GetForegroundWindow(), ctypes.byref(p))
    return p.value == os.getpid()


def begin(tag, area, film=True):
    assert tag.isalnum()
    state = inspect_models(area)
    w = editor()
    out = work / tag
    out.mkdir()
    cv = u.SystemLibrary.get_console_variable_int_value
    prev = u.SystemLibrary.get_console_variable_float_value("t.OverrideFPS")
    assert cv("r.Shadow.Virtual.AccumulateStats") == 0
    assert cv("r.Shadow.Virtual.Enable") == cv("r.Nanite") == 1
    u.SystemLibrary.execute_console_command(w, "t.OverrideFPS 30")
    if area and tag == "after1":
        u.SystemLibrary.execute_console_command(
            w, "r.Shadow.Virtual.AccumulateStats -1"
        )
    rows = []
    start = time.monotonic()
    standard = tag.startswith("play")
    size = 385 if not standard else 340

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        game = ed.get_game_world()
        if game:
            pc = u.GameplayStatics.get_player_controller(game, 0)
            for x in ("r.Shadow.Virtual.AccumulateStats 0", f"t.OverrideFPS {prev}"):
                u.SystemLibrary.execute_console_command(game, x, pc)
            lev.editor_request_end_play()
        else:
            u.SystemLibrary.execute_console_command(editor(), f"t.OverrideFPS {prev}")

    def tick(dt):
        try:
            if time.monotonic() - start > 210:
                raise TimeoutError("PIE")
            world = ed.get_game_world()
            if not world:
                return
            assert (
                world.get_path_name()
                == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            )
            g = u.GameplayStatics
            pc = g.get_player_controller(world, 0)
            if not pc:
                return
            sec = g.get_time_seconds(world)
            if sec < 0.09 or (rows and sec <= rows[-1][1] + 0.001):
                return

            def command(x):
                u.SystemLibrary.execute_console_command(world, x, pc)

            i = len(rows)
            stage, j = divmod(i, size)
            camera = g.get_player_camera_manager(world, 0)
            pos, rot = camera.get_camera_location(), camera.get_camera_rotation()
            rows.append(
                [
                    i,
                    sec,
                    focus(),
                    pos.x,
                    pos.y,
                    pos.z,
                    rot.pitch,
                    rot.yaw,
                    camera.get_fov_angle(),
                    *pc.get_viewport_size(),
                ]
            )
            if i == 0:
                u.log("GrassMain: first measured PIE frame " + str(sec))
            if area and tag == "after1" and i == 100:
                command("r.Shadow.Virtual.AccumulateStats 0")
                (out / "warm.txt").write_text(str(sec))
            if j == 0 and not standard:
                actor = next(
                    a
                    for a in g.get_all_actors_of_class(world, u.SceneCapture2D)
                    if a.get_actor_label() == "GF_Capture"
                )
                assert "UEDPIE_0_L_TerrainTest" in actor.get_path_name()
                x, y, z, p, yaw = poses[stage]
                actor.set_actor_location_and_rotation(
                    u.Vector(x, y, z), u.Rotator(pitch=p, yaw=yaw), False, True
                )
                pc.set_view_target_with_blend(actor, 0)
            if i == 60:
                cs = [
                    c
                    for a in g.get_all_actors_of_class(world, u.Actor)
                    for c in a.get_components_by_class(u.InstancedStaticMeshComponent)
                    if c.static_mesh
                    and c.static_mesh.get_name().startswith("SM_tefocd1r_Var")
                    and c.cast_shadow
                ]
                counts = {
                    k: sum(
                        c.get_instance_count()
                        for c in cs
                        if c.static_mesh.get_path_name().split(".")[0] == k
                    )
                    for k in models
                }
                meta = dict(
                    tag=tag,
                    world=world.get_path_name(),
                    pid=os.getpid(),
                    version=u.SystemLibrary.get_engine_version(),
                    counts=counts,
                    groups=len(cs),
                    models=state,
                    wpo=sum(c.evaluate_world_position_offset for c in cs),
                    cvars={
                        k: cv(k)
                        for k in (
                            "r.Nanite",
                            "r.Shadow.Virtual.Enable",
                            "r.Shadow.Virtual.Cache",
                            "sg.ShadowQuality",
                            "r.VSync",
                            "r.ScreenPercentage",
                        )
                    },
                )
                (out / "meta.json").write_text(json.dumps(meta, indent=2))
                assert (
                    sum(counts.values()) == 31783 and len(cs) == meta["wpo"] == 500
                ), meta
                assert all(
                    bool(c.static_mesh.get_num_nanite_vertices()) == area for c in cs
                )
            if j == 115:
                assert (
                    max(
                        abs(a - b)
                        for a, b in zip(
                            rows[-1][3:8],
                            (-281.13045, -93.03874, 128.40931, 0, 64.34674)
                            if standard
                            else poses[stage],
                        )
                    )
                    < 0.02
                ), rows[-1]
            if j == 125:
                command("csvprofile frames=120")
            if j == 260:
                command("r.Shadow.Virtual.AccumulateStats -1")
            if j == 320:
                command("r.Shadow.Virtual.AccumulateStats 0")
            if film and 333 <= j < 378:
                command(
                    "shot -nosuffix filename="
                    + out.as_posix()
                    + "/%03d.png" % (stage * 45 + j - 333)
                )
            if i == size * (1 if standard else len(poses)) - 1:
                (out / "frames.json").write_text(json.dumps(rows))
                stop()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

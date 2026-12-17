"""One-off PIE benchmark. Never modify a component of the editor world."""


def bench(tag, plan, frames=96, still=False):
    guard()
    assert len(set(m for m, v in plan)) == 1
    assert tag.isalnum() and frames in (48, 96) and plan
    assert all(v in range(4) for mode, v in plan)
    assert cv("t.OverrideFPS") == 0 and cv("r.GPUCsvStatsEnabled") == 0
    assert cv("r.Shadow.Virtual.Cache") == 1 and cv("r.VSync") == 0
    out = work / tag
    out.mkdir()
    poses = [
        (420, 1080, 240, -18, -125),
        (119.033916, 839.202653, 46.968847, 1.75, -49.228258),
        (250, 1150, 20, -12, 70),
        (420, 1080, 240, -18, -125),
    ]
    moves = [
        (0, 0, 0, 0, 0),
        (34, 26, 34, 3, 14),
        (-68, 40, 58, 8, 20),
        (90, -95, -48, 5, 12),
    ]
    span = frames + 89
    fixed = "-BogFixed" in u.SystemLibrary.get_command_line()
    rows = []
    start = time.monotonic()
    cam = None
    orig = {}
    extra = {}
    lens = {}
    pools = {}
    current = "A"
    stat = {}
    survey_data = json.loads((work / "survey.json").read_text())

    def setup(world):
        nonlocal cam
        s = capture(world)
        check(s, True)
        assert (
            settings() == [0.0, -1.0, 1.0]
            and "-SunTest1712" in u.SystemLibrary.get_command_line()
        )
        assert json.loads(json.dumps(sunlight(world))) == survey_data["sun"]
        cam = next(
            a
            for a in g.get_all_actors_of_class(world, u.SceneCapture2D)
            if a.get_actor_label() == "GF_Capture"
        )
        g.get_player_controller(world, 0).set_view_target_with_blend(cam, 0)
        x, y = rings(world)
        for m, c in x.items():
            b = y[m]
            assert (
                c.cast_shadow
                and not b.cast_shadow
                and not c.get_transform_provider()
                and not b.get_transform_provider()
            )
            src = records(c)
            assert src == [tuple(r[0]) for r in survey_data["trees"][m.get_name()]]
            orig[m] = src
            pools[m] = (c, b)
            extra[m] = []
            lens[m] = b.get_instance_count()
        stat.update(
            status=s,
            plan=plan,
            frames=frames,
            span=span,
            still=still,
            pid=os.getpid(),
            vars={
                k: cv(k)
                for k in (
                    "r.VSync",
                    "r.GPUCsvStatsEnabled",
                    "r.ScreenPercentage",
                    "r.Shadow.Virtual.Cache",
                    "sg.ShadowQuality",
                    "r.Nanite",
                    "t.OverrideFPS",
                )
            },
            tests=[],
        )
        (out / "setup.json").write_text(json.dumps(stat))

    def apply(mode, verify=False):
        nonlocal current
        assert mode == "A" or mode in (
            "S25",
            "S40",
            "S50",
            "S60",
            "S75",
            "S90",
            "S120",
            "Views",
            "Grass",
            "Camp",
            "Bank",
            "Arc",
            "Off",
        )
        if verify:
            assert current == mode
        total = 0
        for m, (c, b) in pools.items():
            src = orig[m]
            scores = survey_data["trees"][m.get_name()]
            mask = [visible(r[1], survey_data["sun"], mode) for r in scores]
            keep = [v for v, k in zip(src, mask) if k]
            move = [v for v, k in zip(src, mask) if not k]
            if mode != current:
                assert not extra[m] and current == "A"
                assert b.get_instance_count() == lens[m]
                c.clear_instances()
                if keep:
                    c.add_instances(
                        [tf(v) for v in keep], [0] * len(keep), False, False
                    )
                if move:
                    extra[m] = list(
                        b.add_instances(
                            [tf(v) for v in move], [0] * len(move), True, False
                        )
                    )
            assert c.get_instance_count() == len(keep)
            assert b.get_instance_count() == lens[m] + len(move)
            assert len(extra[m]) == len(move) and c.cast_shadow and not b.cast_shadow
            assert not c.get_transform_provider() and not b.get_transform_provider()
            if verify:
                assert records(c) == keep
                arr = b.get_editor_property("instance_data")
                assert [record(arr[j]) for j in range(lens[m], len(arr))] == move
            total += len(keep)
        current = mode
        if verify:
            stat["tests"].append([mode, total])
            (out / "setup.json").write_text(json.dumps(stat))

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        for key in ("t.OverrideFPS", "r.GPUCsvStatsEnabled"):
            u.SystemLibrary.execute_console_command(w, key + " 0")
        world = ed.get_game_world()
        if world and fixed:
            u.SystemLibrary.execute_console_command(
                world, "BogView.Set reset", g.get_player_controller(world, 0)
            )
        lev.editor_request_end_play()

    def tick(dt):
        try:
            if time.monotonic() - start > 600:
                raise TimeoutError()
            world = ed.get_game_world()
            if not world or g.get_time_seconds(world) < 0.15:
                return
            assert (
                world.get_path_name()
                == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            )
            pc = g.get_player_controller(world, 0)
            if not pc:
                return
            j = len(rows)
            if rows and g.get_time_seconds(world) <= rows[-1][4] + 0.001:
                return
            if j == 0:
                if fixed:
                    u.SystemLibrary.execute_console_command(
                        world, "BogView.Set fixed", pc
                    )
                setup(world)
            ix, n = divmod(j, span)
            mode, v = plan[ix]
            if n == 0:
                apply(mode)
                mark(world, tag + " " + str(ix) + " " + mode)
            if n == 30:
                apply(mode, True)
            q = 0 if still else min(1, max(0, (n - 66) / (frames - 1)))
            x, y, z, p, yaw = [a + b * q for a, b in zip(poses[v], moves[v])]
            cam.set_actor_location_and_rotation(
                u.Vector(x, y, z), u.Rotator(pitch=p, yaw=yaw), False, True
            )
            row = [
                j,
                time.time(),
                camera(world),
                pc.get_viewport_size(),
                g.get_time_seconds(world),
            ]
            rows.append(row)
            if n == 60:
                if fixed:
                    assert tuple(row[3]) == (2046, 1280), row
                assert max(abs(a - b) for a, b in zip(row[2], poses[v])) < 0.02, row
                assert (
                    settings() == [0.0, -1.0, 1.0] and cv("r.GPUCsvStatsEnabled") == 1
                )
            movie = tag.startswith("Movie") and ix == len(plan) - 1
            if movie and 66 <= n < 66 + frames:
                u.SystemLibrary.execute_console_command(
                    world,
                    f"shot -nosuffix filename={out.as_posix()}/move{n - 66:03}.png",
                    pc,
                )
            if n == 66:
                u.SystemLibrary.execute_console_command(
                    world, f"csvprofile frames={frames}", pc
                )
            if n in (40, frames + 74, frames + 82):
                u.SystemLibrary.execute_console_command(
                    world,
                    f"shot -nosuffix filename={out.as_posix()}/{ix:02}_{mode}_{v}_{n}.png",
                    pc,
                )
            if n == span - 1:
                (out / f"{ix:02}.json").write_text(json.dumps(rows[-span:]))
                if ix == len(plan) - 1:
                    apply(mode, True)
                    final = capture(world)
                    assert (
                        sum(final["data"][f"Far_Forest_{q}"][0] for q in (1, 2))
                        == 126141
                    )
                    assert final["cv"] == stat["status"]["cv"]
                    assert final["data"]["GF_WindTrees"] == [200, 200, 200, 24]
                    (out / "final.json").write_text(json.dumps(final))
                    (out / "done").write_text("ok")
                    stop()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    for setting in ("t.OverrideFPS 30", "r.GPUCsvStatsEnabled 1"):
        u.SystemLibrary.execute_console_command(w, setting)
    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

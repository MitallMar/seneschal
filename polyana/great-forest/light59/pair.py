"""Сравнение солнечных теней и дальности Lumen в игровом мире Forest59."""


def compare(tag, plan, per_pass=True):
    assert (
        tag.isalnum()
        and plan
        and all(m in "ABOQRST" and v in range(3) for m, v in plan)
    )
    radius = int(tag[1:4])
    assert radius in (100, 150, 200, 250, 500)
    scale = "r.Lumen.TraceDistanceScale"
    cf = u.SystemLibrary.get_console_variable_float_value
    prev = cf(scale)
    assert prev == 1
    dist = dict(Q=0.25, R=0.5, S=0.75, T=1)
    w = editor()

    assert not dirty()
    assert ed.get_game_world() is None
    cv = u.SystemLibrary.get_console_variable_int_value
    assert cv("r.Shadow.Virtual.AccumulateStats") == 0
    assert cv("r.Nanite") == cv("r.Shadow.Virtual.Enable") == 1
    old = cv("r.GPUCsvStatsEnabled")
    fps = u.SystemLibrary.get_console_variable_float_value("t.OverrideFPS")
    bias = "r.Shadow.Virtual.ResolutionLodBiasDirectional"
    default_bias = u.SystemLibrary.get_console_variable_float_value(bias)
    out = work / tag
    out.mkdir()

    def console(x):
        u.SystemLibrary.execute_console_command(w, x)

    console("t.OverrideFPS 30")
    if per_pass:
        console("r.GPUCsvStatsEnabled 1")
    log = []
    refs = []
    wind = {}
    groups = {key: [] for key in "GTNX"}
    started = time.monotonic()
    g = u.GameplayStatics

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        console(f"{bias} {default_bias}")
        console(f"{scale} {prev}")
        world = ed.get_game_world()
        if world:
            for x in (f"r.GPUCsvStatsEnabled {old}", f"t.OverrideFPS {fps}"):
                u.SystemLibrary.execute_console_command(
                    world, x, g.get_player_controller(world, 0)
                )
            lev.editor_request_end_play()
        else:
            console(f"r.GPUCsvStatsEnabled {old}")
            console(f"t.OverrideFPS {fps}")

    def casts(c, mode):
        return (
            tag.startswith("l")
            or mode not in "BQRST"
            or c.get_owner().get_actor_label()
            not in (
                "Far_Forest_2",
                "Far_Forest_3",
            )
        )

    moving = tag.startswith("m")
    stride = 232 if moving else 180
    target_cam = None

    def tick(dt):
        nonlocal target_cam

        try:
            if time.monotonic() - started > 600:
                raise TimeoutError()
            world = ed.get_game_world()
            if not world:
                return
            assert (
                world.get_path_name()
                == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            )
            pc = g.get_player_controller(world, 0)
            if not pc:
                return
            sec = g.get_time_seconds(world)
            if sec < 0.09 or (log and sec <= log[-1][1] + 0.001):
                return
            i = len(log)
            camera = g.get_player_camera_manager(world, 0)
            pos, rot = camera.get_camera_location(), camera.get_camera_rotation()
            row = [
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
                time.monotonic() - started,
            ]
            log.append(row)
            if i == 60:
                for a in g.get_all_actors_of_class(world, u.Actor):
                    for c in a.get_components_by_class(u.InstancedSkinnedMeshComponent):
                        if c.cast_shadow:
                            groups["T"].append(c)
                            label = a.get_actor_label()
                            kind = (
                                "F"
                                if label == "Far_Forest_1"
                                else "W"
                                if label == "GF_WindTrees"
                                else "P"
                                if label.startswith("PCGPartition")
                                else "S"
                            )
                            wind[c] = (
                                kind,
                                c.get_transform_provider(),
                                c.get_instance_count(),
                            )
                    for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                        obj = c.static_mesh
                        if obj and c.cast_shadow:
                            groups[
                                "G"
                                if obj.get_name().startswith("SM_tefocd1r_Var")
                                else "N"
                                if obj.get_num_nanite_vertices()
                                else "X"
                            ].append(c)
                        if (
                            obj
                            and obj.get_name().startswith("SM_tefocd1r_Var")
                            and c.cast_shadow
                        ):
                            assert c.get_owner().get_world() == world
                            refs.append((c, obj, c.mobility, c.get_instance_count()))
                assert all(
                    c.get_owner().get_world() == world
                    for members in groups.values()
                    for c in members
                )
                assert len(refs) == 500 and sum(r[3] for r in refs) == 31783
                assert sum(n for k, pr, n in wind.values() if k == "F" and pr) == 15717
                assert sum(n for k, pr, n in wind.values() if k == "W" and pr) == 200

                if radius < 500:
                    partition(wind, radius)
                assert all(
                    n == c.get_instance_count() for c, (_, pr, n) in wind.items()
                )
                assert (
                    sum(n for k, pr, n in wind.values() if k == "F")
                    + sum(n for k, pr, n in wind.values() if k == "S")
                    == 279999
                )
                (out / "setup.json").write_text(
                    json.dumps(
                        dict(
                            shadow_components={k: len(v) for k, v in groups.items()},
                            plan=plan,
                            counts={
                                k: sum(n for key, pr, n in wind.values() if key == k)
                                for k in "FWPS"
                            },
                            pid=os.getpid(),
                            per_pass=cv("r.GPUCsvStatsEnabled"),
                            groups=len(refs),
                            instances=sum(r[3] for r in refs),
                            mobility=str(refs[0][2]),
                        )
                    )
                )
            if i < 100:
                return
            ix, j = divmod(i - 100, stride)
            mode, view = plan[ix]
            if j == 0:
                a = next(
                    x
                    for x in g.get_all_actors_of_class(world, u.SceneCapture2D)
                    if x.get_actor_label() == "GF_Capture"
                )
                x, y, z, p, yaw = poses[view]
                a.set_actor_location_and_rotation(
                    u.Vector(x, y, z), u.Rotator(pitch=p, yaw=yaw), False, True
                )
                pc.set_view_target_with_blend(a, 0)
                target_cam = a

                for c, (kind, orig, n) in wind.items():
                    target = None if kind == "F" and mode != "O" else orig
                    if c.get_transform_provider() != target:
                        c.set_transform_provider(target)
                    if c.cast_shadow != casts(c, mode):
                        c.set_cast_shadow(casts(c, mode))
                for key, val in (
                    (bias, default_bias if mode == "O" else -1.0),
                    (scale, dist.get(mode, prev)),
                ):
                    if abs(cf(key) - val) > 0.001:
                        u.SystemLibrary.execute_console_command(
                            world, f"{key} {val}", pc
                        )
                u.log("Light59 " + tag + " " + str(ix) + " " + str((mode, view)))
            if j == 55:
                assert abs(cf(scale) - dist.get(mode, prev)) < 0.001
                assert abs(cf(bias) - (default_bias if mode == "O" else -1)) < 0.001
                for c, (kind, orig, n) in wind.items():
                    assert (
                        c.cast_shadow == casts(c, mode) and c.get_instance_count() == n
                    )
                    assert c.get_transform_provider() == (
                        None if kind == "F" and mode != "O" else orig
                    )
                assert all(
                    c.static_mesh == area
                    and c.mobility == mob
                    and c.get_instance_count() == n
                    and c.evaluate_world_position_offset
                    and c.cast_shadow == (mode != "G")
                    for c, area, mob, n in refs
                )
                assert cv("r.Shadow.Virtual.AccumulateStats") == 0
            if j == 64:
                assert max(abs(a - b) for a, b in zip(row[3:8], poses[view])) < 0.02, (
                    row
                )
                assert row[9] > 600 and row[10] > 400, row
                u.SystemLibrary.execute_console_command(
                    world, "csvprofile frames=90", pc
                )
            if moving and 64 <= j < 222:
                # A continuous dolly and pan. The CSV covers the first 90 frames,
                # and the last 60 images are captured outside profiling.
                q = (j - 64) / 157
                x, y, z, p, yaw = poses[view]
                dx, dy, dz, dp, da = [
                    (34, 26, 34, 3, 14),
                    (-68, 40, 58, 8, 20),
                    (90, -95, -48, 5, 12),
                ][view]
                target_cam.set_actor_location_and_rotation(
                    u.Vector(x + q * dx, y + q * dy, z + q * dz),
                    u.Rotator(pitch=p + q * dp, yaw=yaw + q * da),
                    False,
                    True,
                )
                if j >= 162:
                    u.SystemLibrary.execute_console_command(
                        world,
                        f"shot -nosuffix filename={out.as_posix()}/v{view}_{j - 162:03}.png",
                        pc,
                    )
            if j == 162 and not moving:
                u.SystemLibrary.execute_console_command(
                    world,
                    f"shot -nosuffix filename={(out / (str(ix) + '_' + mode + str(view) + '.png')).as_posix()}",
                    pc,
                )
            if j == stride - 1:
                (out / f"part{ix:02}.json").write_text(json.dumps(log[-stride:]))
                if ix == len(plan) - 1:
                    (out / "frames.json").write_text(json.dumps(log))
                    stop()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

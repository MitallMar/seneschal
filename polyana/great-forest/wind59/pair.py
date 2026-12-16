"""Перекрёстная проверка в Play. Порядок задаётся снаружи, G/T/N/X отключают тени одной группы только в игровой копии."""


def compare(tag, plan, per_pass=True):
    assert (
        tag.isalnum()
        and plan
        and all(m in "AGTNXFWPZfwpsDRBCLEH" and i in range(3) for m, i in plan)
    )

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
    last = None

    def stop():
        u.unregister_slate_post_tick_callback(handle)
        if any(m in "BL" for m, v in plan):
            console(f"{bias} {default_bias}")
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

    def casts(c, key, m):
        if (
            key == "T"
            and m in "EH"
            and c.get_owner().get_actor_label() == "Far_Forest_2"
        ):
            return False
        return m != key and (key != "T" or m != wind[c][0].lower())

    def provider(kind, orig, mode):
        if (
            mode in (kind, "Z")
            or (mode in "RCBLH" and kind == "F")
            or (mode == "D" and kind in "PF")
        ):
            return None
        return orig

    def tick(dt):
        nonlocal last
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
                if tag.startswith("ring"):
                    partition(wind)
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
            ix, j = divmod(i - 100, 180)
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
                for c, (kind, orig, n) in wind.items():
                    target = provider(kind, orig, mode)
                    if c.get_transform_provider() != target:
                        c.set_transform_provider(target)
                    if kind == "F" and any(m in "RC" for m, v in plan):
                        behavior = u.ShadowCacheInvalidationBehavior
                        val = (
                            behavior.RIGID
                            if mode == "R"
                            else behavior.STATIC
                            if mode == "C"
                            else behavior.AUTO
                        )
                        if c.shadow_cache_invalidation_behavior != val:
                            c.set_editor_property(
                                "shadow_cache_invalidation_behavior", val
                            )
                        assert c.shadow_cache_invalidation_behavior == val
                if any(m in "BL" for m, v in plan):
                    desired = {"B": -1.0, "L": -0.5}.get(mode, default_bias)
                    u.SystemLibrary.execute_console_command(
                        world, f"{bias} {desired}", pc
                    )
                    assert (
                        abs(
                            u.SystemLibrary.get_console_variable_float_value(bias)
                            - desired
                        )
                        < 0.001
                    )
                for key, members in groups.items():
                    for c in members:
                        if c.cast_shadow != (casts(c, key, mode)):
                            c.set_cast_shadow(casts(c, key, mode))
                last = (mode, view)
                u.log("GrassMain: " + tag + " " + str(ix) + " " + str(last))
            if j == 55:
                for c, (kind, orig, n) in wind.items():
                    target = provider(kind, orig, mode)
                    assert (
                        c.get_transform_provider() == target
                        and c.get_instance_count() == n
                    )
                assert all(
                    c.cast_shadow == casts(c, k, mode)
                    for k, v in groups.items()
                    for c in v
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
            if j == 162 and tag.startswith(("ring", "cam")):
                u.SystemLibrary.execute_console_command(
                    world,
                    f"shot -nosuffix filename={(out / (str(ix) + '_' + mode + str(view) + '.png')).as_posix()}",
                    pc,
                )
            if j == 179:
                (out / f"part{ix:02}.json").write_text(json.dumps(log[-180:]))
                if ix == len(plan) - 1:
                    (out / "frames.json").write_text(json.dumps(log))
                    stop()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

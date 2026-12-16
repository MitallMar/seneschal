"""One-off PIE benchmark. Never modify a component of the editor world."""


def bench(tag, plan, frames=96, still=False):
    guard()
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
    groups = {k: [] for k in "GTUPBYJ"}
    initial = {}
    near = {}
    start = time.monotonic()
    cam = None
    simple = None

    def setup(world):
        nonlocal simple, cam
        status = capture(world)
        check(status, True)
        assert settings()[0] == 0
        for a in g.get_all_actors_of_class(world, u.Actor):
            if a.get_actor_label() == "GF_Capture" and isinstance(a, u.SceneCapture2D):
                cam = a
            for c in a.get_components_by_class(u.InstancedSkinnedMeshComponent):
                if c.cast_shadow and c.get_instance_count():
                    label = a.get_actor_label()
                    group = (
                        "P"
                        if label.startswith("PCGPartition")
                        else "B"
                        if label == "GF_WindTrees"
                        else "Y"
                        if label == "Far_Forest_1"
                        else "J"
                    )
                    groups[group].append(c)
                    if group == "P":
                        center, ext, r = u.SystemLibrary.get_component_bounds(c)
                        near[c] = math.hypot(
                            max(0, abs(center.x) - ext.x), max(0, abs(center.y) - ext.y)
                        )
            for c in a.get_components_by_class(u.InstancedStaticMeshComponent):
                mesh = c.static_mesh
                if not mesh or not c.cast_shadow or not c.get_instance_count():
                    continue
                name = mesh.get_name()
                key = next(
                    (
                        k
                        for k, prefix in (
                            ("G", "SM_tefocd1r_Var"),
                            ("T", "SM_Grass_T"),
                            ("U", ("SM_rbdoo_Var", "SM_rbpof_Var")),
                        )
                        if name.startswith(prefix)
                    ),
                    None,
                )
                if key:
                    groups[key].append(c)
                    assert (
                        c.evaluate_world_position_offset
                        and not c.world_position_offset_disable_distance
                    )
                    assert (
                        c.is_visible()
                        and c.shadow_cache_invalidation_behavior
                        == u.ShadowCacheInvalidationBehavior.AUTO
                    )
                    center, ext, r = u.SystemLibrary.get_component_bounds(c)
                    near[c] = math.hypot(
                        max(0, abs(center.x) - ext.x), max(0, abs(center.y) - ext.y)
                    )
                    initial[c] = (c.get_instance_count(), c.get_material(0))
        assert cam and cam.get_world() == world
        assert all(
            c.get_owner().get_world() == world for cs in groups.values() for c in cs
        )
        counts = {
            k: [len(cs), sum(c.get_instance_count() for c in cs)]
            for k, cs in groups.items()
        }
        assert counts["G"] == [500, 31783], counts
        if any(m.startswith("M") for m, v in plan):
            simple = u.load_asset("/Engine/EngineMaterials/DefaultMaterial")
            assert (
                simple
                and simple.get_path_name()
                == "/Engine/EngineMaterials/DefaultMaterial.DefaultMaterial"
            )
        info = dict(
            near={
                k: [[round(near[c], 2), c.get_instance_count()] for c in cs]
                for k, cs in groups.items()
                if k in "GTUP"
            },
            counts=counts,
            status=status,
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
        )
        (out / "setup.json").write_text(json.dumps(info))
        g.get_player_controller(world, 0).set_view_target_with_blend(cam, 0)

    def apply(mode, verify=False):
        op = mode[0]
        keys = re.sub("[0-9]", "", mode[1:])
        if keys == "K":
            keys = "PBYJ"
        distance = int(re.sub("[^0-9]", "", mode) or "0") * 100
        assert op in "ASWHMDRFC" and set(keys) <= set(groups)
        for k, cs in groups.items():
            active = op if k in keys else "A"
            for c in cs:
                shadow = active != "S" and not (
                    active in ("C", "F") and near[c] > distance
                )
                if c.cast_shadow != shadow:
                    assert not verify
                    c.set_cast_shadow(shadow)
                if k in "PBYJ":
                    continue
                n, mat = initial[c]
                visible = active != "H"
                wpo = active != "W"
                dist = distance if active == "D" else 0
                material = simple if active == "M" else mat
                cache = (
                    u.ShadowCacheInvalidationBehavior.RIGID
                    if active in ("C", "R")
                    else u.ShadowCacheInvalidationBehavior.AUTO
                )
                if c.evaluate_world_position_offset != wpo:
                    assert not verify
                    c.set_evaluate_world_position_offset(wpo)
                if c.world_position_offset_disable_distance != dist:
                    assert not verify
                    c.set_world_position_offset_disable_distance(dist)
                if c.is_visible() != visible:
                    assert not verify
                    c.set_visibility(visible)
                if c.get_material(0) != material:
                    assert not verify
                    c.set_material(0, material)
                if c.shadow_cache_invalidation_behavior != cache:
                    assert not verify
                    c.set_editor_property("shadow_cache_invalidation_behavior", cache)
                if verify:
                    assert c.get_instance_count() == n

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
            movie = tag in ("First", "Second") and ix == len(plan) - 1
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
            if n in (frames + 74, frames + 82):
                u.SystemLibrary.execute_console_command(
                    world,
                    f"shot -nosuffix filename={out.as_posix()}/{ix:02}_{mode}_{v}_{n}.png",
                    pc,
                )
            if n == span - 1:
                (out / f"{ix:02}.json").write_text(json.dumps(rows[-span:]))
                if ix == len(plan) - 1:
                    (out / "done").write_text("ok")
                    stop()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            stop()

    for setting in ("t.OverrideFPS 30", "r.GPUCsvStatsEnabled 1"):
        u.SystemLibrary.execute_console_command(w, setting)
    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

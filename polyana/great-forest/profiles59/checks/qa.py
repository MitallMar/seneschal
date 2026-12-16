import hashlib, math, re, time, traceback

g = u.GameplayStatics
cv = u.SystemLibrary.get_console_variable_float_value


def settings():
    return [
        cv(k)
        for k in (
            "gf.Light.Mode",
            "r.Shadow.Virtual.ResolutionLodBiasDirectional",
            "r.Lumen.TraceDistanceScale",
        )
    ]


def validate():
    w = editor()
    assert not dirty()
    require = runpy.run_path(
        str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
    )["require_copy"]
    require(
        "C:/Polyana_Archive_2026-12-14/Unreal/Forest59_1212/Polyana.uproject",
        str(project),
        "5.9",
        "/Game/Polyana/Maps",
        ["/Game/Polyana/Maps/L_TerrainTest"],
    )
    return w


def capture(w, full=False):
    data = {}
    for a in g.get_all_actors_of_class(w, u.Actor):
        name = a.get_actor_label()
        if name not in (
            "Far_Forest_1",
            "Far_Forest_2",
            "Far_Forest_3",
            "Far_Forest_4",
            "GF_WindTrees",
            "GF_StaticTrees",
        ):
            continue
        row = [0, 0, 0, 0]
        for c in a.get_components_by_class(u.InstancedSkinnedMeshComponent):
            count = c.get_instance_count()
            row[0] += count
            row[1] += count if c.cast_shadow else 0
            row[2] += count if c.get_transform_provider() else 0
            row[3] += 1
        data[name] = row
    if full:
        values = []
        radii = []
        for a in g.get_all_actors_of_class(w, u.Actor):
            if a.get_actor_label() not in ("Far_Forest_1", "Far_Forest_2"):
                continue
            for c in a.get_components_by_class(u.InstancedSkinnedMeshComponent):
                m = c.get_editor_property("skinned_asset").get_name()
                for r in c.get_editor_property("instance_data"):
                    st = r.export_text()
                    values.append(hashlib.sha256((m + st).encode()).digest())
                    if a.get_actor_label() == "Far_Forest_1":
                        x, y = map(
                            float,
                            re.search(r"Translation=\(X=(.*?),Y=(.*?),Z=", st).groups(),
                        )
                        radii.append(math.hypot(x, y) * 0.01)
        data["layout"] = hashlib.sha256(b"".join(sorted(values))).hexdigest()
        data["max"] = max(radii)
    return dict(data=data, cv=settings(), world=w.get_path_name())


def check(s, ground):
    a = s["data"]
    assert s["cv"][1:] == ([-1, 1] if ground else [-1.5, 1]), s
    assert a["Far_Forest_1"] == (
        [1226, 1226, 0, 7] if ground else [15717, 15717, 15717, 7]
    ), s
    assert a["Far_Forest_2"] == (
        [124915, 0, 0, 7] if ground else [110424, 110424, 0, 7]
    ), s
    assert a["Far_Forest_3"] == [153275, 0 if ground else 153275, 0, 7], s
    assert a["GF_WindTrees"][:3] == [200, 200, 200], s
    assert a["Far_Forest_4"][1] == 0, s


def test(tag):
    w = validate()
    out = work / tag
    out.mkdir()
    original = capture(w, True)
    (out / "original.json").write_text(json.dumps(original))
    check(original, False)
    assert settings()[0] == 0
    start = time.monotonic()
    nxt = [2.5]
    stages = [0, 2, 1, 2, 0]

    def finish():
        u.unregister_slate_post_tick_callback(handle)
        if settings()[0] != 0:
            u.SystemLibrary.execute_console_command(w, "gf.Light.Mode 0")
        lev.editor_request_end_play()

    aimed = [False]

    def tick(dt):
        try:
            if time.monotonic() - start > 200:
                raise TimeoutError()
            world = ed.get_game_world()
            if not world:
                return
            if g.get_time_seconds(world) > 0.1 and not aimed[0]:
                assert (
                    world.get_path_name()
                    == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
                )
                actor = next(
                    a
                    for a in g.get_all_actors_of_class(world, u.SceneCapture2D)
                    if a.get_actor_label() == "GF_Capture"
                )
                actor.set_actor_location_and_rotation(
                    u.Vector(420, 1080, 240),
                    u.Rotator(pitch=-18, yaw=-125),
                    False,
                    True,
                )
                g.get_player_controller(world, 0).set_view_target_with_blend(actor, 0)
                aimed[0] = True
            if g.get_time_seconds(world) < nxt[0]:
                return
            assert (
                world.get_path_name()
                == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            )
            pc = g.get_player_controller(world, 0)
            i = 5 - len(stages)
            mode = stages.pop(0)
            s = capture(world, i in (0, 1, 3, 4))
            (out / f"state{i}.json").write_text(json.dumps(s))
            assert s["cv"][0] == mode
            check(s, mode != 2)
            if "layout" in s["data"]:
                assert s["data"]["layout"] == original["data"]["layout"], (
                    "layout changed"
                )
            if stages:
                if i < 2:
                    u.SystemLibrary.execute_console_command(
                        world,
                        f"shot -nosuffix filename={out.as_posix()}/camp{i}.png",
                        pc,
                    )
                u.SystemLibrary.execute_console_command(
                    world, "gf.Light.Mode " + str(stages[0]), pc
                )
                nxt[0] = g.get_time_seconds(world) + 1.2
            else:
                finish()
                (out / "ok").write_text("ok")
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            finish()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

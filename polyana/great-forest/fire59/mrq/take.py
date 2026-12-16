def params():
    pkg = "/Game/Polyana/FX/NS_Campfire_Fluid"
    runpy.run_path(
        str(Path.home() / ".codex/skills/unreal-editor-automation/scripts/guard.py")
    )["require_copy"](
        "C:/Polyana_Archive_2026-12-14/Unreal/Forest59_1212/Polyana.uproject",
        str(project),
        "5.9",
        "/Game/Polyana/FX",
        [pkg],
    )
    path = (
        pkg
        + ".NS_Campfire_Fluid:Grid3D_Gas_Master_Emitter.NiagaraVolumeRendererProperties_1"
    )
    m = next(
        x
        for x in u.ObjectIterator(u.NiagaraVolumeRendererProperties)
        if x.get_path_name() == path
    )
    return m, m.get_editor_property("material_parameters").copy()


def prepare(test):
    m, base = params()
    data = base.copy()
    vec = data.get_editor_property("vector_parameters")
    sc = data.get_editor_property("scalar_parameters")
    assert (
        len(vec) == 1
        and "Fire Color" in vec[0].export_text()
        and "G=2.850000" in vec[0].export_text()
    )
    assert ["TemperatureRange", "TemperatureOffset"] == [
        str(x.get_editor_property("material_parameter_name")) for x in sc
    ]
    if test:
        for arr, i, val in [
            (vec, 0, u.LinearColor(*test[:3], 1)),
            (sc, 0, test[3]),
            (sc, 1, test[4]),
        ]:
            el = arr[i].copy()
            el.set_editor_property("value", val)
            arr[i] = el
        data.set_editor_property("vector_parameters", vec)
        data.set_editor_property("scalar_parameters", sc)
        assert base.export_text() != data.export_text()

    def apply(v):
        if test:
            m.set_editor_property(
                "material_parameters", v, u.PropertyAccessChangeNotifyMode.NEVER
            )
            assert (
                m.get_editor_property("material_parameters").export_text()
                == v.export_text()
            )

    return lambda: apply(data), lambda: apply(base)


def movie(
    tag,
    warm=60,
    samples=1,
    aa_on=True,
    mode="base",
    count=45,
    test=None,
    overrides=None,
):
    validate()
    assert (
        state()[0] == 0
        and settings()[0] == 0
        and "FireMRQ1612" in u.SystemLibrary.get_command_line()
    )
    assert u.SystemLibrary.get_engine_version().startswith("5.9.0-61469031")
    assert ("ForestSparkTrial" in u.SystemLibrary.get_command_line()) == (
        tag in ("Trial", "Final", "Final4", "FinalB")
    )
    apply, restore = prepare(test)
    out = work / tag
    out.mkdir()
    sub = u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
    q = sub.get_queue()
    assert not sub.is_rendering() and len(q.get_jobs()) == 0
    seq = "/Game/Polyana/Cinematics/LS_GF_Fire"
    level = "/Game/Polyana/Maps/L_TerrainTest"
    job = q.allocate_new_job(u.MoviePipelineExecutorJob)
    job.sequence = u.SoftObjectPath(seq + ".LS_GF_Fire")
    job.map = u.SoftObjectPath(level + ".L_TerrainTest")
    job.job_name = "Profiles59Check"
    cfg = job.get_configuration()
    o = cfg.find_or_add_setting_by_class(u.MoviePipelineOutputSetting)
    o.output_directory = u.DirectoryPath(out.as_posix())
    o.output_resolution = u.IntPoint(1280, 720)
    o.file_name_format = "Fire.{frame_number}"
    o.override_existing_output = False
    o.use_custom_playback_range = True
    o.custom_start_frame = 0
    o.custom_end_frame = count
    cfg.find_or_add_setting_by_class(u.MoviePipelineDeferredPassBase)
    go = cfg.find_or_add_setting_by_class(u.MoviePipelineGameOverrideSetting)
    go.set_editor_property("game_mode_override", u.MoviePipelineGameMode)
    for name in (
        "cinematic_quality_settings",
        "use_lod_zero",
        "disable_hlods",
        "use_high_quality_shadows",
        "override_view_distance_scale",
        "flush_streaming_managers",
        "override_virtual_texture_feedback_factor",
        "flush_grass_streaming",
    ):
        go.set_editor_property(name, False)
    go.set_editor_property(
        "texture_streaming", u.MoviePipelineTextureStreamingMethod.NONE
    )
    aa = cfg.find_or_add_setting_by_class(u.MoviePipelineAntiAliasingSetting)
    aa.spatial_sample_count = 1
    aa.temporal_sample_count = samples
    aa.override_anti_aliasing = True
    aa.anti_aliasing_method = (
        u.AntiAliasingMethod.AAM_TSR if aa_on else u.AntiAliasingMethod.AAM_NONE
    )
    aa.engine_warm_up_count = warm
    aa.render_warm_up_frames = True
    aa.use_camera_cut_for_warm_up = False
    cfg.find_or_add_setting_by_class(u.MoviePipelineImageSequenceOutput_PNG)
    assert "FireMRQ1612" in u.SystemLibrary.get_command_line()
    if overrides:
        console = cfg.find_or_add_setting_by_class(
            u.MoviePipelineConsoleVariableSetting
        )
        for k, v in overrides.items():
            assert console.add_or_update_console_variable(k, v)
    start = time.monotonic()
    orig = int(settings()[0])
    S = {}

    def mode_set(n):
        u.SystemLibrary.execute_console_command(w, "gf.Light.Mode " + str(n))
        assert settings()[0] == n

    def vec(p):
        return [p.x, p.y, p.z]

    def collect(world, t):
        if not S:
            A = {
                a.get_actor_label(): a
                for a in g.get_all_actors_of_class(world, u.Actor)
            }
            sp = A["Fire_Sparks"].get_component_by_class(u.NiagaraComponent)
            glows = [
                c
                for c in sp.get_owner().get_components_by_class(u.StaticMeshComponent)
                if c.get_name().startswith("ForestGlow")
            ]
            if len(glows) != 40:
                return
            glows.sort(key=lambda c: int(c.get_name().split("_")[-1]))
            mid = [
                x
                for x in u.ObjectIterator(u.MaterialInstanceDynamic)
                if "MI_Campfire_Gas" in str(x.get_editor_property("parent"))
            ]
            if not mid:
                return
            assert len(mid) == 1, [x.get_path_name() for x in mid]
            m = mid[0]
            r = capture(world)
            r.update(
                values={
                    k: cv(k)
                    for k in (
                        "r.BloomQuality",
                        "r.EyeAdaptationQuality",
                        "r.AntiAliasingMethod",
                        "r.MotionBlurQuality",
                    )
                },
                gm=g.get_game_mode(world).get_class().get_name(),
                mid=m.get_path_name(),
                warm=warm,
                samples=samples,
                tsr=aa_on,
                mode=mode,
                original=orig,
                params=[
                    str(m.get_vector_parameter_value("Fire Color")),
                    m.get_scalar_parameter_value("TemperatureRange"),
                    m.get_scalar_parameter_value("TemperatureOffset"),
                ],
            )
            (out / "render.json").write_text(json.dumps(r))
            check(r, True)
            assert "UEDPIE" in world.get_path_name() and world.get_path_name().endswith(
                "L_TerrainTest.L_TerrainTest"
            )
            S.update(
                sp=sp,
                glows=glows,
                pot=A["Pot_Body"],
                mid=m,
                cam=g.get_player_camera_manager(world, 0),
                light=A["Fire_Light"].get_component_by_class(u.PointLightComponent),
                fl=A["Fire_Fluid"].get_component_by_class(u.NiagaraComponent),
            )
            if mode == "dark":
                S["light"].set_visibility(False)
        sp = S["sp"]
        m = S["mid"]
        c = m.get_vector_parameter_value("Fire Color")
        cam = S["cam"]
        lib = u.NiagaraSimCacheFunctionLibrary
        cache = lib.capture_niagara_sim_cache_immediate(
            lib.create_niagara_sim_cache(world), u.NiagaraSimCacheCreateParameters(), sp
        )
        pos = cache.read_position_attribute("Position", "Sparks")
        ids = cache.read_int_attribute("UniqueID", "Sparks")
        active = [a for a in S["glows"] if a.is_visible()]
        if "ForestSparkTrial" in u.SystemLibrary.get_command_line():
            by_id = {
                int(str(a.get_editor_property("component_tags")[0])): a for a in active
            }
            assert sorted(by_id) == sorted(ids)
            active = [by_id[k] for k in ids]
        pts = [a.get_world_location() for a in active]
        tr = S["pot"].get_actor_transform()

        def local(p):
            return vec(u.MathLibrary.inverse_transform_location(tr, p))

        row = dict(
            slots=[a.get_name() for a in active],
            t=t,
            cam=vec(cam.get_camera_location()),
            rot=str(cam.get_camera_rotation()).split("{")[-1],
            fov=cam.get_fov_angle(),
            color=[c.r, c.g, c.b],
            hidden=sp.get_editor_property("hidden_in_game"),
            light=S["light"].is_visible(),
            fl=S["fl"].is_active(),
            n=[len(ids), len(pts)],
            sparks=[
                [k, local(p), local(q), q.z - p.z, vec(q)]
                for k, p, q in zip(ids, pos, pts)
            ],
        )
        with (out / "path.jsonl").open("a") as f:
            print(json.dumps(row), file=f)

    def tick(dt):
        try:
            now = time.monotonic() - start
            if now > 180:
                raise TimeoutError()
            world = ed.get_game_world()
            if (
                world
                and g.get_time_seconds(world) > 0.1
                and not (out / "error.txt").exists()
            ):
                collect(world, g.get_time_seconds(world))
            if now > 1 and not sub.is_rendering() and not world:
                u.unregister_slate_post_tick_callback(handle)
                restore()
                mode_set(orig)
                assert list(q.get_jobs()) == [job]
                q.delete_job(job)
                (out / "done").write_text("ok")
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            if time.monotonic() - start > 180:
                u.unregister_slate_post_tick_callback(handle)
                restore()
                mode_set(orig)

    handle = None
    try:
        apply()
        mode_set(1)
        handle = u.register_slate_post_tick_callback(tick)
        u.log("FireCheck " + tag + " MRQ begin")
        sub.render_queue_with_executor(u.MoviePipelinePIEExecutor)
    except Exception:
        if handle is not None:
            u.unregister_slate_post_tick_callback(handle)
        restore()
        mode_set(orig)
        if not sub.is_rendering() and list(q.get_jobs()) == [job]:
            q.delete_job(job)
        raise

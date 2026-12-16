def movie(tag):
    validate()
    out = work / tag
    out.mkdir()
    sub = u.get_editor_subsystem(u.MoviePipelineQueueSubsystem)
    q = sub.get_queue()
    assert not sub.is_rendering() and len(q.get_jobs()) == 0
    seq = "/Game/Polyana/Cinematics/LS_GF_Flight"
    level = "/Game/Polyana/Maps/L_TerrainTest"
    job = q.allocate_new_job(u.MoviePipelineExecutorJob)
    job.sequence = u.SoftObjectPath(seq + ".LS_GF_Flight")
    job.map = u.SoftObjectPath(level + ".L_TerrainTest")
    job.job_name = "Profiles59Check"
    cfg = job.get_configuration()
    o = cfg.find_or_add_setting_by_class(u.MoviePipelineOutputSetting)
    o.output_directory = u.DirectoryPath(out.as_posix())
    o.output_resolution = u.IntPoint(960, 540)
    o.file_name_format = "Flight.{frame_number}"
    o.override_existing_output = False
    o.use_custom_playback_range = True
    o.custom_start_frame = 0
    o.custom_end_frame = 1364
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
    aa.temporal_sample_count = 1
    aa.override_anti_aliasing = True
    aa.anti_aliasing_method = u.AntiAliasingMethod.AAM_TSR
    aa.engine_warm_up_count = 24
    aa.render_warm_up_frames = True
    aa.use_camera_cut_for_warm_up = False
    cfg.find_or_add_setting_by_class(u.MoviePipelineImageSequenceOutput_PNG)
    start = time.monotonic()

    def tick(dt):
        try:
            now = time.monotonic() - start
            if now > 580:
                raise TimeoutError()
            world = ed.get_game_world()
            if world and g.get_time_seconds(world) > 0:
                row = mark(world, tag)
                with (out / "path.jsonl").open("a") as f:
                    f.write(json.dumps(row) + "\n")
            if (
                world
                and not (out / "render.json").exists()
                and g.get_time_seconds(world) > 0.1
            ):
                s = details(world)
                s["gm"] = g.get_game_mode(world).get_class().get_name()
                (out / "render.json").write_text(json.dumps(s))
            if now > 2 and not sub.is_rendering() and not world:
                assert q.get_jobs() == [job] or (
                    len(q.get_jobs()) == 1 and q.get_jobs()[0] == job
                )
                q.delete_job(job)
                u.unregister_slate_post_tick_callback(handle)
                (out / "done").write_text("ok")
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            u.unregister_slate_post_tick_callback(handle)

    handle = u.register_slate_post_tick_callback(tick)
    u.log("S59 " + tag + " MRQ begin")
    sub.render_queue_with_executor(u.MoviePipelinePIEExecutor)

"""Shore and swamp controls. No sequence or package writes."""


def movie(tag, name, first, count, warm=72, samples=1, width=1280):
    guard_water()
    path, lo, hi, num, den = sequence(name)
    assert tag.isalnum() and lo <= first < first + count <= hi
    assert width in (1280, 1920) and samples in (1, 2, 4, 8)
    aa_on = True
    out = work / tag
    out.mkdir()
    q = sub.get_queue()
    level = "/Game/Polyana/Maps/L_TerrainTest"
    orig = int(settings()[0])
    job = q.allocate_new_job(u.MoviePipelineExecutorJob)

    def mode_set(n):
        u.SystemLibrary.execute_console_command(w, "gf.Light.Mode " + str(n))
        assert settings()[0] == n

    def cleanup():
        if handle is not None:
            u.unregister_slate_post_tick_callback(handle)
        mode_set(orig)
        if not sub.is_rendering() and list(q.get_jobs()) == [job]:
            q.delete_job(job)

    handle = None
    start = time.monotonic()
    baseline = json.loads((work / "lake.json").read_text())["current"]
    current = {}

    def watch(world):
        mid = lake(world)
        if "id" not in current:
            assert mid != lake(w)
            assert params(mid) == baseline
            current["id"] = mid
            if tag.startswith("Olive"):
                mid.set_vector_parameter_value(
                    "DuckweedTint", u.LinearColor(0.27, 0.17, 0.12, 1)
                )
            if tag.startswith("Bare"):
                mid.set_scalar_parameter_value("DuckweedAmount", 0.0)
            current["values"] = params(mid)
        assert current["id"] == mid and current["values"] == params(mid)

    def tick(dt):
        try:
            elapsed = time.monotonic() - start
            world = ed.get_game_world()
            if (
                world
                and g.get_time_seconds(world) > 0.1
                and not (out / "error.txt").exists()
            ):
                cam = g.get_player_camera_manager(world, 0)
                if not cam:
                    return
                watch(world)
                if not (out / "render.json").exists():
                    s = capture(world)
                    check(s, True)
                    assert s["cv"][0] == 1
                    s.update(
                        lake=current["values"],
                        pid=os.getpid(),
                        tag=tag,
                        seq=path,
                        rate=[num, den],
                        first=first,
                        count=count,
                        width=width,
                        warm=warm,
                        samples=samples,
                    )
                    (out / "render.json").write_text(json.dumps(s))
                v = cam.get_camera_location()
                rot = cam.get_camera_rotation()
                with (out / "path.jsonl").open("a") as f:
                    print(
                        json.dumps(
                            [
                                g.get_time_seconds(world),
                                v.x,
                                v.y,
                                v.z,
                                rot.pitch,
                                rot.yaw,
                                rot.roll,
                                cam.get_fov_angle(),
                            ]
                        ),
                        file=f,
                    )
            if elapsed > 1 and not sub.is_rendering() and not world:
                cleanup()
                (out / "done").write_text(tag)
            elif elapsed > 360:
                raise TimeoutError()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            if time.monotonic() - start > 360:
                cleanup()

    try:
        job.sequence = u.SoftObjectPath(path)
        job.map = u.SoftObjectPath(level + ".L_TerrainTest")
        job.job_name = "Water" + tag
        cfg = job.get_configuration()
        o = cfg.find_or_add_setting_by_class(u.MoviePipelineOutputSetting)
        o.output_directory = u.DirectoryPath(out.as_posix())
        o.output_resolution = u.IntPoint(width, width * 9 // 16)
        o.file_name_format = "Water.{frame_number}"
        o.override_existing_output = False
        o.use_custom_playback_range = True
        o.custom_start_frame = first
        o.custom_end_frame = first + count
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
        mode_set(1)
        handle = u.register_slate_post_tick_callback(tick)
        u.log("BogWater1712 " + tag + " MRQ begin")
        sub.render_queue_with_executor(u.MoviePipelinePIEExecutor)
    except Exception:
        cleanup()
        raise

"""Run via control.py qa.py state.py fixture.py update.py play.py in a dedicated editor."""


def check_play():
    assert "-FireTempoInstalled" in u.SystemLibrary.get_command_line()
    assert verify(target) == target
    assert not (work / "play.json").exists()
    start = time.monotonic()
    samples = []

    def tick(dt):
        try:
            if time.monotonic() - start > 100:
                raise TimeoutError("Play")
            world = ed.get_game_world()
            if not world or g.get_time_seconds(world) < 0.5 + len(samples):
                return
            assert "UEDPIE" in world.get_path_name()
            assert world.get_path_name().endswith("L_TerrainTest.L_TerrainTest")
            actors = {a.get_actor_label(): a for a in g.get_all_actors_of_class(world, u.Actor)}
            flame, sparks = [
                actors[k].get_component_by_class(u.NiagaraComponent)
                for k in ("Fire_Fluid", "Fire_Sparks")
            ]
            timing = [flame.get_custom_time_dilation(), sparks.get_custom_time_dilation(),
                      g.get_global_time_dilation(world)]
            samples.append(dict(time=g.get_time_seconds(world), rates=timing,
                                active=flame.is_active(), mode=settings()[0]))
            assert abs(timing[0] - 0.55) < 1e-5 and timing[1:] == [1, 1]
            assert flame.is_active() and settings()[0] == 0
            if len(samples) < 3:
                return
            (work / "play.json").write_text(json.dumps(samples))
        except Exception:
            (work / "play-error.txt").write_text(traceback.format_exc() + repr(samples))
        u.unregister_slate_post_tick_callback(handle)
        lev.editor_request_end_play()

    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()


check_play()

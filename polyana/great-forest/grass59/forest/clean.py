"""Обычный Play без профайлера и команд статистики, камера игрока."""

import time, traceback, ctypes


def watch(tag):
    assert tag.isalnum()
    inspect_models(True)
    assert not dirty()
    out = work / tag
    out.mkdir()
    t = time.monotonic()
    rows = []

    def finish():
        u.unregister_slate_post_tick_callback(handle)
        if lev.is_in_play_in_editor():
            lev.editor_request_end_play()

    def tick(dt):
        try:
            if time.monotonic() - t > 145:
                raise TimeoutError()
            w = ed.get_game_world()
            if not w:
                return
            assert (
                w.get_path_name()
                == "/Game/Polyana/Maps/UEDPIE_0_L_TerrainTest.L_TerrainTest"
            )
            sec = u.GameplayStatics.get_time_seconds(w)
            cv = u.SystemLibrary.get_console_variable_int_value
            assert cv("r.Shadow.Virtual.AccumulateStats") == 0
            pid = ctypes.c_ulong()
            api = ctypes.windll.user32
            api.GetWindowThreadProcessId(api.GetForegroundWindow(), ctypes.byref(pid))
            rows.append([sec, time.monotonic() - t, pid.value == os.getpid()])
            if sec > 15 and len(rows) > 200:
                (out / "frames.json").write_text(json.dumps(rows))
                (out / "warm.txt").write_text(str(sec))
                finish()
        except Exception:
            (out / "error.txt").write_text(traceback.format_exc())
            finish()

    assert u.SystemLibrary.get_console_variable_float_value("t.OverrideFPS") == 0
    handle = u.register_slate_post_tick_callback(tick)
    lev.editor_request_begin_play()

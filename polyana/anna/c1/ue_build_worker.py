"""Launch from a dedicated offscreen editor to allow TextureGraph to initialize."""

import runpy
import traceback
from pathlib import Path

import unreal as u

frame = 0


def tick(dt):
    global frame
    frame += 1
    if frame < 60:
        return
    u.unregister_slate_post_tick_callback(handle)
    try:
        path = (
            Path(u.Paths.convert_relative_path_to_full(u.Paths.project_dir()))
            / "Scripts/ue_assemble.py"
        )
        runpy.run_path(str(path))
        u.log("C1CHECK done")
    except Exception:  # noqa: BLE001
        u.log_error(traceback.format_exc())
    finally:
        u.SystemLibrary.quit_editor()


if "-AnnaC1Preview" in u.SystemLibrary.get_command_line():
    handle = u.register_slate_post_tick_callback(tick)
    u.log("C1CHECK worker started")

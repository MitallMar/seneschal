"""Second pass on the same transient board, with an explicit pose change as control."""

import traceback

import frame
import ue_capture
import unreal as u


def run(folder, out):
    frame.check(not out.exists(), "Use a new folder")
    out.mkdir()
    jobs = u._frame_lab[2]
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    state = {"n": 0}
    for _, c, t in jobs:
        c.set_world_location_and_rotation(
            u.Vector(-321, 177, 142), u.Rotator(yaw=7), False, True
        )

    def tick(dt):
        state["n"] += 1
        n = state["n"]
        try:
            if n in (30, 70):
                for kind, c, t in jobs:
                    d = frame.read(folder / (kind + ".png"))
                    state[kind] = ue_capture.snapshot(
                        c,
                        scene=d["scene"],
                        take=out.name + "-" + str(n) + "-" + kind,
                        index=0,
                        seconds=0.0,
                        conditions=dict(d["conditions"], warmup=30),
                        objects=d["objects"],
                    )
                    c.capture_scene()
            if n in (40, 80):
                for kind, c, t in jobs:
                    png = out / (
                        kind + ("_offset" if n == 40 else "_restored") + ".png"
                    )
                    u.RenderingLibrary.export_render_target(
                        world, t, str(out), png.name
                    )
                    frame.save(png, state[kind])
                    if n == 40:
                        ue_capture.restore(c, folder / (kind + ".png"))
            if n < 80:
                return
            (out / "done.txt").write_text("REPLAY OK", encoding="utf8")
        except Exception:  # noqa: BLE001 - report all callback failures to the MCP driver
            (out / "failure.txt").write_text(traceback.format_exc(), encoding="utf8")
        u.unregister_slate_post_tick_callback(state["cb"])

    state["cb"] = u.register_slate_post_tick_callback(tick)
    u._frame_replay = (state, tick, jobs)
    return "scheduled"

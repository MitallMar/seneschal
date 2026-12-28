"""Use only in the isolated, unsaved FrameLab/Entry editor via the Epic MCP driver."""

import json
import sys
import traceback
from pathlib import Path

import unreal as u

src = Path(__file__).resolve().parent
sys.path.insert(0, str(src))
import frame
import ue_capture


def run(out):
    board = json.loads((src / "board.json").read_bytes())
    w, h = board["size"]
    actors = u.get_editor_subsystem(u.EditorActorSubsystem)
    world = u.get_editor_subsystem(u.UnrealEditorSubsystem).get_editor_world()
    frame.check(world.get_path_name() == "/Engine/Maps/Entry.Entry", "Wrong map")
    rot = u.Rotator(yaw=board["yaw"])

    def xyz(a):
        return u.Vector(a[1] * 100, a[0] * 100, a[2] * 100)

    for i, point in enumerate(board["markers_m"]):
        ob = actors.spawn_actor_from_class(
            u.StaticMeshActor, xyz(point), rot, transient=True
        )
        s = ob.static_mesh_component
        s.set_mobility(u.ComponentMobility.MOVABLE)
        frame.check(
            s.set_static_mesh(u.load_asset("/Engine/BasicShapes/Cube.Cube")),
            "Cube missing",
        )
        ob.set_actor_scale3d(u.Vector(0.0001, board["edge_m"], board["edge_m"]))
        ob.set_actor_label("Marker" + str(i))
    jobs = []
    for kind in ("perspective", "orthographic"):
        ob = actors.spawn_actor_from_class(
            u.SceneCapture2D, xyz(board["camera_m"]), rot, transient=True
        )
        c = ob.capture_component2d
        c.set_editor_property("capture_every_frame", False)
        c.set_editor_property("capture_on_movement", False)
        c.set_editor_property("capture_source", u.SceneCaptureSource.SCS_BASE_COLOR)
        c.set_editor_property(
            "projection_type", getattr(u.CameraProjectionMode, kind.upper())
        )
        c.set_editor_property("fov_angle", board["hfov"])
        c.set_editor_property("ortho_width", board["ortho_width_m"] * 100)
        t = u.RenderingLibrary.create_render_target2d(
            world, w, h, u.TextureRenderTargetFormat.RTF_RGBA8
        )
        c.set_editor_property("texture_target", t)
        m = u.MinimalViewInfo()
        m.projection_mode = c.projection_type
        m.fov = c.fov_angle
        m.aspect_ratio = w / h
        m.ortho_width = c.ortho_width
        m.ortho_near_clip_plane = 1
        m.ortho_far_clip_plane = 2000
        c.set_editor_property(
            "custom_projection_matrix", m.calculate_projection_matrix()
        )
        c.set_editor_property("use_custom_projection_matrix", True)
        jobs.append((kind, c, t))
    state = {"ticks": 0}

    def tick(dt):
        state["ticks"] += 1
        n = state["ticks"]
        try:
            if n in (16, 45, 75):
                for kind, c, t in jobs:
                    state[kind] = ue_capture.snapshot(
                        c,
                        scene=board["name"],
                        take=out.name + "-" + kind,
                        index=0,
                        seconds=0.0,
                        conditions={
                            "light": "BaseColor",
                            "exposure": None,
                            "post": "off",
                            "warmup": n,
                            "lod": None,
                        },
                        objects=["Marker" + str(i) for i in range(5)],
                    )
                    c.capture_scene()
            if n in (55, 85):
                for kind, c, t in jobs:
                    png = out / (kind + ("_repeat" if n == 85 else "") + ".png")
                    frame.check(not png.exists(), "Output exists")
                    u.RenderingLibrary.export_render_target(
                        world, t, str(out), png.name
                    )
                    frame.save(png, state[kind])
            if n < 85:
                return
            (out / "done.txt").write_text("FrameLab OK", encoding="utf8")
        except Exception:  # noqa: BLE001 - report all callback failures to the MCP driver
            (out / "failure.txt").write_text(traceback.format_exc(), encoding="utf8")
        u.unregister_slate_post_tick_callback(state["cb"])

    state["cb"] = u.register_slate_post_tick_callback(tick)
    u._frame_lab = (state, tick, jobs)
    return "scheduled"

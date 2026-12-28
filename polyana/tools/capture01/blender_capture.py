"""Blender adapter for a single full-size pinhole/orthographic render."""

import bpy
import frame
from mathutils import Matrix


def snapshot(scene, *, scene_id, take, seconds, conditions, objects):
    r = scene.render
    frame.check(
        not (r.use_border or r.use_multiview or r.use_compositing and scene.use_nodes),
        "Use a single full-frame unwarped pass",
    )
    frame.check(r.resolution_percentage == 100, "Use final resolution at 100%")
    w, h = r.resolution_x, r.resolution_y
    dg = bpy.context.evaluated_depsgraph_get()
    cam = scene.camera.evaluated_get(dg)
    c = cam.data
    frame.check(c.type in ("PERSP", "ORTHO"), "Unsupported projection")
    view = cam.matrix_world.normalized().inverted()
    projection = cam.calc_matrix_camera(
        dg, x=w, y=h, scale_x=r.pixel_aspect_x, scale_y=r.pixel_aspect_y
    )
    out = frame.header(
        "blender",
        bpy.app.version_string,
        "perspective" if c.type == "PERSP" else "orthographic",
        [list(v) for v in view],
        [list(v) for v in projection],
        scene_id,
        r.engine,
        cam.name,
        take,
        scene.frame_current,
        seconds,
        [w, h],
        conditions,
        objects,
    )
    out["optics"] = {
        k: getattr(c, k)
        for k in [
            "lens",
            "sensor_fit",
            "sensor_width",
            "sensor_height",
            "shift_x",
            "shift_y",
            "clip_start",
            "clip_end",
            "ortho_scale",
        ]
    }
    out["optics"].update(
        m_per_unit=scene.unit_settings.scale_length,
        pixel_aspect=[r.pixel_aspect_x, r.pixel_aspect_y],
    )
    out["world_matrix"] = [list(r) for r in cam.matrix_world]
    if (
        cam.parent is None
        and not cam.constraints
        and cam.rotation_mode == "XYZ"
        and all(v == 0 for v in [*cam.delta_location, *cam.delta_rotation_euler])
    ):
        out["xyz_pose"] = [list(cam.location), list(cam.rotation_euler)]
    return out


def restore(scene, png):
    d = frame.read(png)
    frame.check(
        d["engine"] == "blender"
        and d["optics"]["m_per_unit"] == scene.unit_settings.scale_length,
        "World mismatch",
    )
    c = scene.camera
    frame.check(
        c.parent is None
        and not c.constraints
        and not c.animation_data
        and not c.data.animation_data,
        "Use a detached camera in a copy",
    )
    scene.render.resolution_x, scene.render.resolution_y = d["size"]
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x, scene.render.pixel_aspect_y = d["optics"][
        "pixel_aspect"
    ]
    c.data.type = "PERSP" if d["projection_type"] == "perspective" else "ORTHO"
    for k, v in d["optics"].items():
        if k not in ("m_per_unit", "pixel_aspect"):
            setattr(c.data, k, v)
    if "xyz_pose" in d:
        c.rotation_mode = "XYZ"
        c.delta_location = (0, 0, 0)
        c.delta_rotation_euler = (0, 0, 0)
        c.location, c.rotation_euler = d["xyz_pose"]
    else:
        c.matrix_world = (
            Matrix(d["world_matrix"])
            if "world_matrix" in d
            else Matrix(d["view"]).inverted()
        )
    bpy.context.view_layer.update()

"""Unreal 5.9 Python adapter. Dedicated, unjittered SceneCapture2D with explicit projection."""

import frame
import unreal as u


def columns(matrix):
    rows = [getattr(matrix, axis + "_plane") for axis in "xyzw"]
    return [[float(getattr(r, k)) for r in rows] for k in "xyzw"]


def restore(component, png):
    """Only for this adapter's dedicated calibration captures in a copy."""
    data = frame.read(png)
    rt = component.texture_target
    frame.check(
        data["engine"] == "unreal" and [rt.size_x, rt.size_y] == data["size"],
        "Target mismatch",
    )
    o = data["optics"]
    pitch, yaw, roll = o["angles_deg"]
    component.set_world_location_and_rotation(
        u.Vector(*o["location_cm"]),
        u.Rotator(pitch=pitch, yaw=yaw, roll=roll),
        False,
        True,
    )
    m = u.MinimalViewInfo()
    m.aspect_ratio = rt.size_x / rt.size_y
    m.fov = o["hfov"]
    m.ortho_width = o["ortho_width_cm"]
    m.projection_mode = getattr(u.CameraProjectionMode, data["projection_type"].upper())
    m.ortho_near_clip_plane = 1
    m.ortho_far_clip_plane = 2000
    for key, value in [
        ("projection_type", m.projection_mode),
        ("fov_angle", m.fov),
        ("ortho_width", m.ortho_width),
        ("custom_projection_matrix", m.calculate_projection_matrix()),
        ("use_custom_projection_matrix", True),
    ]:
        component.set_editor_property(key, value)


def snapshot(component, *, scene, take, index, seconds, conditions, objects):
    rt = component.texture_target
    w, h = rt.size_x, rt.size_y
    info = u.MinimalViewInfo()
    info.location = component.get_world_location()
    info.rotation = component.get_world_rotation()
    info.fov = component.fov_angle
    info.aspect_ratio = w / h
    info.projection_mode = component.projection_type
    info.ortho_width = component.ortho_width
    info.ortho_near_clip_plane = 1
    info.ortho_far_clip_plane = 2000
    kind = (
        "orthographic"
        if component.projection_type == u.CameraProjectionMode.ORTHOGRAPHIC
        else "perspective"
    )
    v, p, vp = u.GameplayStatics.get_view_projection_matrix(info)
    frame.check(
        component.use_custom_projection_matrix,
        "Use only dedicated custom projection captures",
    )
    actual = columns(component.custom_projection_matrix)
    frame.check(
        actual == columns(info.calculate_projection_matrix()),
        "Projection differs from explicit camera setup",
    )
    doc = frame.header(
        "unreal",
        u.SystemLibrary.get_engine_version(),
        kind,
        columns(v),
        columns(p),
        scene,
        str(component.capture_source),
        component.get_name(),
        take,
        index,
        seconds,
        [w, h],
        conditions,
        objects,
    )
    doc["optics"] = {
        "hfov": info.fov,
        "ortho_width_cm": info.ortho_width,
        "location_cm": [info.location.x, info.location.y, info.location.z],
        "angles_deg": [info.rotation.pitch, info.rotation.yaw, info.rotation.roll],
    }
    doc["engine_vp"] = columns(vp)
    return doc

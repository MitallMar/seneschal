"""Blender background QA for a single orc head, normalized to unit height."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector, Matrix


def aim(obj, point):
    obj.rotation_euler = (Vector(point) - obj.location).to_track_quat("-Z", "Y").to_euler()


def run(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    bpy.ops.import_scene.gltf(filepath=str(a.input.resolve()), merge_vertices=False)
    meshes = [o for o in scene.objects if o.type == "MESH"]
    assert len(meshes) == 1, [o.name for o in meshes]
    head = meshes[0]
    mesh = head.data
    head.name = a.name
    mesh.name = a.name
    mat = Matrix.Rotation(math.radians(a.turn), 4, 'Z') @ Matrix.Rotation(math.radians(a.tilt), 4, 'X')
    mesh.transform(mat @ head.matrix_world)
    head.parent = None
    head.matrix_world = Matrix.Identity(4)
    xyz = np.empty(3 * len(mesh.vertices), np.float32)
    mesh.vertices.foreach_get("co", xyz)
    xyz = xyz.reshape(-1, 3)
    assert np.isfinite(xyz).all()
    lo, hi = xyz.min(0), xyz.max(0)
    origin = (lo + hi) / 2
    extent = hi - lo
    mesh.transform(Matrix.Scale(float(1 / extent[2]), 4) @ Matrix.Translation(-Vector(origin)))
    mesh.polygons.foreach_set('use_smooth', np.ones(len(mesh.polygons), dtype=bool))
    mesh.update()
    a.dest.mkdir(parents=True, exist_ok=True)
    info = dict(vertices=len(mesh.vertices), triangles=len(mesh.loop_triangles),
                polygons=len(mesh.polygons), uv=len(mesh.uv_layers), materials=len(mesh.materials),
                extent=extent.tolist(), images={im.name: list(im.size) for im in bpy.data.images
                                                if im.type == "IMAGE"})
    print("MESH", info, flush=True)
    (a.dest / (a.name + ".json")).write_text(json.dumps(info, indent=2))
    del xyz
    bpy.ops.object.camera_add()
    scene.camera = camera = bpy.context.object
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = 1.14
    scene.world = bpy.data.worlds.new("Slate")
    scene.world.color = (0.115, 0.13, 0.15)
    scene.render.resolution_x = scene.render.resolution_y = a.size
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    for pos, power, size, tint in [
            ((-1.6, -2.2, 2.45), 155, 2.2, (1, .93, .84)),
            ((1.85, -1.65, .45), 56, 2.0, (.75, .86, 1)),
            ((1.35, 1.25, 1.4), 130, 1.3, (1, .95, .87)),
            ((0, -1.3, -1.45), 12, 1.6, (1, .82, .67))]:
        bpy.ops.object.light_add(type="AREA", location=pos)
        light = bpy.context.object
        light.data.energy, light.data.shape, light.data.size = power, "DISK", size
        light.data.color = tint
        aim(light, (0, 0, 0))
    scene.render.engine = "BLENDER_WORKBENCH"
    scene.display.render_aa = "8"
    sh = scene.display.shading
    sh.light = "STUDIO"
    sh.studio_light = "paint.sl"
    sh.color_type = "SINGLE"
    sh.single_color = (.64, .60, .54)
    sh.show_object_outline = False
    sh.show_cavity = True
    sh.cavity_type = "BOTH"
    sh.cavity_ridge_factor = .55
    sh.cavity_valley_factor = .75
    sh.curvature_ridge_factor = .55
    sh.curvature_valley_factor = .75
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"

    def pose(deg):
        x = math.radians(deg)
        camera.location = (math.sin(x) * 3, -math.cos(x) * 3, 0)
        if deg in (360, 405):
            camera.location = (0, 0, 3 if deg == 360 else -3)
        aim(camera, (0, 0, 0))

    def render(pass_name, angles):
        for deg in angles:
            pose(deg)
            scene.render.filepath = str(a.dest.resolve() / f"{a.name}_{pass_name}_{deg:03}.png")
            bpy.ops.render.render(write_still=True)

    render("clay", a.angles)
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 6
    scene.cycles.max_bounces = 3
    scene.cycles.use_denoising = True
    if a.color:
        render("pbr", a.color)
    if a.save:
        pose(32)
        scene.cycles.samples = 24
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = head
        head.select_set(True)
        for obj in scene.objects:
            if obj.type in {"CAMERA", "LIGHT"}:
                obj.hide_set(True)
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type == "VIEW_3D":
                    space = area.spaces.active
                    space.overlay.show_overlays = False
                    space.shading.color_type = "TEXTURE"
                    space.region_3d.view_distance = 1.9
                    space.region_3d.view_location = (0, 0, 0)
                    space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
                    space.region_3d.view_perspective = "ORTHO"
        scene.render.filepath = "//Orc_Render.png"
        bpy.ops.file.pack_all()
        bpy.ops.wm.save_as_mainfile(filepath=str(a.dest.resolve() / f"{a.name}.blend"))


p = argparse.ArgumentParser()
p.add_argument("input", type=Path)
p.add_argument("dest", type=Path)
p.add_argument("name")
p.add_argument("--size", type=int, default=800)
p.add_argument("--angles", type=int, nargs="*", default=[0, 45, 90, 135, 180, 225, 270, 315, 360, 405])
p.add_argument("--color", type=int, nargs="*")
p.add_argument("--save", action="store_true")
p.add_argument("--tilt", type=int, default=0)
p.add_argument("--turn", type=int, default=0)
run(p.parse_args(sys.argv[sys.argv.index("--") + 1:]))

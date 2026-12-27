"""One RGBA studio view of the detailed mesh per finish."""

import math

import bpy
from mathutils import Matrix
from mathutils import Vector as V


def weapons(folder, angle):
    def rot(d, k):
        return Matrix.Rotation(math.radians(d), 4, k)

    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.samples = 10
    sc.cycles.use_denoising = True
    sc.cycles.max_bounces = 4
    sc.render.threads_mode = "FIXED"
    sc.render.threads = 2
    sc.world = bpy.data.worlds.new("Studio")
    sc.world.color = (0.4, 0.455, 0.54)
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Medium High Contrast"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.film_transparent = True
    sc.render.resolution_percentage = 100

    def lamp(p, e, sz, col, aspect=1):
        light = bpy.data.lights.new("Box", "AREA")
        light.energy = e
        light.shape = "RECTANGLE"
        light.size = sz
        light.size_y = sz * aspect
        light.color = col
        o = bpy.data.objects.new("Box", light)
        sc.collection.objects.link(o)
        o.location = p
        o.rotation_euler = (-V(p)).to_track_quat("-Z", "Y").to_euler()

    lamp((-1.4, -1.7, 2.1), 100, 1.3, (1.0, 0.876, 0.69))
    lamp((1.28, -1.3, 0.52), 43, 1.15, (0.66, 0.83, 1.0), 0.42)
    lamp((0.95, 1.04, 1.66), 124, 1.1, (1.0, 0.78, 0.56), 0.4)
    lamp((-0.48, -0.5, -1.8), 26, 1.35, (1.0, 0.78, 0.55), 0.32)
    c = bpy.data.cameras.new("Studio")
    o = bpy.data.objects.new("Studio", c)
    sc.collection.objects.link(o)
    sc.camera = o
    c.type = "ORTHO"
    sc.camera.location = (0, -6, 0)
    sc.camera.rotation_euler = (math.pi / 2, 0, 0)

    def shoot(source, dest, size=768):
        bpy.ops.import_scene.gltf(filepath=str(source))
        items = [x for x in sc.objects if x.type == "MESH"]
        assert len(items) == 1
        model = items[0]
        tf = rot(angle, "Y") @ rot(10, "X") @ rot(18, "Z") @ model.matrix_world
        xyz = [tf @ v.co for v in model.data.vertices]
        a = V([min(t[i] for t in xyz) for i in range(3)])
        b = V([max(t[i] for t in xyz) for i in range(3)])
        model.parent = None
        model.matrix_world = Matrix.Translation(-(a + b) * 0.5) @ tf
        c.ortho_scale = max(b.x - a.x, b.z - a.z) * 1.084
        sc.render.resolution_x = size
        sc.render.resolution_y = size
        sc.render.filepath = str(dest)
        bpy.ops.render.render(write_still=True)
        for x in list(sc.objects):
            if x.type in ("MESH", "EMPTY"):
                bpy.data.objects.remove(x, do_unlink=True)
        bpy.ops.outliner.orphans_purge(do_recursive=True)

    for kind in ("steel", "special"):
        shoot(folder / (kind + ".glb"), folder / (kind + ".png"))

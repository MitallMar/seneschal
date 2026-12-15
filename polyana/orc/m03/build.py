"""Blender 5.2, run in a separate M03 working directory."""

import math
import os
import sys
from pathlib import Path

import bpy

sys.path.insert(0, str(Path(__file__).parent))
import numpy as np
from mathutils import Vector
from scan import capture, m, o

s = bpy.context.scene
args = sys.argv[sys.argv.index("--") + 1 :]
mode = args[0]


def init():
    a = np.load("base.npz")
    for k, t in capture().items():
        assert np.array_equal(a[k], t), k
    assert not m.shape_keys
    base = o.shape_key_add(name="Basis", from_mix=False)
    key = o.shape_key_add(name="M03 | B", from_mix=False)
    target = np.load("target.npy")
    M = a["matrix"]
    co = (target / [300, -300, 300] - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
    key.data.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    key.value = 1
    o.active_shape_key_index = 1
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    return key


def studio():
    s.render.engine = "CYCLES"
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "OPTIX"
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use = dev.type == "OPTIX"
    s.cycles.device = "GPU" if any(dev.use for dev in pref.devices) else "CPU"
    s.cycles.samples = 6 if mode == "quick" else 24
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 3
    s.render.film_transparent = False
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.render.resolution_x = s.render.resolution_y = 640 if mode == "quick" else 900
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    for i in s.objects:
        if i.type == "LIGHT":
            i.hide_render = True
    world = s.world.node_tree
    bg = world.nodes.get("Background")
    bg.inputs[0].default_value = (0.24, 0.26, 0.31, 1)
    bg.inputs[1].default_value = 0.45
    mix = world.nodes.new("ShaderNodeMixShader")
    ray = world.nodes.new("ShaderNodeLightPath")
    env = world.nodes.new("ShaderNodeBackground")
    env.inputs[0].default_value = (0.047, 0.042, 0.04, 1)
    world.links.new(ray.outputs["Is Camera Ray"], mix.inputs[0])
    world.links.new(bg.outputs[0], mix.inputs[1])
    world.links.new(env.outputs[0], mix.inputs[2])
    world.links.new(
        mix.outputs[0], next(n for n in world.nodes if n.type == "OUTPUT_WORLD").inputs[0]
    )
    for name, p, size, power, col in [
        ("Catch", (-0.34, -1.7, 1.10), 0.24, 6.6, (1, 0.97, 0.91)),
        ("Key", (-1.25, -1.7, 2.1), 1.45, 62, (1, 0.89, 0.76)),
        ("Fill", (1.4, -1.9, 1.05), 1.75, 28, (0.82, 0.9, 1)),
        ("Rim", (-0.85, 1.1, 1.35), 1.45, 34, (0.78, 0.87, 1)),
    ]:
        light = bpy.data.lights.new(name, "AREA")
        light.energy = power
        light.shape = "DISK"
        light.size = size
        light.color = col
        ob = bpy.data.objects.new(name, light)
        s.collection.objects.link(ob)
        ob.location = p
        ob.rotation_euler = (Vector((0, 0, 0.49)) - Vector(p)).to_track_quat("-Z", "Y").to_euler()


def view(k, angle, zoom=True):
    cam = s.camera
    cam.data.type = "ORTHO"
    center = Vector((0, 0, 150 - 20 * k if zoom else 150)) / 300
    a = math.radians(angle)
    cam.location = center + Vector((-3 * math.sin(a), -3 * math.cos(a), 0))
    cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
    cam.data.ortho_scale = (334 - 65 * k if zoom else 334) / 300


def shot(tag, k, angle, zoom=True):
    key.value = k
    view(k, angle, zoom)
    s.render.filepath = os.path.abspath("frames/" + tag + ".png")
    bpy.ops.render.render(write_still=True)


if mode == "quick":
    key = init()
    studio()
    from look import look

    look(m, key)
    mat = m.materials[0]
    clay = bpy.data.materials.new("Clay")
    clay.diffuse_color = (0.25, 0.21, 0.18, 1)
    m.materials[0] = clay
    for angle in [0, 40, 90]:
        shot("clay" + str(angle), 1, angle)
    m.materials[0] = mat
    for angle in [0, 40, 90]:
        shot("test" + str(angle), 1, angle)
elif mode == "save":
    key = init()
    studio()
    from look import look

    look(m, key)
    view(1, 0)
    s.cycles.samples = 48
    s.render.resolution_x = s.render.resolution_y = 1280
    s.render.filepath = "//M03_render_"
    bpy.context.preferences.filepaths.save_version = 0
    for area in bpy.context.screen.areas:
        if area.type == "PROPERTIES":
            area.spaces.active.context = "DATA"
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            space.shading.color_type = "SINGLE"
            space.shading.single_color = (0.61, 0.55, 0.49)
    dest = Path(args[1]).absolute()
    assert not dest.exists()
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, copy=True)
else:
    key = m.shape_keys.key_blocks[1]
    pref = bpy.context.preferences.addons["cycles"].preferences
    pref.compute_device_type = "OPTIX"
    pref.refresh_devices()
    for dev in pref.devices:
        dev.use = dev.type == "OPTIX"
    s.cycles.device = "GPU" if any(dev.use for dev in pref.devices) else "CPU"
    s.render.use_persistent_data = True
    assert len(m.vertices) == 26756 and key.name == "M03 | B"
    mat = m.materials[0]

    def resolution(side, samples):
        s.cycles.samples = samples
        s.render.resolution_x = s.render.resolution_y = side

    if mode == "hero":
        resolution(1080, 32)
        for ang in [0, 40, 90, -40]:
            shot("B" + str(ang), 1, ang)
        resolution(720, 12)
        for ang in [0, 40, 90]:
            for i in [0, 25, 50, 75, 100]:
                shot("step%d_%03d" % (ang, i), i / 100, ang, False)
                bpy.context.view_layer.update()
                n = next(n for n in mat.node_tree.nodes if n.label == "M03 | Surface blend")
                print("DRIVER", i, n.outputs[0].default_value, flush=True)
                assert abs(n.outputs[0].default_value - i / 100) < 1e-5
        shot("repeat", 0, 0, False)
        for ang in [135, 180, 225, 270, 315, 45]:
            shot("side%d" % ang, 1, ang)
        # Original maps on B, with geometry still at full strength
        out = mat.node_tree.nodes["Material Output"]
        mat.node_tree.links.new(mat.node_tree.nodes["Principled BSDF"].outputs[0], out.inputs[0])
        shot("original_maps", 1, 0)
        clay = bpy.data.materials.new("Control")
        clay.diffuse_color = (0.25, 0.214, 0.18, 1)
        m.materials[0] = clay
        for ang in [0, 40, 90]:
            for i in [0, 50, 100]:
                shot("sculpt%d_%03d" % (ang, i), i / 100, ang, False)
        # Matched ablation of signed distance only
        M = np.array(o.matrix_world)
        co = (np.load("no_sdf.npy") / [300, -300, 300] - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
        key.data.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
        m.update()
        for ang in [0, 40, 90]:
            shot("without%d" % ang, 1, ang, False)
    if mode == "movie":
        resolution(800, 9)
        s.cycles.use_animated_seed = False
        s.render.image_settings.compression = 15
        Path("anim").mkdir(exist_ok=True)
        for i in range(145):

            def ease(t):
                return 0.5 - 0.5 * math.cos(math.pi * max(0, min(1, t)))

            k = ease(i / 69.0)
            angle = 65 * ease((i - 70) / 45.0) - 65 * ease((i - 115) / 29.0)
            key.value = k
            view(k, angle, False)
            # Delay camera move until transformation is finished.
            s.camera.data.ortho_scale = (334 - 66 * ease((i - 69) / 24.0)) / 300
            s.camera.location.z = (150 - 20 * ease((i - 69) / 24.0)) / 300
            s.render.filepath = os.path.abspath("anim/%04d.png" % i)
            bpy.ops.render.render(write_still=True)

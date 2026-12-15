"""Blender background. Independent key endpoints on the source Basis."""

import sys
import math
from pathlib import Path
import bpy
import numpy as np
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "m03"))
from scan import m, o, capture

s = bpy.context.scene
mode, *args = sys.argv[sys.argv.index("--") + 1 :]
root = Path("..").resolve()
frames = root / "frames"
frames.mkdir(exist_ok=True)
keys = {
    "S": "S | Scale",
    "R": "R | Radius",
    "L": "L | Landmarks",
    "G": "G | Landmarks + depth",
    "M03": "M03 | Reference",
}


def setup():
    s.render.engine = "CYCLES"
    s.cycles.max_bounces = 3
    s.cycles.use_denoising = True
    s.render.film_transparent = False
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    for light in s.objects:
        if light.type == "LIGHT":
            light.hide_render = True
    tree = s.world.node_tree
    bg = tree.nodes["Background"]
    bg.inputs[0].default_value = (0.24, 0.26, 0.31, 1)
    bg.inputs[1].default_value = 0.45
    mix = tree.nodes.new("ShaderNodeMixShader")
    ray = tree.nodes.new("ShaderNodeLightPath")
    env = tree.nodes.new("ShaderNodeBackground")
    env.inputs[0].default_value = (0.037, 0.041, 0.046, 1)
    for pin, source in zip(
        mix.inputs, [ray.outputs["Is Camera Ray"], bg.outputs[0], env.outputs[0]]
    ):
        tree.links.new(source, pin)
    tree.links.new(
        mix.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_WORLD").inputs[0]
    )
    for name, p, size, power, col in [
        ("Catch", (-0.34, -1.7, 1.1), 0.23, 7, (1, 0.97, 0.91)),
        ("Key", (-1.25, -1.7, 2.1), 1.25, 69, (1, 0.91, 0.8)),
        ("Fill", (1.4, -1.9, 1.05), 1.75, 24, (0.82, 0.9, 1)),
        ("Rim", (-0.85, 1.1, 1.35), 1.45, 34, (0.78, 0.87, 1)),
    ]:
        l = bpy.data.lights.new(name, "AREA")
        l.energy = power
        l.shape = "DISK"
        l.size = size
        l.color = col
        ob = bpy.data.objects.new(name, l)
        s.collection.objects.link(ob)
        ob.location = p
        ob.rotation_euler = (Vector((0, 0, 0.49)) - Vector(p)).to_track_quat("-Z", "Y").to_euler()


def camera(angle, size=283, center=123):
    c = s.camera
    c.data.type = "ORTHO"
    a = math.radians(angle)
    p = Vector((0, 0, center / 300))
    c.location = p + Vector((-3 * math.sin(a), -3 * math.cos(a), 0))
    c.rotation_euler = (p - c.location).to_track_quat("-Z", "Y").to_euler()
    c.data.ortho_scale = size / 300


def create(tags):
    a = np.load("base.npz")
    for k, t in capture().items():
        assert np.array_equal(a[k], t), k
    assert not m.shape_keys
    o.shape_key_add(name="Basis", from_mix=False)
    M = a["matrix"]
    for tag in tags:
        k = o.shape_key_add(name=keys[tag], from_mix=False)
        V = np.load(tag + ".npy")
        co = (V / [300, -300, 300] - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
        k.data.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    setup()


def select(tag):
    for k in m.shape_keys.key_blocks[1:]:
        k.value = float(k.name == keys.get(tag))
    bpy.context.view_layer.update()


def render(tag, ang, prefix="", full=False):
    select(tag)
    camera(ang, 330, 145) if full else camera(ang)
    s.render.filepath = str(frames / f"{prefix}{tag}_{ang}.png")
    bpy.ops.render.render(write_still=True)


pref = bpy.context.preferences.addons["cycles"].preferences
pref.compute_device_type = "OPTIX"
pref.refresh_devices()
for dev in pref.devices:
    dev.use = dev.type == "OPTIX"
s.cycles.device = "GPU" if any(dev.use for dev in pref.devices) else "CPU"
if mode == "draft":
    create(args)
if mode == "save":
    create("SRLG")
    from look import look

    select("G")
    look(m, m.shape_keys.key_blocks[keys["G"]])
    camera(0)
    bpy.ops.object.select_all(action="DESELECT")
    o.select_set(True)
    bpy.context.view_layer.objects.active = o
    o.active_shape_key_index = 4
    s.cycles.samples = 48
    s.render.resolution_x = s.render.resolution_y = 1280
    s.render.filepath = "//M04_render_"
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
    dest = root / args[0]
    assert not dest.exists() and dest.parent == root
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, copy=True)
else:
    s.render.use_persistent_data = True
    s.cycles.samples = 7 if mode == "draft" else 24
    s.render.resolution_x = s.render.resolution_y = 576 if mode == "draft" else 900
    if mode == "clay" and "M03" in args:
        k = o.shape_key_add(name=keys["M03"], from_mix=False)
        M = np.load("base.npz")["matrix"]
        co = (np.load("M03.npy") / [300, -300, 300] - M[:3, 3]) @ np.linalg.inv(M[:3, :3]).T
        k.data.foreach_set("co", np.ascontiguousarray(co, np.float32).ravel())
    if mode == "color":
        for ang in [0, 40, 90, -40]:
            render("G", ang, "color_")
    else:
        clay = bpy.data.materials.new("Control")
        clay.diffuse_color = (0.265, 0.23, 0.195, 1)
        m.materials[0] = clay
        for tag in args:
            for ang in [0, 40, 90]:
                render(tag, ang)
        if "S" in args:
            render("S", 0, "repeat_")
            for tag in ["Basis", "S"]:
                render(tag, 0, "size_", True)

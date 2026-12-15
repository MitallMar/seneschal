"""M05. Build from the numeric field in a factory scene, or reopen a saved study."""

import bpy, sys, math
from mathutils import Vector
from pathlib import Path
import numpy as np

args = sys.argv[sys.argv.index("--") + 1 :]
name, mode = args[:2]
s = bpy.context.scene
root = Path.cwd()
frames = root / "frames"
frames.mkdir(exist_ok=True)


def mesh(name, v, f):
    m = bpy.data.meshes.new(name)
    m.vertices.add(len(v))
    m.vertices.foreach_set("co", np.ascontiguousarray(v / 300, dtype="f").ravel())
    m.loops.add(f.size)
    m.loops.foreach_set("vertex_index", np.ascontiguousarray(f, dtype="i").ravel())
    m.polygons.add(len(f))
    m.polygons.foreach_set("loop_start", np.arange(0, f.size, f.shape[1], dtype="i"))
    m.polygons.foreach_set("use_smooth", np.ones(len(f), bool))
    m.update(calc_edges=True)
    obj = bpy.data.objects.new(name, m)
    s.collection.objects.link(obj)
    return obj


def ivory(side):
    v = []
    f = []
    n = 48
    for i in range(41):
        t = i / 40
        r = 4.15 * (1 - t) ** 0.57 + 0.015
        x = 19 + 14.9 * t - 8.6 * t * t
        d = 84 + 24 * t - 17 * t * t
        z = 85 + 15.9 * t
        tang = Vector((side * (14.9 - 17.2 * t), -24 + 34 * t, 15.9)).normalized()
        a = tang.cross(Vector((0, 1, 0))).normalized()
        b = tang.cross(a)
        for j in range(n):
            angle = 2 * math.pi * j / n
            v.append(
                Vector((side * x, -d, z))
                + a * (r * math.cos(angle))
                + b * (r * 0.86 * math.sin(angle))
            )
            if i:
                k = i * n + j
                l = i * n + (j + 1) % n
                f.extend([(k - n, l - n, l), (k - n, l, k)])
    for i in range(1, n - 1):
        f.extend([(0, i + 1, i), (n * 40, n * 40 + i, n * 40 + i + 1)])
    return mesh("Ivory " + str(side), np.array(v), np.array(f))


def clay():
    m = bpy.data.materials.new("Porcelain")
    p = m.node_tree.nodes.get("Principled BSDF")
    p.inputs["Base Color"].default_value = (0.32, 0.29, 0.26, 1)
    p.inputs["Roughness"].default_value = 0.55
    return m


def aim(ob, p):
    ob.rotation_euler = (Vector(p) - ob.location).to_track_quat("-Z", "Y").to_euler()


def view(angle):
    a = math.radians(angle)
    p = Vector((0, -6, 127)) / 300
    c = s.camera
    c.location = p + Vector((-3 * math.sin(a), -3 * math.cos(a), 0))
    aim(c, p)
    c.data.type = "ORTHO"
    c.data.ortho_scale = 262 / 300


def setup():
    bpy.ops.object.select_all(action="SELECT")
    bpy.ops.object.delete(use_global=False)
    s.render.engine = "CYCLES"
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 4
    s.render.resolution_percentage = 100
    s.render.image_settings.file_format = "PNG"
    s.view_settings.view_transform = "AgX"
    s.view_settings.look = "AgX - Medium High Contrast"
    bpy.ops.object.camera_add()
    s.camera = bpy.context.object
    view(0)
    tree = s.world.node_tree
    bg = tree.nodes["Background"]
    bg.inputs[0].default_value = (0.205, 0.23, 0.27, 1)
    bg.inputs[1].default_value = 0.35
    mix = tree.nodes.new("ShaderNodeMixShader")
    ray = tree.nodes.new("ShaderNodeLightPath")
    env = tree.nodes.new("ShaderNodeBackground")
    env.inputs[0].default_value = (0.031, 0.033, 0.036, 1)
    for pin, source in zip(
        mix.inputs, [ray.outputs["Is Camera Ray"], bg.outputs[0], env.outputs[0]]
    ):
        tree.links.new(source, pin)
    tree.links.new(
        mix.outputs[0], next(n for n in tree.nodes if n.type == "OUTPUT_WORLD").inputs[0]
    )
    for label, p, size, power, col in [
        ("Catch", (-0.34, -1.7, 1.1), 0.16, 7, (1, 0.97, 0.91)),
        ("Key", (-1.25, -1.7, 2.1), 1.25, 65, (1, 0.91, 0.8)),
        ("Fill", (1.4, -1.9, 1.05), 1.75, 25, (0.82, 0.9, 1)),
        ("Rim", (-0.85, 1.1, 1.35), 1.45, 39, (0.78, 0.87, 1)),
    ]:
        l = bpy.data.lights.new(label, "AREA")
        l.energy = power
        l.shape = "DISK"
        l.size = size
        l.color = col
        ob = bpy.data.objects.new(label, l)
        s.collection.objects.link(ob)
        ob.location = p
        aim(ob, (0, 0, 0.49))


def assemble():
    setup()
    a = np.load(name + ".npz")
    head = mesh("B | Field", a["v"], a["f"])
    for side in [-1, 1]:
        ivory(side)
        bpy.ops.mesh.primitive_uv_sphere_add(
            segments=240, ring_count=144, location=Vector((side * 32.3, -57.8, 156)) / 300
        )
        eye = bpy.context.object
        eye.name = "Eye " + str(side)
        eye.scale = Vector((17.9, 15.2, 14.6)) / 300
        bpy.ops.object.shade_smooth()
    m = clay()
    for o in s.objects:
        if o.type == "MESH":
            o.data.materials.append(m)
    bpy.ops.object.select_all(action="DESELECT")
    head.select_set(True)
    bpy.context.view_layer.objects.active = head
    return head


def render(prefix, side, samples):
    s.render.resolution_x = s.render.resolution_y = side
    s.cycles.samples = samples
    s.render.use_persistent_data = True
    for angle in [0, 40, 90]:
        view(angle)
        s.render.filepath = str(frames / f"{prefix}_{angle}.png")
        bpy.ops.render.render(write_still=True)


pref = bpy.context.preferences.addons["cycles"].preferences
pref.compute_device_type = "OPTIX"
pref.refresh_devices()
for dev in pref.devices:
    dev.use = dev.type == "OPTIX"
s.cycles.device = "GPU" if any(dev.use for dev in pref.devices) else "CPU"
if mode == "draft":
    assemble()
    render(name, 660, 9)

if mode in ("paint", "save", "final"):
    sys.path.insert(0, str(Path(__file__).parent))
    from preview import paint, switch

    if mode != "final":
        head = assemble()
        for o in s.objects:
            if o.type == "MESH":
                paint(o)
    if mode == "paint":
        switch(True)
        render("study", 720, 12)
    if mode == "save":
        s.name = "M05 | Portrait B"
        switch(True)
        view(0)
        s.render.resolution_x = s.render.resolution_y = 1180
        s.cycles.samples = 36
        s.render.filepath = "//M05_"
        dest = root / args[2]
        assert not dest.exists() and dest.parent == root
        for area in bpy.context.screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.region_3d.view_perspective = "CAMERA"
                space.overlay.show_overlays = False
                space.shading.type = "SOLID"
                space.shading.color_type = "SINGLE"
                space.shading.single_color = (0.56, 0.52, 0.47)
        bpy.ops.wm.save_as_mainfile(filepath=str(dest), compress=True, copy=True)
    if mode == "final":
        switch(False)
        render("M05_clay", 1050, 28)
        switch(True)
        render("M05_color", 1050, 28)

if mode == "control":
    assemble()
    render(name, 1050, 28)

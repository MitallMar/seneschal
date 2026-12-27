"""Blender 5.2 studio, assembly inspection, editable masters and item icons."""

import json
import math
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Vector

sys.dont_write_bytecode = True
args = sys.argv[sys.argv.index("--") + 1 :]
MODE, INPUT, OUT = args[:3]
src = Path(INPUT)
out = Path(OUT)
assert out.is_dir()
scene = bpy.context.scene


def camera(az, el, focus, size):
    cam = scene.camera
    a, b = map(math.radians, (az, el))
    direction = Vector((math.sin(a) * math.cos(b), -math.cos(a) * math.cos(b), math.sin(b)))
    cam.location = Vector(focus) + direction * 7
    cam.rotation_euler = (-direction).to_track_quat("-Z", "Y").to_euler()
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = size


def init():
    global scene
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version = 0
    scene = bpy.context.scene
    scene.render.fps = 60
    bpy.ops.import_scene.gltf(filepath=str(src), import_pack_images=True)
    scene.frame_start = 0
    scene.frame_end = 160
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 24
    scene.cycles.use_denoising = True
    scene.cycles.max_bounces = 5
    scene.cycles.diffuse_bounces = 2
    scene.cycles.glossy_bounces = 3
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.resolution_percentage = 100
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 1600
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.world = bpy.data.worlds.new("Slate")
    scene.world.use_nodes = True
    bg = next(q for q in scene.world.node_tree.nodes if q.type == "BACKGROUND")
    bg.inputs[0].default_value = (0.23, 0.29, 0.39, 1)
    bg.inputs[1].default_value = 0.48
    rig = next((ob for ob in scene.objects if ob.type == "ARMATURE"), None)
    studio = bpy.data.collections.new("Studio")
    scene.collection.children.link(studio)
    if rig:
        for action in bpy.data.actions:
            action.use_fake_user = True
        rig.show_in_front = False
        rig.data.display_type = "STICK"
        rig.name = "Rig01 · Pass"
        rig.hide_set(True)
        pose(rig, "Watch", 17)
    for obj in list(scene.objects):
        if obj.type != "MESH" or obj.name == "Icosphere":
            continue
        family = obj.name.split(".")[0].split("_")[0]
        if family.startswith("Harness"):
            family = "E21"
        name = "Kit / " + family
        collection = bpy.data.collections.get(name)
        if not collection:
            collection = bpy.data.collections.new(name)
            scene.collection.children.link(collection)
        for link in list(obj.users_collection):
            link.objects.unlink(obj)
        collection.objects.link(obj)

    def light(name, pos, power, color, size, sy=None):
        data = bpy.data.lights.new(name, "AREA")
        data.energy = power
        data.color = color
        data.shape = "RECTANGLE"
        data.size = size
        data.size_y = sy or size
        obj = bpy.data.objects.new(name, data)
        studio.objects.link(obj)
        obj.location = pos
        obj.rotation_euler = (
            (Vector((0, 0, 1.3)) - obj.location).to_track_quat("-Z", "Y").to_euler()
        )

    light("Softbox · linen", (-3, -3.3, 4.2), 335, (1.0, 0.79, 0.58), 2.1, 3.0)
    light("Softbox · river", (3.3, -1.7, 2.4), 165, (0.65, 0.83, 1.0), 1.8, 3.8)
    light("Edge · amber", (1.5, 2.3, 3.9), 540, (1.0, 0.69, 0.36), 2.0, 1.4)
    light("Edge · sky", (-2, 1.5, 2.5), 270, (0.44, 0.68, 1.0), 1.0, 2.8)
    light("Eyes", (-0.2, -2.5, 1.7), 39, (1.0, 0.88, 0.75), 1.2, 0.7)
    scene.camera = bpy.data.objects.new("Inspection", bpy.data.cameras.new("Inspection"))
    studio.objects.link(scene.camera)
    camera(-21, 6, (0, 0, 1.0), 2.46)

    def mat(name, tint, metal, rough):
        m = bpy.data.materials.new(name)
        m.use_nodes = True
        bs = next(q for q in m.node_tree.nodes if q.type == "BSDF_PRINCIPLED")
        for key, value in (("Base Color", (*tint, 1)), ("Metallic", metal), ("Roughness", rough)):
            bs.inputs[key].default_value = value
        return m

    dark = mat("Dark stone", (0.021, 0.038, 0.045), 0.1, 0.67)
    edge = mat("Aged bronze", (0.24, 0.124, 0.044), 0.69, 0.33)
    rim = mat("Basalt", (0.052, 0.073, 0.085), 0.15, 0.59)
    for name, radius, z, d, material in [
        ("Floor", 120, -0.148, 0.1, dark),
        ("Base", 0.871, -0.075, 0.064, rim),
        ("Inlay", 0.866, -0.042, 0.006, edge),
        ("Stone", 0.856, -0.03, 0.024, rim),
    ]:
        bpy.ops.mesh.primitive_cylinder_add(
            radius=radius, depth=d, vertices=128, location=(0, 0, z)
        )
        ob = bpy.context.object
        ob.name = name
        for link in list(ob.users_collection):
            link.objects.unlink(ob)
        studio.objects.link(ob)
        ob.data.materials.append(material)
        bevel = ob.modifiers.new("Edge", "BEVEL")
        bevel.segments = 3
        bevel.width = 0.002 if name == "Inlay" else 0.009
        ob.modifiers.new("Normals", "WEIGHTED_NORMAL")
    bpy.ops.object.select_all(action="DESELECT")
    for area in bpy.context.screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.region_3d.view_perspective = "CAMERA"
            space.overlay.show_overlays = False
            space.shading.type = "SOLID"
            space.shading.color_type = "TEXTURE"
    return rig


def pose(rig, key, frame):
    act = bpy.data.actions[key]
    rig.animation_data.action = act
    rig.animation_data.action_slot = act.slots[0]
    scene.frame_set(frame)
    bpy.context.view_layer.update()


def gpu():
    p = bpy.context.preferences.addons["cycles"].preferences
    try:
        p.compute_device_type = "OPTIX"
        p.refresh_devices()
        if any(d.type == "OPTIX" for d in p.devices):
            for d in p.devices:
                d.use = d.type == "OPTIX"
            scene.cycles.device = "GPU"
    except TypeError:
        pass


def render(name, size, samples):
    path = out / (name + ".png")
    assert not path.exists()
    scene.render.resolution_x, scene.render.resolution_y = size
    scene.cycles.samples = samples
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)


def audit():
    images = [i for i in bpy.data.images if i.type == "IMAGE" and i.source == "FILE"]
    assert images and all(im.packed_file for im in images)
    result = {
        "packed": len(images),
        "external": [
            p for p in bpy.utils.blend_paths(absolute=True, packed=False) if p and p != "//"
        ],
        "actions": {a.name: list(a.frame_range) for a in bpy.data.actions},
        "meshes": {},
    }
    assert not result["external"]
    for obj in scene.objects:
        if (
            obj.type != "MESH"
            or obj.name == "Icosphere"
            or obj.users_collection[0].name == "Studio"
        ):
            continue
        mesh = obj.data
        assert mesh.uv_layers and mesh.materials and len(mesh.polygons)
        bad = sum(1 for p in mesh.polygons if p.area <= 1e-14)
        assert not bad, (obj.name, bad)
        result["meshes"][obj.name] = [len(mesh.vertices), len(mesh.polygons)]
    print("MASTER_OK", len(result["meshes"]), len(images), len(result["actions"]))
    return result


if MODE == "open":
    check = audit()
    (out / "opened.json").write_text(json.dumps(check, indent=2), encoding="utf8")
elif MODE == "save":
    rig = init()
    assert not (out / "edit.blend").exists()
    check = audit()
    (out / "master.json").write_text(json.dumps(check, indent=2), encoding="utf8")
    bpy.ops.wm.save_as_mainfile(filepath=str(out / "edit.blend"), compress=True)
else:
    rig = init()
    gpu()
    if MODE == "icons":
        sys.path.insert(0, str(Path(__file__).parent))
        from split import ASSETS, GROUPS

        scene.render.film_transparent = True
        rig.data.pose_position = "REST"
        bpy.context.view_layer.update()
        for code in ["E31"] if "weapon" in args else ASSETS:
            if code == "E31":
                GROUPS["E31"] = ["E31"]
            items = []
            for obj in scene.objects:
                if obj.type != "MESH":
                    continue
                obj.hide_render = obj.name not in GROUPS[code]
                if not obj.hide_render:
                    # Centre paired hand pieces for the inventory photograph only.
                    if code in ("E18", "EQ13"):
                        obj.location.x += (-1 if obj.name.endswith(".L") else 1) * (
                            0.32 if code == "E18" else 0.305
                        )
                    items.append(obj)
            assert len(items) == len(GROUPS[code])
            bpy.context.view_layer.update()
            corners = np.array(
                [list(ob.matrix_world @ Vector(pt)) for ob in items for pt in ob.bound_box]
            )
            focus = (corners.max(0) + corners.min(0)) / 2
            az = 0 if code == "E31" else -25 if code != "EQ18" else 149
            camera(az, 12, focus, 1.0)
            bpy.context.view_layer.update()
            xyz = np.array(
                [list(scene.camera.matrix_world.inverted() @ Vector(pt)) for pt in corners]
            )
            scene.camera.data.ortho_scale = float(np.ptp(xyz, axis=0)[:2].max() * 1.08)
            render(code, (640, 640), 20)
    if MODE == "preview":
        render("preview", (810, 900), 10)
    if MODE == "finish":
        render("hero", (1620, 1800), 42)
        camera(-21, 6, (-0.44, -0.337, 1.235), 0.69)
        render("hand", (1320, 1000), 30)
        pose(rig, "Walk", 22)
        camera(145, 9, (0, 0.07, 1.01), 2.5)
        render("rear", (1440, 1600), 36)
        pose(rig, "Bend", 0)
        camera(39, 7, (0, 0, 1.764), 0.954)
        render("brow", (1450, 1300), 36)
        camera(-52, 10, (0, 0, 1.03), 2.51)
        render("march", (1440, 1600), 36)
        camera(-30, 9, (0, 0, 1.03), 2.5)
        for k in ("E11", "E31", "EQ18", "EQ18_yoke", "E21", "Harness", "HarnessKeeper"):
            bpy.data.objects[k].hide_render = True
        render("unloaded", (1170, 1300), 32)

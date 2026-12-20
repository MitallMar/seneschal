"""Build an offline Blender inspection scene with a separate rigid fit test."""
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

run = Path(sys.argv[-1]).resolve()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.world = bpy.data.worlds.new("Slate")
scene.world.color = (.14, .16, .19)
scene.render.engine = "BLENDER_WORKBENCH"
scene.render.film_transparent = True
scene.render.resolution_percentage = 100
scene.render.resolution_x = 740
scene.render.resolution_y = 840
scene.display.render_aa = "8"
sh = scene.display.shading
sh.light, sh.studio_light, sh.color_type = "STUDIO", "paint.sl", "TEXTURE"
sh.show_cavity, sh.cavity_type = True, "WORLD"
sh.cavity_ridge_factor, sh.cavity_valley_factor = .45, .55
sh.show_object_outline = False
scene.view_settings.view_transform = "Standard"
scene.render.image_settings.color_mode = "RGBA"


def collection(name):
    col = bpy.data.collections.new(name)
    scene.collection.children.link(col)
    return col


def load(key, x, height, bottom, title, group):
    result = json.loads((run / "graphs" / key / "result.json").read_text())
    path = run / "result/Ustye01" / key / result["372"]
    before = set(scene.objects)
    assert bpy.ops.import_scene.gltf(filepath=str(path)) == {"FINISHED"}
    ob, = [o for o in scene.objects if o not in before and o.type == "MESH"]
    bpy.context.view_layer.update()
    ob.name = title
    ob.data.name = key
    for col in list(ob.users_collection):
        col.objects.unlink(ob)
    group.objects.link(ob)
    center = sum((ob.matrix_world @ Vector(c) for c in ob.bound_box), Vector()) / 8
    scale = height / ob.dimensions.z
    ob.scale *= scale
    ob.location = (ob.location - center) * scale + Vector((x, 0, bottom + height/2))
    print(key, len(ob.data.polygons), "height", height, "scale", scale, flush=True)
    return ob


def shot(name, origin, azimuth, tilt=5):
    a, b = math.radians(azimuth), math.radians(tilt)
    camera.location = Vector(origin) + 5*Vector((math.sin(a)*math.cos(b), -math.cos(a)*math.cos(b), math.sin(b)))
    camera.rotation_euler = (Vector(origin) - camera.location).to_track_quat("-Z","Y").to_euler()
    scene.render.filepath = str(run / ("fit_"+name+".png"))
    bpy.ops.render.render(write_still=True)


line = collection("01 · Пять отдельных генераций")
fit = collection("02 · Примерка без подгонки")
human = load("human_m", -3.1, 1.8, 0, "Человек", line)
guard = load("coat", -1.7, 1.8, 0, "Страж целиком", line)
orc = load("orc_m", 1.7, 1.94, 0, "Орк", line)
jacket = load("jacket", 3.15, .855, .68, "Стёганка", line)
pack = load("pack", 3.15, .54, .02, "Ранец", line)
bpy.context.view_layer.update()
for base, xyz in [(human,(0,0,.9)), (jacket,(0,.036,1.115)), (pack,(0,.140,1.315))]:
    ob = base.copy()
    fit.objects.link(ob)
    ob.name = "Примерка · " + base.name
    ob.location = xyz
    if base == jacket:
        ob.scale *= 1.10
    if base == pack:
        ob.rotation_mode = "XYZ"
        ob.rotation_euler.z += math.pi
    print(base.name, tuple(round(v,3) for v in base.dimensions))

bpy.ops.object.camera_add()
scene.camera = camera = bpy.context.object
camera.data.type = "ORTHO"
camera.data.ortho_scale = 2.12
line.hide_render = True
for name, yaw in [("front", 0), ("profile", 90), ("back", 180), ("angle", 35)]:
    shot(name,(0,0,.9),yaw)
line.hide_render = False
camera.location = (0,-9,1)
camera.rotation_euler = (math.pi/2,0,0)
camera.hide_set(True)
camera.data.ortho_scale = 8.25
scene.render.resolution_x = 2400
scene.render.resolution_y = 850
scene.render.filepath = "//Ustye_Pixal.png"
bpy.ops.object.select_all(action="DESELECT")
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type == "VIEW_3D":
            space = area.spaces.active
            space.overlay.show_overlays = False
            space.shading.color_type = "TEXTURE"
            space.shading.type = "SOLID"
            space.shading.light = "STUDIO"
            space.shading.studio_light = "paint.sl"
            space.region_3d.view_distance = 7.5
            space.region_3d.view_location = (0,0,1)
            space.region_3d.view_rotation = camera.rotation_euler.to_quaternion()
            space.region_3d.view_perspective = "ORTHO"
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(run / "Ustye_Pixal.blend"))

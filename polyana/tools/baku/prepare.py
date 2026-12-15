"""Blender 5.2 --background --factory-startup --disable-autoexec COPY --python prepare.py -- OUTPUT"""
from math import radians, sin, cos
from pathlib import Path
import sys
import bpy
from mathutils import Vector

D, scene = bpy.data, bpy.context.scene
out = Path(sys.argv[-1]).resolve()
assert not out.exists() and out.parent.is_dir()
assert not D.libraries and not D.texts and all(i.packed_file for i in D.images)
orc = D.objects['F02 | Orc']
assert not orc.modifiers and not orc.data.shape_keys
scene.frame_set(1)
points = [orc.matrix_world @ v.co for v in orc.data.vertices]
center = Vector([(min(c)+max(c))/2 for c in zip(*points)])
print('Center', center, 'Local Z', min(v.co.z for v in orc.data.vertices),
      max(v.co.z for v in orc.data.vertices), 'matrix', orc.matrix_world)

def aim(obj, vec):
    obj.location = center + Vector(vec)
    obj.rotation_euler = (-Vector(vec)).to_track_quat('-Z', 'Y').to_euler()

for name, degrees in [('Front', 0), ('Quarter', 45), ('Profile', 90)]:
    cam = D.objects['Camera'] if not degrees else D.objects.new(name, D.cameras.new(name))
    if degrees:
        scene.collection.objects.link(cam)
    cam.name = name
    cam.data.type = 'ORTHO'
    cam.data.ortho_scale = 1.22
    cam.data.shift_x = cam.data.shift_y = 0
    a = radians(degrees)
    aim(cam, (3*sin(a), -3*cos(a), 0))
scene.camera = D.objects['Front']
sun = D.objects['Sun']
sun.data.type = 'SUN'
sun.data.energy = 3
sun.data.angle = radians(16)
aim(sun, (1, -3, 3))
for name, vec, watts in [('Fill', (-2, -1, 1), 55), ('Rim', (1, 2, 1), 90)]:
    light = D.objects.new(name, D.lights.new(name, 'AREA'))
    scene.collection.objects.link(light)
    light.data.energy = watts
    light.data.size = 2
    aim(light, vec)
scene.world = D.worlds.new('Studio')
scene.world.color = (.35, .35, .35)
r, c, v = scene.render, scene.cycles, scene.view_settings
r.engine = 'CYCLES'
r.resolution_x = r.resolution_y = 768
r.resolution_percentage = 100
r.pixel_aspect_x = r.pixel_aspect_y = 1
r.use_border = r.use_persistent_data = False
r.film_transparent = True
r.image_settings.file_format = 'PNG'
r.image_settings.color_mode = 'RGBA'
r.image_settings.color_depth = '8'
r.filepath = '//frames/'
v.view_transform, v.look, v.exposure, v.gamma = 'AgX', 'None', 0, 1
c.device, c.samples, c.seed = 'CPU', 16, 42
c.use_adaptive_sampling = c.use_animated_seed = c.use_denoising = False
c.max_bounces = 4
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(out), relative_remap=False)

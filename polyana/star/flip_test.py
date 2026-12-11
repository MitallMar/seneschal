"""Три кадра переворота на исправленном риге: лежит → чаша → на спине."""
import bpy
from math import radians

arm = bpy.data.objects['Звезда_риг']
s = bpy.context.scene
s.render.image_settings.media_type = 'IMAGE'
s.cycles.samples = 20
out = r'C:\Polyana\Blender\star\outputs'


def reset():
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    arm.rotation_euler = (0, 0, 0)
    arm.location = (0, 0, 0)


def bend(b1, b2, b3):
    for k in range(1, 6):
        arm.pose.bones[f'a{k}_b1'].rotation_euler = (radians(b1), 0, 0)
        arm.pose.bones[f'a{k}_b2'].rotation_euler = (radians(b2), 0, 0)
        arm.pose.bones[f'a{k}_b3'].rotation_euler = (radians(b3), 0, 0)


def shot(name):
    bpy.context.view_layer.update()
    s.camera = bpy.data.objects['02  •  Три четверти']
    s.render.resolution_x, s.render.resolution_y = 860, 700
    s.render.filepath = out + '\\' + name
    bpy.ops.render.render(write_still=True)


reset()
bend(0, 0, 0)
shot('flip_1.png')

reset()
bend(58, 18, 4)
shot('flip_2.png')

reset()
bend(-24, 14, 6)
arm.rotation_euler = (radians(172), 0, 0)
arm.location = (0.0, 0.055, 0.012)
shot('flip_3.png')
print('DONE')

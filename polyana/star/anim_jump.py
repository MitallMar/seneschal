"""Прыжок с закруткой: складка → толчок → полёт с отставанием лучей → посадка.

Логика отставания: у луча есть масса, при развороте тела он отстаёт, и тем сильнее,
чем дальше от основания. Отсюда спираль: основание почти не отстаёт, кончик — сильнее всех.
"""
import bpy, math
from math import radians
from mathutils import Vector

arm = bpy.data.objects['Звезда_риг']
s = bpy.context.scene
s.frame_start, s.frame_end = 1, 200
s.render.fps = 25

for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, 0, 0)
    pb.location = (0, 0, 0)
arm.rotation_euler = (0, 0, 0)
arm.location = (0, 0, 0)
if 'Подиум' in bpy.data.objects:
    bpy.data.objects['Подиум'].hide_render = False
    bpy.data.objects['Подиум'].scale = (5.0, 5.0, 5.0)   # 6 м -> 30 м, чтобы не было края в кадре


def key_body(frame, y_mm=0.0, z_mm=0.0, yaw=0.0):
    arm.location = (0.0, y_mm * 0.001, z_mm * 0.001)
    arm.rotation_euler = (0.0, 0.0, radians(yaw))
    arm.keyframe_insert('location', frame=frame)
    arm.keyframe_insert('rotation_euler', frame=frame)


def key_arms(frame, pitch=0.0, yaw=0.0, phase=0):
    for i in range(1, 6):
        f = frame + phase * (i - 1)
        for j, yk in ((1, 1.0), (2, 1.7), (3, 2.3)):
            pb = arm.pose.bones[f'a{i}_b{j}']
            pb.rotation_euler = (radians(pitch), 0, radians(yaw * yk))
            pb.keyframe_insert('rotation_euler', frame=f)


# 1. покой
key_body(1, 0, 0, 0)
key_arms(1, 0, 0)

# 2. складка: лучи поднимаются вверх, тело проседает на пару миллиметров
key_body(30, 0, 0, 0)
key_arms(30, 2, 0, phase=1)
key_body(48, 0, -2, 0)
key_arms(48, 26, 0, phase=1)

# 3. толчок: лучи распрямляются вниз, тело уходит вверх и вперёд
key_body(58, 10, 20, 8)
key_arms(58, -6, -8, phase=1)
key_body(72, 28, 46, 42)
key_arms(72, -4, -22, phase=2)

# 4. полёт: закрутка, отставание лучей наибольшее — спираль
key_body(95, 60, 62, 140)
key_arms(95, 0, -34, phase=2)
key_body(118, 86, 44, 250)
key_arms(118, 0, -30, phase=2)
key_body(134, 100, 14, 320)
key_arms(134, 2, -16, phase=1)

# 5. посадка и успокоение
key_body(148, 104, 0, 348)
key_arms(148, -12, -4, phase=1)
key_body(168, 106, 0, 354)
key_arms(168, -5, 0, phase=1)
key_body(200, 108, 0, 360)
key_arms(200, 0, 0, phase=1)

# камера ролика
if '06  •  Ролик' in bpy.data.objects:
    cam = bpy.data.objects['06  •  Ролик']
else:
    cd = bpy.data.cameras.new('06  •  Ролик')
    cd.clip_start = 0.001
    cd.clip_end = 12
    cam = bpy.data.objects.new('06  •  Ролик', cd)
    (bpy.data.collections.get('02  •  Фотостудия') or s.collection).objects.link(cam)
cam.data.lens = 55
cam.location = Vector((0.24, -0.36, 0.145))
cam.rotation_euler = (Vector((0, 0.045, 0.075)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
s.camera = cam

bpy.ops.wm.save_as_mainfile(filepath=r'C:\Polyana\Blender\star_jump.blend', compress=True)
print('SAVED star_jump.blend')



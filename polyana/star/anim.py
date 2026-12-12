"""Анимация звезды: переворот через передний луч (кувырок по земле, а не вокруг центра).

Раньше вращение шло вокруг центра объекта — при 90° половина звезды уходила под землю.
Теперь поворот идёт вокруг точки касания: передний луч стоит на грунте, тело
переваливается через него. Смещение считается по формуле поворота вокруг точки P.
"""
import bpy, math
from math import radians, cos, sin
from mathutils import Vector

arm = bpy.data.objects['Звезда_риг']
s = bpy.context.scene
s.frame_start, s.frame_end = 1, 250
s.render.fps = 25

for pb in arm.pose.bones:
    pb.rotation_mode = 'XYZ'
    pb.rotation_euler = (0, 0, 0)
    pb.location = (0, 0, 0)
arm.rotation_euler = (0, 0, 0)
arm.location = (0, 0, 0)
if 'Подиум' in bpy.data.objects:
    bpy.data.objects['Подиум'].hide_render = False

D = 0.048          # расстояние от центра до точки опоры (передний луч), м


def key_arms(frame, b1, b2, b3, phase=0):
    for i in range(1, 6):
        f = frame + phase * (i - 1)
        for j, val in ((1, b1), (2, b2), (3, b3)):
            pb = arm.pose.bones[f'a{i}_b{j}']
            pb.rotation_euler = (radians(val), 0, 0)
            pb.keyframe_insert('rotation_euler', frame=f)


def key_flip(frame, deg, lift=0.0):
    """Поворот вокруг передней точки опоры: тело переваливается через неё."""
    th = radians(deg)
    arm.rotation_euler = (th, 0, 0)
    arm.location = (0.0, -D * (1 - cos(th)), D * sin(th) + lift * 0.001)
    arm.keyframe_insert('rotation_euler', frame=frame)
    arm.keyframe_insert('location', frame=frame)


# 1. лежит
key_arms(1, 0, 0, 0)
key_arms(25, 4, 2, 1, phase=2)
key_flip(1, 0)

# 2. подгибает лучи под себя — «чаша», тело чуть приподнимается на лучах
key_arms(60, 22, 9, 3, phase=3)
key_arms(95, 55, 20, 8, phase=2)
key_flip(70, 0, lift=3)
key_flip(95, 0, lift=5)

# 3. валится через передний луч
key_flip(120, 28)
key_arms(120, 44, 16, 6, phase=1)
key_flip(145, 72)
key_arms(145, 30, 10, 4, phase=1)
key_flip(170, 124)
key_arms(170, 8, 4, 2, phase=2)

# 4. падает на спину, лучи разбрасывает
key_flip(190, 168, lift=9)
key_arms(190, -14, -5, -2, phase=2)
key_flip(205, 180, lift=18)
key_arms(210, -18, -6, -2, phase=2)

# 5. улёгся
key_flip(250, 180, lift=17)
key_arms(250, -6, -2, -1, phase=2)

# камера ролика
if '06  •  Ролик' in bpy.data.objects:
    cam = bpy.data.objects['06  •  Ролик']
else:
    cd = bpy.data.cameras.new('06  •  Ролик')
    cd.lens = 62
    cd.clip_start = 0.001
    cd.clip_end = 12
    cam = bpy.data.objects.new('06  •  Ролик', cd)
    (bpy.data.collections.get('02  •  Фотостудия') or s.collection).objects.link(cam)
cam.location = Vector((0.16, -0.50, 0.25))
cam.rotation_euler = (Vector((0, -0.048, 0.05)) - cam.location).to_track_quat('-Z', 'Y').to_euler()
s.camera = cam

bpy.ops.wm.save_as_mainfile(filepath=r'C:\Polyana\Blender\star_anim.blend', compress=True)
print('SAVED star_anim.blend')



"""Проверка свободы костей: тело крутится, лучи отстают — спираль против вращения."""
import bpy
from math import radians

arm = bpy.data.objects['Звезда_риг']
s = bpy.context.scene
s.render.image_settings.media_type = 'IMAGE'
s.cycles.samples = 18
out = r'C:\Polyana\Blender\star\outputs'


def reset():
    for pb in arm.pose.bones:
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, 0)
        pb.location = (0, 0, 0)
    arm.rotation_euler = (0, 0, 0)


def shot(name, cam='01  •  Вид сверху', px=860):
    bpy.context.view_layer.update()
    s.camera = bpy.data.objects[cam]
    s.render.resolution_x = s.render.resolution_y = px
    s.render.filepath = out + '\\' + name
    bpy.ops.render.render(write_still=True)


# 1. покой
reset()
shot('spiral_0.png')

# 2. тело повёрнуто на 30°, лучи отстают: отставание растёт к кончику
reset()
arm.pose.bones['disc'].rotation_mode = 'XYZ'
arm.pose.bones['disc'].rotation_euler = (0, 0, radians(30))
for k in range(1, 6):
    for i, deg in enumerate((-14, -22, -30, -38), start=1):
        pb = arm.pose.bones[f'a{k}_b{i}']
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (0, 0, radians(deg))
shot('spiral_1.png')

# 3. то же, но с подъёмом кончиков — спираль в трёх измерениях
reset()
arm.pose.bones['disc'].rotation_mode = 'XYZ'
arm.pose.bones['disc'].rotation_euler = (0, 0, radians(30))
for k in range(1, 6):
    for i, (yaw, pit) in enumerate(((-14, 10), (-22, 16), (-30, 22), (-38, 26)), start=1):
        pb = arm.pose.bones[f'a{k}_b{i}']
        pb.rotation_mode = 'XYZ'
        pb.rotation_euler = (radians(pit), 0, radians(yaw))
shot('spiral_2.png', '02  •  Три четверти')
print('DONE')

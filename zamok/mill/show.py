"""Кадры и ролик из сохранённой копии. Выход без сохранения сцены."""
import sys
from pathlib import Path
sys.dont_write_bytecode=True
sys.path.insert(0,str(Path(__file__).parent))
from mill_site import *
setup()
if 'drive' in sys.argv:
    for group in s.collection.children:
        if not group.name.startswith('M01'):group.hide_render=True
    for ob in list(bpy.data.collections['M01 • Мельница'].all_objects):
        if ob.name not in ('M01.sun','M01.Bents','M01.Wheel','M01.Runner'):ob.hide_render=True
    camera('M01.drive',(10,8.25,6.16),(0,1.66,1.88),46)
    s.render.film_transparent=True
    s.render.image_settings.color_mode='RGBA'
    if 'turn' in sys.argv:
        s.camera=s.objects['M01.drive']
        s.render.resolution_x=960
        s.render.resolution_y=640
        s.cycles.samples=6
        s.cycles.use_animated_seed=False
        s.render.filepath=str(out/'gear'/'frame_')
        bpy.ops.render.render(animation=True)
    else:
        render('drive','',1440,960,24)
elif 'movie' in sys.argv:
    # Для крупного плана отключаем удалённые коллекции только в памяти.
    for group in s.collection.children:
        if not group.name.startswith('M01'):group.hide_render=True
    for o in list(bpy.data.collections['M01 • Берег'].objects):
        v=o.location-O
        if abs(v.dot(X))>18 or v.dot(Y)>11 or v.dot(Y)<-4:o.hide_render=True
    # Оставляем исходный рельеф, без остальной дальней сцены.
    terrain=s.objects['valley_land']
    s.collection.objects.link(terrain)
    s.camera=s.objects['M01.motion']
    s.camera.data.lens=32.5
    s.render.resolution_x=960
    s.render.resolution_y=640
    s.cycles.samples=8
    s.cycles.use_animated_seed=False
    s.render.filepath=str(out/'wheel'/'frame_')
    s.frame_step=1
    if 'quick' in sys.argv:s.frame_end=7
    bpy.ops.render.render(animation=True)
elif 'proof' in sys.argv:
    for n in ('castle','reach','water'):render(n,'proof-',1024,680,5)
else:
    for n in ('water','axle','plan','castle','reach'):
        render(n,'',1800,1200,24)

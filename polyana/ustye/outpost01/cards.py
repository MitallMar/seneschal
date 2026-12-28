"""Only generate two drafts. The shared registry assigns the IDs on apply."""
from pathlib import Path
import sys,json
out=Path(sys.argv[1])/'qa'
def draft(name,title,alias,tags,note,files):
    items=[dict(slot=k,role=r,label=t,path='Outpost01/'+p) for k,r,t,p in files]
    ver=dict(rev='v01',state='study',rights='review',origin='Sculta 0.5.1, Rootcause WASM, Blender 5.2.1, Godot 4.8, карты Poly Haven',note=note,
             primary='glb',poster='view',files=items)
    entry=dict(id='auto',title=title,kind='land',family='Немая застава',aliases=[alias],tags=tags,links=[],version=ver)
    (out/(name+'.json')).write_text(json.dumps(entry,indent=2,ensure_ascii=False),'utf8')
draft('entry','Немая застава · XV ярус','Outpost01',['Устье','аванпост','руины','башня','подземелье','застава','Sculta','Rootcause'],
      'Художественная проба для XV яруса. Игровая зона около 30 × 40 м, скальные кулисы выходят за её границы. Полная сетка для осмотра. Две поверхности и верхняя лестница в отдельном стенде. Путям игры и канону статус не присваивался. Рядом с Outpost.exe хранить Models. Автономный просмотр XV.html.',[
      ('glb','model','Руины и каверна без отряда','Models/Redoubt.glb'),
      ('view','image','Панорама с искателями','Views/Vista.png'),
      ('master','master','Полная сцена, камеры и свет','Models/Redoubt.blend'),
      ('party','model','Группа с факелами на основе DI-0052@E37_model01/equipped_lod','Models/Expedition.glb'),
      ('paths','anchors','Камеры и пять маршрутов','Models/site.json'),
      ('concept','reference','Расположение башен и провала','Source/Concept.png'),
      ('film','movie','Пролёт из Godot · 24 с · Full HD 60','Outpost.mp4'),
      ('gate','image','Внутренние врата','Views/Gate.png'),
      ('socket','image','Износ у гнезда ворот','Views/LeftSocket.png'),
      ('vault','image','Нижняя галерея','Views/Vault.png'),
      ('plan','image','Срез без потолка','Views/Plan.png')])
draft('blocks','Тёсаный камень · 24 блока','Outpost01-Quarry',['Устье','архитектура','камень','кладка','стена','Sculta','блоки'],
      'Одна локальная сетка на заготовку, начало координат в центре. Продольная ось X. Шаг 46, 69, 92 и 115 см с учётом шва 12 мм. Четыре стороны у каждой заготовки. Папка Kit/Browser для Asset Browser. Повороты в Kit/Quarry.html. Арочные и радиальные камни изготовлены отдельно.',[
      ('glb','model','24 блока на витрине','Kit/Blocks.glb'),
      ('view','image','Виды из Cycles','Kit/Index.png'),
      ('master','master','Библиотека коллекций Blender','Kit/Browser/Quarry.blend'),
      ('raw','source','Заготовки до износа','Kit/Rack.sculta'),
      ('shapes','anchors','Локальные размеры и отпечатки граней','Kit/Blocks.json'),
      ('placement','anchors','Повороты и посадка блоков в руинах','Kit/Placement.json'),
      ('detail','image','Кладка и повреждения вблизи','Views/Flank.png')])

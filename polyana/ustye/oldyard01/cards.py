from pathlib import Path
import json,sys
root=Path(sys.argv[1] if len(sys.argv)>1 else 'C:/Polyana/Dolya/art/OldYard01')
for key,title,tag,items in [
('forge','Кузница с точильней','кузня',[('foot','Основание'),('posts','Каркас'),('rafters','Стропила'),('building','Кровля'),('start','Один горн'),('repair','Точильня'),('ruin','Запустение')]),
('inn','Постоялый двор с галереей','гостиница',[('start','Трактир')]),
('scales','Гильдейская весовая','аркада',[])]:
    files=[dict(slot='glb',role='model',label='Развитое здание',path='OldYard01/models/'+key+'.glb'),dict(slot='view',role='image',label='Вид с улицы в Blender',path='OldYard01/views/'+key+'.png')]
    for stage,label in items:files.append(dict(slot=stage,role='model',label=label,path=f'OldYard01/models/states/{key}_{stage}.glb'))
    v=dict(rev='v01',state='study',rights='review',origin='Старый двор 01 · Sculta 0.5.1 и Blender 5.2.1, карты Poly Haven',note='Наружная архитектура. Показ в Godot 4.8 с масштабной фигурой. Без навигации и коллизий. Общая сцена OldYard01/models/OldYard.blend.',primary='glb',poster='view',files=files)
    entry=dict(id='auto',title=title,kind='land',family='Старый двор',aliases=['OldYard01-'+key],tags=['Устье','здание','Sculta',tag],links=[],version=v)
    (root/'source'/(key+'_draft.json')).write_text(json.dumps(entry,ensure_ascii=False,indent=2),encoding='utf8')

from pathlib import Path
import json,sys
root=Path(sys.argv[1])
catalog=Path(__file__).parent.parent/'library/catalog'
for n in [101,102,103]:
    id=f'DI-{n:04d}'
    obj=json.loads((catalog/(id+'.json')).read_text('utf8'))
    v=next(x for x in obj['versions'] if x['rev']=='v01')
    v.pop('fingerprint')
    for f in v['files']:
        for k in ['bytes','sha256','model']:f.pop(k,None)
        f['path']=f['path'].replace('OldYard01/','OldYard02/')
        assert (root.parent/f['path']).is_file()
    v.update(rev='v02',state='study',rights='review',origin='Старый двор 02 · карты Poly Haven CC0 и обработка в Blender, исходная сетка v01',note='Вариант для сравнения. Проверены координаты треугольников, карты и смена материала в Godot. Исходная и новая версии имеют разные UV. Авторы и исходные карты в OldYard02/SOURCES.md. Полная сцена OldYard02/models/OldYard.blend.')
    (root/'source'/(id+'.json')).write_text(json.dumps({'id':id,'version':v},ensure_ascii=False,indent=2),'utf8')

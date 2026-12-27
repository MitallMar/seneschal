"""Prepare registry drafts. Only the standard library CLI writes to the DI catalogue."""
from pathlib import Path
import sys
from bridge import ART, FAMILY, BASE, KIT, require, read, save, sha, fresh, Catalog
from equipment.delivery import verify

MODELS=[
('glb','model','Подробно','coat/steel.glb'),('lod','model','В походе','coat/steel_lod.glb'),
('special','model','Вторая отделка','coat/special.glb'),('special_lod','model','Вторая отделка в походе','coat/special_lod.glb'),
('master','master','Четыре сборки Blender','coat/edit.blend'),
('sculta','source','Конструкция Sculta','raw.sculta'),('sculta_lod','source','Сборка для похода','raw_lod.sculta'),
('raw','model','Детали до доводки','raw.glb'),('raw_lod','model','Походные детали до доводки','raw_lod.glb'),
('recipe','source','Рецепт и оси хвата','recipe.json'),
('icon','reference','Иконка с подробной сетки','coat/steel.png'),('icon_special','reference','Иконка второй отделки','coat/special.png'),
('geometry','source','Проверка двух сеток','geometry.json'),('mount','source','Опоры рукояти','joint.json'),
('receipt','source','Опись сборки','report.json')]
VIEWS=[('hand','В дозоре',''),('handfar','Поле 16 м','_lod_field16'),('hand32','Поле 32 м','_lod_field32'),
       ('neutral','Без цвета','_gray'),('grip','Обхват левой кистью','_fist'),('inside','Изнанка','_back')]
COMMON=[('code','package','Конструктор и мастерская','Shield01.zip'),('checks','source','Сводка серии','checks/series.json'),
        ('poses','source','Сверка с 24 группами на фигуре','checks/hold.json'),('proof','report','Как посмотреть и что проверено','REVIEW.md'),
        ('film','movie','Три щита · стойка, оборот и хват','Щиты Устья.mp4')]

def draft(code):
    root=ART/'Shield01'
    r=FAMILY[code]
    receipt=verify(root/'items'/code)
    series=read(root/'checks/series.json')
    for n,h in series['sha256'].items():require(sha(root/'checks'/n)==h,n)
    require(series['items'][code]['tested']==6744 and receipt['finished'],'missing verification')
    slots=[]
    def add(key,role,label,path):
        require((root/path).is_file() and (root/path).stat().st_size>0,path)
        slots.append(dict(slot=key,role=role,label=label,path='Shield01/'+path))
    for key,role,label,path in MODELS:add(key,role,label,'items/'+code+'/'+path)
    for key,label,tail in VIEWS:add(key,'image',label,'frames/'+code+'_orc_m'+tail+'.png')
    for row in COMMON:add(*row)
    note=r['note']+' Две отделки, две сетки. Проверены стойка и обхват на шести фигурах. Блок, удар и художественное утверждение открыты.'
    v=dict(rev='v01',state='tested',rights='review',origin='Щиты Устья · Shield01 · Sculta 0.5.1 → Blender 5.2.1 → Godot 4.8',
           note=note,primary='glb',poster='icon',files=slots)
    return dict(id='auto',title=r['name']+' «'+r['title']+'»',family='Щиты Устья',kind='gear',
                aliases=[code,code+'-'+r['slug']],tags=['снаряжение','щит','Sculta','левая рука','Shield01','I–III'],
                links=[dict(to=BASE.split('@')[0],note='Эталон размера и хвата · '+BASE),
                       dict(to=KIT.split('@')[0],note='Левая кисть · '+KIT+' · без плаща')],version=v)

def match():
    cat=Catalog()
    refs={'E11':BASE}
    for code in FAMILY:
        ref,v=cat.resolve(code)
        d=draft(code)
        require(v['rev']=='v01' and len(d['version']['files'])==len(v['files']),'wrong version')
        for f in d['version']['files']:
            require(cat.file(ref,f['slot'])==ART/f['path'],'different slot '+f['slot'])
        refs[code]=ref
    return refs

if __name__=='__main__':
    if sys.argv[1]=='--check':
        versions=match()
        path=ART/'Shield01/catalog.json'
        if path.exists():require(read(path)['versions']==versions,'local index differs')
        else:save(path,dict(versions=versions,program='Shield01',version=1))
        print(versions)
    else:
        folder=fresh(Path(sys.argv[1]))
        for c in FAMILY:save(folder/(c+'.json'),draft(c))

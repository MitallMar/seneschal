"""Validate the static sword delivery and prepare, but do not apply, a DI draft."""
from pathlib import Path
import argparse
import sys
import zipfile
import subprocess
from PIL import Image
sys.path.insert(0,str(Path(__file__).parent))
from build import HOME, archive, check_sources
from equipment.common import fresh, read, require, save, sha
from equipment.delivery import verify, revision


def receipt(out,work,room,views):
    r = verify(out)
    require(r['finished'] and revision()==r['source_sha256'], 'different workshop')
    require(check_sources().inputs==r['inputs'],'different donors')
    for f,h in r['builder'].items():
        require(sha(HOME/f)==h,'changed generator '+f)
    for k in ('steel','special'):
        with Image.open(out/'coat'/(k+'.png')) as im:
            require(im.size==(768,768) and im.mode=='RGBA' and im.getchannel('A').getextrema()==(0,255),'icon')
            x,y,a,b = im.getbbox()
            require(min(x,y,768-a,768-b)>4,'clipped icon')
    stage = read(room/'review.json')
    require(stage['source']==sha(out/'report.json') and stage['views']==5 and stage['capture'],'Godot inputs')
    for kind in ('steel','special','steel_lod','special_lod'):
        require(sha(room/(kind+'.glb'))==sha(out/'coat'/(kind+'.glb')),'Godot copy')
    require(read(out/'reopen.json')['packed']==12,'external maps')
    for side in read(out/'joints.json').values():
        require(len(side['contacts'])==24 and len(side['clear_mm'])==17,'contact tests')
    archive(out)
    # Verify a fresh run on this locally authored archive before declaring it reusable.
    replay = fresh(work/'code')
    with zipfile.ZipFile(out/'skopa-source.zip') as ar:
        ar.extractall(replay)
    p = work/'replay'
    subprocess.run([sys.executable,'-B','-X','utf8',replay/'build.py',p,'--raw','--portable'],check=True,timeout=100)
    repeated = {}
    for key in ('raw.glb','raw_lod.glb','raw.sculta','raw_lod.sculta','recipe.json','parts.json','geometry.json'):
        require(sha(p/key)==sha(out/key),'different replay '+key)
        repeated[key]=sha(p/key)
    target=fresh(out/'review')
    for src,keys in ((room,'detail reverse neutral lod special'),(views,'scale-steel-detail far-scale-steel-detail far-scale-steel-lod parts-steel-detail page')):
        for k in keys.split():
            f=src/(k+'.png')
            with Image.open(f) as im: im.verify()
            (target/f.name).write_bytes(f.read_bytes())
            require(sha(target/f.name)==sha(f),'copy')
    save(target/'checks.json',dict(godot=stage,observations=read(room/'observations.json'),
         reproduced=repeated,files={f.name:sha(f) for f in target.glob('*.png')},
         archive=sha(out/'skopa-source.zip'),viewer={f.relative_to(out).as_posix():sha(f)
         for f in [out/'index.html',out/'viewer.js',*sorted((out/'data').glob('*.js'))]}))


def draft(out,file):
    verify(out)
    rows=[]
    def add(slot, role, label, name):
        rows.append(dict(slot=slot,role=role,label=label,path=(out/name).relative_to('C:/Polyana/Dolya/art').as_posix()))
    for suffix in ('','_lod'):
        title = 'Походная сетка' if suffix else 'Подробная сетка'
        add('lod' if suffix else 'glb','model',title+' · сталь','coat/steel'+suffix+'.glb')
        add('special'+suffix,'model',title+' · воронение','coat/special'+suffix+'.glb')
        add('raw'+suffix,'model',title+' · детали Sculta','raw'+suffix+'.glb')
        add('sculta'+suffix,'source',title+' · программа Sculta','raw'+suffix+'.sculta')
    add('master','master','Четыре коллекции и 12 карт','coat/edit.blend')
    add('recipe','source','Параметры и опоры','recipe.json')
    add('parts','source','Шесть узлов и имена деталей','parts.json')
    add('icon','reference','Иконка · сталь','coat/steel.png')
    add('icon_special','reference','Иконка · воронение','coat/special.png')
    add('view','image','Общий вид','Skopa.png')
    add('close','image','Эфес','Wings.png')
    add('night','image','Воронение','Night.png')
    add('scale','image','Рядом с искателем','review/scale-steel-detail.png')
    add('field','image','Высота искателя 100 пикселей','review/far-scale-steel-lod.png')
    add('code','package','Рецепт и программы сборки','skopa-source.zip')
    add('joints','report','Стыки, просветы, посадочные размеры','joints.json')
    add('geometry','report','Проверка сеток','geometry.json')
    add('proof','report','Проверка экспорта и состава','report.json')
    add('checks','report','Повтор, Godot, кадры','review/checks.json')
    links=[dict(to='DI-0083',note='Профиль навершия E02, изменён центр.'),
           dict(to='DI-0096',note='Из v01 взяты обмотка, оковки и упор.'),
           dict(to='DI-0104',note='Клеймо мастерской E05.'),
           dict(to='DI-0097',note='Из v02 взята мерка actor_lod. Только сравнение роста.')]
    save(file,dict(id='auto',title='Двуручный меч «Скопа»',kind='gear',family='Мечи Устья',
        aliases=['E28','E28-skopa'],tags=['цвайхандер','двуручное оружие','меч','Sculta','снаряжение'],
        links=links,version=dict(rev='v01',state='tested',rights='review',primary='glb',poster='icon',files=rows,
        origin='Sword01 · Sculta 0.5.1 → Blender 5.2.1 → Godot 4.8',
        note='Прямой клинок, два ловителя, гарда с клювами. Две отделки и две сетки. Статический осмотр. Хват двумя руками и бой на риге не проверялись.')))


if __name__=='__main__':
    a=argparse.ArgumentParser()
    for name in ('out','work','room','views'):
        a.add_argument(name,type=Path)
    opt=a.parse_args()
    w=fresh(opt.work)
    receipt(opt.out,w,opt.room,opt.views)
    draft(opt.out,w/'draft.json')

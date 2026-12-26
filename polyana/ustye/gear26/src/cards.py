"""Prepare drafts. Explicit library register and use commands are separate."""
from pathlib import Path
import json,hashlib
a=Path('C:/Polyana/Dolya/art/Gear26')
w=Path('C:/Polyana/_work/Ustye/Gear26')
cat=Path(__file__).resolve().parents[2]/'library'/'catalog'
cards={p.stem:json.loads(p.read_text(encoding="utf-8")) for p in cat.glob('DI*.json')}
for code,num,sub,note in [
 ('E02',83,'arms','Меч «Кромка». Центр хвата, прямая гарда, кожаная обмотка и круглое навершие.'),
 ('E11',84,'arms','Щит «Спуск». Срезанные углы, окантовка из сыромяти, тыльная рукоять и ремень.'),
 ('E37',52,'tailor','Лёгкая стёганая куртка. Новый крой с опорой на jacket_direct. Согнутые руки в примерке, опущенные для осмотра.'),
 ('E21',53,'leather','Походный ранец. Новый объём по рисунку со скаткой. Лямки по фигуре в узле Harness общей сборки.'),
 ('EQ34',85,'leather','Сумка личного аварийного запаса. Две петли. Остаётся на поясе после снятия ранца.')]:
 key=f'DI-{num:04}'
 c=cards[key]
 source=next(v for v in c['versions'] if v['rev']==code+'_ink01')
 assert source['files'][0]['sha256']==hashlib.sha256((a/'icons'/(code+'.png')).read_bytes()).hexdigest()
 paths=[]
 def add(slot,role,label,p):
    assert (a/p).is_file()
    paths.append(dict(slot=slot,role=role,label=label,path='Gear26/'+p))
 for suf,slot,tag in [('', 'glb','Вблизи'),('_lod','lod','В походе')]:
    add(slot,'model',tag,f'{sub}/{code}{suf}.glb')
    add('view'+suf,'image','Студия · '+tag,f'studio/{code}{suf}.png')
    if code=='E37':
        add('display'+suf,'model','Куртка с опущенными рукавами · '+tag,f'tailor/E37_display{suf}.glb')
 for n in (64,128,256,512):
    add('icon'+str(n),'reference','Ячейка · '+str(n),f'icons/{n}/{code}.png')
 add('master','master','Исходная сцена',sub+'/'+sub+'.blend' if sub!='tailor' else 'scene/kit.blend')
 add('proof','report','Проверка и ограничения','REVIEW.md')
 if code in ('E37','E21'):
    add('equipped','model','На искателе, общая сцена','scene/team.glb')
    add('equipped_lod','model','Походная фигура, общая сцена','scene/team_lod.glb')
 d=dict(id=key,version=dict(rev=code+'_model01',state='tested',rights='review',origin='Мастерские у спуска · 01 · '+code+'_ink01 · локальное построение в Blender',note=note+' Статическая примерка на одном человеке, просмотр в Godot 4.8. Движение и право выпуска отдельно.',primary='glb',poster='view',files=paths))
 (w/(code+'_model.json')).write_text(json.dumps(d,ensure_ascii=False,indent=2),encoding='utf-8')
 print(key,c['current'],len(paths))

"""Make one offline reading sheet from already captured examples. No model or network calls."""
import sys,json,hashlib,base64
from pathlib import Path
src=Path(__file__).parent
base=Path(sys.argv[1])
dest=Path(sys.argv[2])
def read(n):return json.loads((base/n).read_text(encoding='utf-8-sig'))
assert read('v02/checks.json')['version']=='6dcc79179fbeaf5274946945c52d651ec7782ead66cfe169b24f5e663748b1e2'
survey=read('review/survey02.json')
cross=read('review/cross.json')['Hound02']
labels=read('50-trials/proof/shots.json')['frames']
cards=read('review/cards.json')
def flags(name,side,frame):
    bend=any(a<=frame<=b for a,b in survey[name][side]['after']['double']['60'])
    hit=any(t[0]==frame for t in cross[name][side])
    return int(bend)*2+int(hit)
examples=[]
for name,side,frame,expected,title,note in [
 ('run','R',22,3,'Бег · оба признака','Пясть резко уходит назад, пальцы направлены вперёд. В том же отсчёте пересекаются треугольники. Сначала стоит проверить траекторию суставов, затем заново измерить поверхность.'),
 ('trot','L',26,2,'Рысь · выраженный изгиб','Зигзаг заметен в профиль. На проверенном участке пересечений нет. Проверка только сетки пропустила бы этот случай.'),
 ('strike','L',11,1,'Выпад · только пересечение','Лапа вытянута. Углы небольшие, но участок над пальцами складывается сам в себя. Одно ограничение сгиба этот случай пропустит.'),
 ('alert','R',25,0,'Настороженность · контроль','Оба признака отсутствуют. Такой фрагмент нужен для сравнения, чтобы при исправлении других движений сохранить хорошую позу.')]:
    assert flags(name,side,frame)==expected
    card=next(c for c in cards if c['id']==name)
    assert card['samples'][0][:2]==[frame,side]
    tag=name+'_0'
    assert any(v[0]==name and v[1]==tag and v[2]==frame for v in labels)
    image=base/'50-trials/proof'/(tag+'.jpg')
    examples.append(dict(name=card['title'],title=title,note=note,
        meta=('Правая' if side=='R' else 'Левая')+' передняя лапа · кадр '+str(frame)+' · '+name,
        image='data:image/jpeg;base64,'+base64.b64encode(image.read_bytes()).decode()))
text=(src/'page.html').read_text(encoding='utf-8-sig')
assert text.count('/*EXAMPLES*/')==1
page=text.replace('/*EXAMPLES*/',json.dumps(examples,ensure_ascii=False,separators=(',',':')))
dest.mkdir(exist_ok=True,parents=True)
(dest/'index.html').write_text(page,encoding='utf8')
print('PASS exported',len(examples),'observed cases',len(survey),'clips',hashlib.sha256(page.encode()).hexdigest())

"""One review record per action plus separate poses when severity peaks at another time."""
from pathlib import Path
import json
home=Path(__file__).resolve().parents[1]
def read(n):
    return json.loads((home/'review'/n).read_text(encoding='utf8'))
survey=read('survey02.json')
cross=read('cross.json')
turns=['leap'+s+str(d) for d in [90,180,360] for s in ['Left','Right']]
titles={
'run':'Бег','start':'Разгон','stop':'Торможение','trotRun':'Рысь → бег','runTrot':'Бег → рысь',
'trot':'Рысь','trotOut':'Выход из рыси','trotWalk':'Рысь → шаг','strike':'Выпад','miss':'Промах',
'walk':'Шаг','walkTrot':'Шаг → рысь','walkIn':'Начало шага','walkOut':'Выход из шага','trotIn':'Переход на рысь',
'alert':'Настороженность','bite':'Укус','prepare':'Подготовка','interrupt':'Прерывание','hit':'Получение удара','fall':'Падение',
'stepLeft45':'Доворот на 45° влево','stepRight45':'Доворот на 45° вправо','left90':'Шаг на 90° влево','right90':'Шаг на 90° вправо',
'left180':'Шаг на 180° влево','right180':'Шаг на 180° вправо'}
assert set(survey)==set(titles)|set(turns)
entries=[]
for name in turns+list(titles):
    data=survey[name]
    changed=name in turns
    if changed:
        deg=name.split('Left' if 'Left' in name else 'Right')[1]
        heading='Прыжок на '+deg+'° '+('влево' if 'Left' in name else 'вправо')
    else:heading=titles[name]
    def pick(d):
        return d['after']['score'] or 0
    side=max(data,key=lambda s:pick(data[s]))
    strength=pick(data[side])
    events={s:data[s]['after']['double']['60'] for s in 'LR'}
    has=any(events.values())
    bad=cross['Hound02'][name]
    collisions=[(row[1],s,row[0]) for s,rows in bad.items() for row in rows]
    peak=max(collisions) if collisions else None
    worst=min((v['min'],s,v['frame'],band) for s in 'LR' for band,v in data[s]['after']['bands'].items())
    code='jump' if changed else ('both' if has and peak else 'bend' if has else 'skin' if peak else 'other')
    samples=[]
    if changed:
        assert not has and peak is None
        assert all(cross['Original'][name][s] for s in 'LR')
        samples.append([data['L']['transfer']['apex'],'R' if 'Left' in name else 'L','air'])
    else:
        if has or (not peak and strength>45):samples.append([data[side]['after']['frame'],side,'shape'])
        if peak:samples.append([peak[2],peak[1],'cross'])
        if not samples or name in ('fall','strike','miss'):samples.append([worst[2],worst[1],'ratio'])
    entries.append(dict(id=name,title=heading,code=code,samples=samples,score=strength,
            frames=events,cross=[len(bad[k]) for k in 'LR'],peak=peak,smallest=worst))
for mode in ('jump','both','skin','bend','other'):
    print(mode,[d['id'] for d in entries if d['code']==mode])
(home/'40-stage/Stand/cases.json').write_text(json.dumps(entries,ensure_ascii=False,indent=2),encoding='utf8')

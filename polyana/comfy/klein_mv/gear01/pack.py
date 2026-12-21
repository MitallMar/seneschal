"""Prepare text only. Each reviewer file needs its own future FLBR attachment."""
import hashlib
import json
import re
import sys
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here.parent / 'five'))
from batch import items

levels = {1:'простая работа', 2:'добротная работа', 3:'мастерская работа'}
slots = {'F':'Анфас', 'L':'Первый профиль', 'B':'Оборот', 'R':'Второй профиль'}
angles = {'L':'90 degrees, front facing screen left','B':'180 degrees, straight rear view',
          'R':'90 degrees in the opposite direction, front facing screen right'}

def validate(records):
    seen = set()
    for row in records:
        key = row['id']
        if not re.fullmatch('[a-z][a-z0-9_]{1,35}',key) or key in seen:
            raise ValueError(f'Invalid or repeated ID {key}')
        seen.add(key)
        q = row['quality']
        if type(q) is not int or q not in levels or key.split('_').count(f'q{q:02}') != 1:
            raise ValueError(f'Quality mismatch {key}')
        if set(row['views']) != set(slots) or set(row['turn_prompts'])!=set(angles) or len(row['criteria']) != 3:
            raise ValueError(f'Incomplete directions {key}')
        fields = [row[k] for k in ('name','source','condition','read','prompt','mv','inventory')]
        for value in [*fields, *row['criteria'], *row['views'].values(), *row['turn_prompts'].values()]:
            if not isinstance(value,str) or not value.strip():
                raise ValueError(f'Missing text {key}')

def review(row):
    return '\n'.join([
        row['id']+' · '+row['name'],
        'Условное качество изготовления — '+levels[row['quality']]+'.',
        'Состояние по замыслу художника — '+row['condition'],
        'Сохраняй заданные повреждения. Проверь их расположение. Утрата, лишняя копия или перенос повреждения на другую сторону требуют внимания.',
        'Съёмка ортографическая, масштаб общий. Числовой допуск глубины не задан. Проверяй совместимость конструкции по видимым признакам.',
        '', 'Обязательные признаки',
        *[f'{i}. {v}' for i,v in enumerate(row['criteria'],1)],
        '', 'Что видно при повороте',
        *[f'{s} · {row["views"][s]}' for s in slots],
        '', 'Для проверки на игровом масштабе',row['read'],
        'Если приложен только крупный лист, фактическую читаемость в Godot по нему подтвердить нельзя.'
    ])

def build(out, instruction):
    rows = json.loads((here/'items.json').read_text(encoding='utf-8-sig'))
    validate(rows)
    if [r for r,_ in items(here)] != rows:
        raise ValueError('Batch reader mismatch')
    prefix = instruction.read_bytes()
    if hashlib.sha256(prefix).hexdigest() != '818768109876f0500a63800dbbe50557312d298864fee5b98ebf9f5deadcbae3':
        raise ValueError('Expected the reviewed original DeepSeek v0.5')
    files = {'items.json':(here/'items.json').read_bytes()}
    text = ['УСТЬЕ  /  СНАРЯЖЕНИЕ 01',
            'Текстовые задания для игровых моделей и инвентаря',
            'q01 — простая работа   ·   q02 — добротная   ·   q03 — мастерская',
            'Ступень обозначает качество изготовления. Состояние указано отдельно. Ограничений на уровень героя это не вводит.',
            'Для Klein — один предмет целиком. MV-Adapter получает утверждённый анфас. Для отдельного поворота и инвентаря используй этот же анфас как референс.',
            'Смотри на силуэт и крупные детали при уменьшении. Размер миниатюры зависит от камеры и интерфейса Godot.']
    for row in rows:
        k = row['id']
        fields = (('prompt','Klein · анфас'),('mv','MV-Adapter · поворот'),('inventory','Инвентарь · по референсу'))
        text.extend(['','─'*58,k+'   /   '+row['name'],row['source'],'Состояние — '+row['condition'],'В игре — '+row['read']])
        for field,label in fields:
            files[k+'/'+field+'.txt']=(row[field]+'\n').encode()
            text.extend(['',label,row[field]])
        for s,angle in angles.items():
            prompt = (f'Rotate the exact reference object around its upright axis by {angle}. '
                      +row['turn_prompts'][s]+' Preserve the original construction, condition, materials, '
                      'painted finish, height, orientation and framing. One complete object, orthographic view, '
                      'plain light gray background, diffuse light, no labels, hands or extra objects.')
            files[k+'/turn-'+s+'.txt']=(prompt+'\n').encode()
            text.extend(['',s+' · '+slots[s]+' по референсу',prompt])
        text.extend(['','Четыре вида',*[f'{s} · {n} — {row["views"][s]}' for s,n in slots.items()],
                     '','Проверка',*row['criteria']])
        files[k+'/review-v05.txt']=prefix+b'\n\n'+review(row).encode()+b'\n'
    files['prompts.txt']=('\n'.join(text)+'\n').encode()
    out.mkdir(parents=True,exist_ok=False)
    with ZipFile(out/'gear01.zip','x',ZIP_DEFLATED) as z:
        for name,data in files.items():
            path=out/name
            path.parent.mkdir(parents=True,exist_ok=True)
            path.write_bytes(data)
            z.writestr(name,data)
    with ZipFile(out/'gear01.zip') as z:
        assert z.testzip() is None and set(z.namelist())==set(files)
        for name,data in files.items():
            assert z.read(name)==data==(out/name).read_bytes()
    print(len(rows),'items,',len(files),'verified files')

if __name__=='__main__':
    build(Path(sys.argv[1]), Path(sys.argv[2]))

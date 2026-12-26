"""Build the portable, offline catalogue from the selected local deliverables."""
from pathlib import Path
import json,html,sys,datetime,re
root=Path(__file__).resolve().parents[2]
stage=root/'00-stage'
review=root/'90-review'
def url(path):
    if not path:return ''
    p=root/path
    assert p.is_file() and p.stat().st_size>0,str(p)
    return p.relative_to(root).as_posix()
def optional(path):
    return url(path) if path and (root/path).is_file() else ''
def ready(who,code,step,version='v01'):
    d=root/f'{who}/ready/{code}/{step}/{version}'
    assert (d/'READY.md').is_file(),d
    return d
def esc(s):return html.escape(s,quote=True)
def link(label,p):
    return f'<a href="{esc(url(p))}" target="_blank" rel="noopener">{esc(label)}</a>' if p else ''
def header(no,title,sub):
    return f'<header><span>{no}</span><div><h2>{title}</h2><p>{sub}</p></div></header>'
def art(code,ver):
    d=ready('10-art',code,'виды',ver)
    return [url(d/k) for k in ['01_front.png','02_nose_left.png','03_back.png','04_nose_right.png']]
def version(code):return 'v02' if code in ['F01','F02','F03'] else 'v01'
def js(o):return json.dumps(o,ensure_ascii=False).replace('</','<\\/')
names=['Осыпник','Скребок','Перевозчик','Кружник','Плотовик','Борзая']
titles=['Замах широкой клешни','Нырок под плиту','Рывок за ремень','Бросок с карниза','Переправа с выводком','Обход стаей']
descriptions=[
'Смотрите на охристую лопату справа у самого зверя. Перед взмахом Осыпник делает три шага боком, переставляет свободные лапы и замирает на восьми опорах.',
'Две бледные стружки выдают нору. Скребок сбрасывает скорость, пригибается и проходит под плитой. На самом узком участке над спиной осталось 12 мм.',
'У родственника Осыпника тот же шаг. Вместо низкой лопаты он поднимает крюк над спиной и дёргает за край ремешка. Захват смещается на 43 см.',
'Узнайте его по нависающей складке над глазами. Это фоновая птица у норы Скребка. Рядом с насестом свет фонаря выдаёт движение крыла.',
'Плетёнка держится между двумя продольными гребнями. Над мхом видны уши двух детёнышей. Взрослый прикрывает им путь к воде широким хвостом.',
'Щитки над плечами переходят в короткий гребень. У матёрой борзой он выше, а на передней пластине виден скол. Размеры сверяли с архивной фигурой из Action01.']
lengths=['Размах опор 1,65 м','Корпус 0,63 м','Высота крюка 0,85 м','Размах крыльев 1,85 м','Корпус 1,16 м','Длина на рисунке 2,17 м']
notes=[
'На реконструкции малая клешня отделилась от тела, большая срослась с ногой. В ролике движется модель, собранная в Blender. На щите видны два светлых включения.',
'Реконструкция дала две ветви хвоста и слила резцы. При импорте ручной модели пришлось сохранить все ключи вращения. Восстановили два пропущенных ключа передних лап.',
'В каждом из двух общих клипов совпало 93 из 102 каналов. В Godot совпали 1 648 положений стоп. Рывок проверен по точке захвата. Движение свободного конца ремня поставлено вручную.',
'Под козырьком на опоры приходится восемь когтей. На испытании в Godot каждая точка опоры отделена от камня меньше чем на полмиллиметра.',
'Мостик, гребни и детёныши даны отдельными рисунками. Для сопоставления силуэта на четырёх видах показан взрослый без груза.',
'Источником масштаба послужила борзая длиной 2,23 м. На листе длина меньше на 6 см. Матёрая показана в отдельной врезке при том же масштабе.']
selection=json.loads((stage/'selection.json').read_text(encoding='utf-8-sig'))
fauna=[]
for i,name in enumerate(names):
    code=f'F{i+1:02}'
    fig=selection[code]
    d=ready('10-art',code,'виды')
    links=[('Входные PNG',d/'READY.md'),('Сверка видов',review/code/'виды-v01/overlay.png')]
    if fig.get('rig'):
        m=ready('20-motion',code,'движение',fig['rig'])
        links=[('Blender',m/f'{code}.blend'),('GLB',stage/'Etude/animals'/f"{fig['model']}.glb"),('Движение',m/'READY.md')]+links
        if fig.get('tex'):links.append(('Окраска',ready('30-local',code,'материал',fig['tex'])/'READY.md'))
    if code in ('F01','F02'):
        proof=ready('30-local',code,'объём')
        links.append(('Дефект объёма',proof/('clean/clay.jpg' if code=='F01' else 'details.jpg')))
    if code=='F03':links.append(('Перенос шага',review/code/'движение-v01/transfer.json'))
    if code=='F04':links.append(('Схема крыла',ready('10-art',code,'крыло')/'03_dorsal_axes.png'))
    if code=='F05':links.append(('Семья',ready('10-art',code,'выводок')/'04_family.png'))
    if code=='F06':links.append(('Архив',stage/'frames/archive01/archive_16.png'))
    if fig.get('clip'):links.insert(0,('Фильм',stage/fig['clip']))
    fauna.append(dict(name=name,id=code,title=titles[i],desc=descriptions[i],size=lengths[i],note=notes[i],
        pics=art(code,version(code)),sources=art(code,'v01'),links=[(t,url(p)) for t,p in links],
        clip=url(stage/fig['clip']) if fig.get('clip') else '',poster=url(stage/fig['poster']) if fig.get('poster') else '',cost=fig.get('cost','')))
panels=[]
for no in range(1,5):
    code=f'S{no:02}'
    if not (review/code/'лист-v01.md').exists():continue
    pack=ready('10-art',code,'лист')
    image=pack/f'{code}.png'
    panels.append({'title':['Шесть видов I яруса','Одна развилка','Галереи II яруса','Сухие протоки III яруса'][no-1],
        'pic':url(image),'legend':esc((pack/'LEGEND.md').read_text(encoding='utf-8-sig')),'alternate':optional(pack/'Silhouettes.png')})
assert panels
def element(tag,body,**attrs):
    return '<'+tag+' '+' '.join(str(k)+'="'+esc(str(v))+'"' for k,v in attrs.items())+'>'+body+'</'+tag+'>'
def strip(code,scope):
    rows=[]
    for ident,label in scope:
        if code=='geo':
            path=stage/'Etude/geology'/f'{ident}.glb'
            preview=stage/'frames'/('stone01' if ident in ('G01','G02','G03') else 'stone02')/f'{ident}_near.png'
        else:
            if not (review/ident/'объём-v01.md').exists():continue
            base=ready('30-local',ident,'объём')
            path=base/f'{ident}.glb'
            preview=base/'Overview.jpg'
        rows.append(f'<figure><a href="{url(preview)}" target="_blank"><img loading="lazy" src="{url(preview)}" alt="{label}"></a><figcaption><small>{ident}</small> {label} {link("GLB",path)}</figcaption></figure>')
    return '<div class="strip">'+"".join(rows)+'</div>'
geo=strip('geo',[('G01','Фартук расщелины'),('G02','Кромка берега'),('G03','Сухая осыпь'),('G04','Насест'),('G05','Натёк'),('G06','Сталагмиты')])
camp=strip('camp',[(f'C{i+1:02}',label) for i,label in enumerate(['Ларь','Лежанка','Заграждение','Сигнализация','Место раненого','Стойка','Стол выдачи','Светильник'])])
styles=(stage/'source/gallery.css').read_text(encoding='utf-8-sig')
script=(stage/'source/gallery.js').read_text(encoding='utf-8-sig')
movie=stage/selection['pair']
cover=stage/selection['cover']
matrix=selection['matrix']
for a in ['000','090','180','270']:
    for b in [16,32]:
        for c in ['camp','studio']:
            for d in ['walk','coil','strike']:
                url(stage/f'frames/{matrix}/{c}_{b}_{a}_{d}.png')
def extras():
    return ''.join(f'<a href="{url(root/p)}" target="_blank">{esc(t)}</a>' for p,t in selection.get('extras',[]) if (root/p).is_file())
extra_frames=selection.get('stories',[])
for part in extra_frames:
    for t,p in part['frames']:url(p)
body=f'''<!doctype html>
<html lang="ru"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Отвал и озеро · Доля искателя</title><style>{styles}</style></head>
<body><nav><a href="index.html"><b>← Бестиарий</b></a><a href="#animals">Звери</a><a href="#camera">Камеры</a><a href="#plates">Атлас</a><a href="#rocks">Окружение</a><a href="#records">Исходники</a></nav>
<main id="top">
<div class="intro"><div class="kicker">Мастерская &nbsp; / &nbsp; Пробы движения &nbsp; / &nbsp; 26 декабря 2026</div>
<h1>Отвал и озеро</h1>
<p>Сохранённые пробы до укрупнения противников. Осыпник заносит клешню, Скребок ищет щель под плитой. Актуальный боевой состав вынесен в бестиарий.</p></div>
<figure class="hero"><video controls playsinline muted loop preload="none" poster="{url(cover)}" src="{url(movie)}"></video>
<figcaption><span>Четверо искателей у отвала · 7 секунд</span><span>{link("Открыть MP4",movie)} &nbsp; {link("Кадр 1920 × 1080",cover)}</span></figcaption></figure>
<section id="animals">{header('01','Полевой определитель','Ранние формы и фоновая фауна. Боевые взрослые крупнее. В актуальном бестиарии они показаны отдельно.')}
<div class="choose" id="species"></div>
<div class="entry"><div><div class="tabs" id="views"></div><div id="plate"></div><div class="caption" id="filehint"></div></div>
<article id="entry"></article></div></section>
<section id="camera">{header('02','Что видно с дороги','Сравните замах Осыпника и присед Скребка. Меняйте только один параметр, чтобы видеть разницу.')}
<div id="knobs"></div><a id="raw" target="_blank"><img loading="lazy" id="shot" alt="Двое зверей на сухой дороге"></a>
<p class="caption" id="scale"></p></section>
<section id="stories"></section>
<section id="plates">{header('03','Листы атласа','Рост искательницы со шлемом 1,75 м. Одно малое деление на первом листе соответствует четверти метра.')}
<div id="sheets" class="tabs"></div><a id="spread" target="_blank"><img loading="lazy" id="page" alt="Лист атласа"></a>
<div class="caption" id="sheetLinks"></div><details><summary>Читать легенду</summary><div id="legend"></div></details></section>
<section id="rocks">{header('04','Камень и стоянка','Низкая кромка у озера, след на осыпи и белый козырёк у насеста собраны отдельными деталями.')}
{geo}{camp}</section>
<section id="records">{header('05','Как собрана сцена','Самостоятельный художественный стенд Godot 4.8. Игровая карта и боевая логика в него не входят.')}
<div class="record"><figure><a href="{url(ready("30-local","F01","сравнение")/"Compare_A.jpg")}" target="_blank"><img loading="lazy" src="{url(ready("30-local","F01","сравнение")/"Compare_A.jpg")}" alt="Сравнение окраски панциря"></a><figcaption>Один щит в трёх вариантах окраски</figcaption></figure>
<article><h3>Две отметины на щите</h3><p>Для движения выбрали собственную сетку с раздельными суставами. Для цвета оставили средний вариант, сланец с охрой. Справа GameAsset-Tex-4B добавил лишние светлые отметины.</p><p>У Скребка в исходном GLB было по 19 ключей у каждого плеча. После стандартного импорта осталось 18. Сохранение ключей в копии стенда уменьшило провал лапы с 7,08 до 0,75 мм.</p><div class="links">{extras()}{link("Рисунки и материалы",review/"ART-I-RIGHTS.csv")}{link("Мерки",stage/"SCALE.md")}</div></article></div></section>
<footer>Устье &nbsp; / &nbsp; Мастерская «Доли искателя» <a href="#top">Наверх ↑</a></footer>
</main><script>const ANIMALS={js(fauna)},SHEETS={js(panels)},MATRIX={js(matrix)},STORIES={js(extra_frames)};{script}</script></body></html>'''
(root/'workshop.html').write_text(body,encoding='utf8')
print('Gallery',len(fauna),'species',len(panels),'plates',len(body),'characters')

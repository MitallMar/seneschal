"""Self-contained comparison of the seven generated projection sheets."""
import base64,io,json,re,sys
from pathlib import Path
from PIL import Image,ImageDraw,ImageFont
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'direct'))
from gallery import esc,img,grade
from pack import read,images,slots

run=Path('outputs/gear07a')
packet=Path('outputs/gear07a-review')
items=read(run/'items.json')
control=read(run/'control.json')
scores=read(here/'scores.json')
direct=read(packet/'direct.json')
layout=(here.parent/'direct/layout.html').read_text(encoding='utf-8').split('<h1>')[0]
page=[layout.replace('<title>Устье · Проверка четырёх видов','<title>Устье · Семь предметов'),
'''<style>
.diff{border-top:3px solid #efa869}.same{border-top:3px solid transparent}
section>div{padding-top:5px}label{cursor:pointer;color:#f1d4a3}input{accent-color:#e4a95c}
main:has(#diff:checked) .same{display:none}main:has(#diff:checked) article:not(:has(.diff)){display:none}
main:has(#diff:checked) section{grid-template-columns:repeat(auto-fit,minmax(min(100%,240px),1fr))}
main:has(#diff:checked) section>div{max-width:380px}
article>p{max-width:96ch}article>p:first-of-type{color:#ffe0a6}
.mini{display:flex;flex-wrap:wrap;gap:15px;margin:12px 0}.mini img{width:76px;height:76px}
.mini span{font-size:12px;letter-spacing:0;display:block;text-align:center}
.legend{font-size:14px;color:#b1bfba}.routes{color:#99d9c2}details p{max-width:100ch}
</style>
<h1>Семь предметов снаряжения</h1>
<p>Одна генерация Klein и четыре проекции MV-Adapter на каждый предмет. Оценки Codex записаны до чтения семи ответов DeepSeek v0.5. Виды сравниваются по заданным признакам. Решение о целом комплекте показано отдельно.</p>
<p>Щёлкните по рисунку для увеличения. В строке ниже анфасы показаны в условном размере 76 × 76 пикселей. Это проверка миниатюр, без игровой камеры.</p><div class="mini">''']
thumb=Image.new('RGB',(7*114,120),'#151c1c')
draw=ImageDraw.Draw(thumb)
font=ImageFont.truetype('C:/Windows/Fonts/segoeui.ttf',13)
names=['Кромка','Дозор','Ст. дозор','Спуск','Гл. спуск','Шлем','Лопатка']
def folder(k):return images/('gear07a_'+k)
for i,row in enumerate(items):
    p=Image.open(folder(row['id'])/'turn/View_00001_.png').convert('RGB').resize((76,76),Image.Resampling.LANCZOS)
    thumb.paste(p,(i*114+19,9))
    draw.text((i*114+57,91),names[i],anchor='ma',font=font,fill='#eee1cb')
    buf=io.BytesIO()
    p.info.clear()
    p.save(buf,'PNG')
    page.append(f'<a href="#{row["id"]}"><img alt="{esc(row["name"])}" src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}"><span>{names[i]}</span></a>')
thumb.save(run/'mini.png')
page.append('</div><div class="scroll"><table><thead><tr><th>Предмет</th><th>Codex</th><th>DeepSeek</th><th>Модель</th><th>Контроллер</th></tr></thead><tbody>')
for row in items:
    k=row['id']
    s=scores['rows'][k]
    page.append(f'<tr><td><a href="#{k}">{esc(row["name"])}</a></td><td>{s["codex"]}</td><td>{s["direct"]}</td><td>{s["action"]}</td><td>{s["route"]}</td></tr>')
page.append('''</tbody></table></div>
<p class="legend">Порядок FLBR — анфас, первый профиль, оборот, второй профиль. P — признак выполнен, X — ошибка, U — неясно. REBUILD — пересборка, RECHECK — требуется повторная проверка, ACCEPT — допуск прототипом без переноса в проект.</p>
<label><input id="diff" type="checkbox"> Показать только расхождения по видам и соответствующие концепты</label>''')
for n,row in enumerate(items,1):
    k=row['id']
    d=direct[k]['audit']
    c=control[k]
    sc=scores['rows'][k]
    title=esc(row['name'])
    page.append(f'<article id="{k}"><header><span>0{n} / 07 · Q0{row["quality"]}</span><h3>{title}</h3><a href="#top">Наверх ↑</a></header>')
    page.append(f'<p>Codex · {esc(c["note"])}</p><p>DeepSeek · {esc(d["priority"])}</p>')
    if sc['schema_errors']:
        page.append('<p class="X">У двух боковых видов отсутствует общее обоснование rotation_90.basis. Контроллер вернул RECHECK. Оценки отдельных видов читаются.</p>')
    page.append('<section><div>'+img(Image.open(folder(k)/'text/text_00001_.png'),title+' · концепт')+
                '<h4>Концепт Klein</h4><p>'+esc(row['condition'])+'</p><p>'+esc(row['read'])+'</p></div>')
    for i,slot in enumerate(slots):
        label=['Анфас','Первый профиль','Оборот','Второй профиль'][i]
        a,b=c['grade'][i],d['views'][slot]['grade']
        cls='same' if a==b else 'diff'
        page.append(f'<div class="{cls}">'+img(Image.open(folder(k)/'turn'/f'View_{i+1:05}_.png'),title+' · '+label)+
                    f'<h4>{label}</h4><p>{esc(row["criteria"][[0,1,2,1][i]])}</p>')
        for who,g,note in [('Codex',a,c['why'][i]),('DeepSeek',b,d['views'][slot]['observed'])]:
            page.append(f'<div class="verdict">{who}{grade(g)}</div><p>{esc(note)}</p>')
        page.append('<details><summary>Обоснование модели</summary>'+esc(d['views'][slot]['basis'])+'</details></div>')
    page.append('</section><details><summary>Решение по комплекту и список замечаний</summary>')
    page.append(f'<p>Совместимость по Codex — {c["compatibility"]}. По DeepSeek — {d["compatibility"]}.</p>')
    page.append(f'<p>Средняя ширина F/B — {sc["width_px"]} пикс. Средняя ширина L/R — {sc["depth_px"]} пикс. Допуск на толщину не задавался.</p>')
    for defect in d['defects']:
        page.append('<p>'+esc(defect['slot']+' · '+defect['what'])+'</p>')
    page.append('</details></article>')
page.append('<footer>Все листы исходные. Генератор повторно не запускался. Переноса в 3D или в Godot нет.</footer></main></body></html>')
html='\n'.join(page)
pics=re.findall('src="data:image/(?:jpeg|png);base64,([^"]+)"',html)
assert len(pics)==42 and html.count('class="diff"')==sum(a!=b for r in scores['rows'].values() for a,b in zip(r['codex'],r['direct']))
assert all('#'+x+'"' in html for x in control)
for j,p in enumerate(pics):
    with Image.open(io.BytesIO(base64.b64decode(p,validate=True))) as im:
        im.load()
        assert im.size==((76,76) if j<7 else (1024,1024))
(run/'review.html').write_text(html,encoding='utf-8')
print(len(pics),'pictures',html.count('class="diff"'),'differences')

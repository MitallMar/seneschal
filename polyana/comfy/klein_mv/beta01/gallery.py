"""One self-contained local review with the two paired 4-view runs, the baseline and prior selection."""
import sys,base64,re,io,json,html
from pathlib import Path
from PIL import Image
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from generate import read,root,orig,km
esc=lambda s:html.escape(str(s),quote=True)
data=read(here/'scores.json')
controls=read(root/'blind.json')
assert controls==read(here/'blind.json')
m=read(root/'mapping.json')
rows=read(orig/'items.json')
old=read(km/'gear02/scores.json')['items']
answers=read(root/'direct.json')
layout=(km/'direct/layout.html').read_text(encoding='utf8').split('<h1>')[0]
page=[layout.replace('21.12','22.12').replace('Проверка четырёх видов','Сравнение MV-Adapter'),
'''<style>
section{grid-template-columns:repeat(4,1fr);margin:10px 0 16px}
section>div:first-child{max-width:none;grid-column:auto}
.row{border-top:1px solid #46534d;padding:8px 0}.row h4{margin:0}.row p,article>p{max-width:100ch}
main:not(:has(#control:checked)) .base4,main:not(:has(#prior:checked)) .pick{display:none}
main:has(#sides:checked) .fb{display:none}
main:has(#sides:checked) section{grid-template-columns:1fr 1fr}
input{accent-color:#deb77d}label{cursor:pointer;color:#f3cc94}nav{margin:18px 0}
.beta4 h4{color:#8edfc7}.same{color:#b4c7c1}.diff{color:#f5bd7f}
@media(max-width:840px){section{grid-template-columns:1fr 1fr}}
@media(max-width:470px){section{grid-template-columns:1fr}}
</style><h1>Семь предметов · MV-Adapter Beta</h1>
<p>Во всех трёх прямых прогонах одинаковые рисунки Klein, промпты, зерно 42 и 30 шагов. Сравнение по одному признаку на ракурс. Нажмите на рисунок, чтобы увеличить.</p>
<div class="scroll"><table><thead><tr><th>Источник и проверяющий</th><th>Анфас</th><th>Профиль 1</th><th>Оборот</th><th>Профиль 2</th><th>Всего P</th></tr></thead><tbody>''']
names={'beta4':'Beta · 4 вида','base6':'Обычная · 6 → 4','base4':'Обычная · 4 вида','pick':'Отбор после трёх попыток','direct':'Beta · DeepSeek v0.5','direct6':'Обычная 6 → 4 · DeepSeek v0.5'}
for k,title in names.items():
    vals=data['passed'][k]
    page.append('<tr><td>'+title+'</td>'+''.join(f'<td>{x}/7</td>' for x in vals)+f'<td>{sum(vals)}/28</td></tr>')
page.append('''</tbody></table></div><p>Первые четыре строки — оценки Codex. Подсчёт P не доказывает совместимость полного комплекта. В прошлом отборе разрешались новые анфасы и три попытки, поэтому строка показана только как ориентир.</p>
<nav><label><input id="control" type="checkbox" checked> Контроль на 4 камерах</label>
<label><input id="prior" type="checkbox"> Прошлый отбор</label>
<label><input id="sides" type="checkbox"> Только профили</label></nav>
<p>P — признак виден, X — ошибка, U — неясно. Для Beta указаны две оценки в порядке Codex / DeepSeek. В других рядах — Codex.</p><nav>''')
for o in rows:page.append(f'<a href="#{o["id"]}">{esc(o["name"])}</a>')
page.append('</nav>')
for i,o in enumerate(rows,1):
    k=o['id']
    s=data['rows'][k]
    chosen=old[k]['codex']
    ds=json.loads(answers[i-1]['answer'])
    c=controls[k]
    best=m[k] if c['prefer']=='A' else ('base4' if m[k]=='beta4' else 'beta4')
    page.append(f'<article id="{k}"><header><span>0{i} / 07</span><h3>{esc(o["name"])}</h3><a href="#top">Наверх ↑</a></header>')
    page.append('<p>Из двух новых вариантов визуально предпочтительнее <b>'+names[best]+'</b>. Решение модели по Beta — '+esc(s['action'])+', контроллера — '+esc(s['route'])+'.</p>')
    page.append('<details><summary>Критерии художника</summary>'+''.join('<p>'+esc(v)+'</p>' for v in o['criteria'])+'</details>')
    for arm,folder in [('base6',Path(f'outputs/gear07a-review/case{i}')),('base4',root/'base4'/f'case{i}'),
                       ('beta4',root/'beta4'/f'case{i}'),('pick',Path(f'outputs/gear07b/case{i}/v{chosen}'))]:
        label=names[arm]
        if arm=='pick':label+=' · v'+str(chosen)
        page.append(f'<div class="row {arm}"><h4>{label}</h4><section>')
        with Image.open(folder/'views.png') as im:
            for j,slot in enumerate('FLBR'):
                x,y=1024*(j%2),1024*(j//2)
                tile=im.crop((x,y,x+1024,y+1024)).convert('RGB')
                tile.info.clear()
                buf=io.BytesIO()
                tile.save(buf,'JPEG',quality=94,subsampling=0)
                url=base64.b64encode(buf.getvalue()).decode('ascii')
                direction=['Анфас','Первый профиль','Оборот','Второй профиль'][j]
                desc=esc(o['name']+' · '+label+' · '+direction)
                cls='fb' if slot in 'FB' else 'side'
                grade=s[arm][j]
                diff='same'
                if arm=='beta4':
                    if grade!=s['direct'][j]:diff='diff'
                    grade+=' / '+s['direct'][j]
                page.append(f'<div class="{cls}"><button aria-label="{desc}"><img loading="lazy" alt="{desc}" src="data:image/jpeg;base64,{url}"></button><div class="verdict {diff}">{direction} <b>{grade}</b></div>')
                if arm=='beta4':
                    page.append('<details><summary>DeepSeek</summary>'+esc(ds['views'][slot]['observed'])+' '+esc(ds['views'][slot]['basis'])+'</details>')
                page.append('</div>')
        page.append('</section>')
        if arm in ('base4','beta4'):
            page.append('<p>Codex · '+esc(c['notes'][0 if arm==m[k] else 1])+'</p>')
        if arm=='beta4':
            page.append('<p>DeepSeek · '+esc(ds['priority'])+'</p>')
            page.append('<details><summary>Замечания модели и формат</summary>')
            for defect in ds['defects']:page.append('<p>'+esc(defect['slot']+' · '+defect['what'])+'</p>')
            for err in s['errors']:page.append('<p>'+esc(err)+'</p>')
            page.append('</details>')
        page.append('</div>')
    page.append('</article>')
page.append('<footer>Оценки A и B зафиксированы до раскрытия версий и чтения ответов. Один запуск на сочетание предмета и настроек. Сетка и вид в Godot не проверялись.</footer></main></body></html>')
result='\n'.join(page)
pics=re.findall('src="data:image/jpeg;base64,([^"]+)"',result)
assert len(pics)==112 and result.count('<article')==7
for raw in pics:
    with Image.open(io.BytesIO(base64.b64decode(raw,validate=True))) as im:
        im.load()
        assert im.size==(1024,1024)
(root/'review.html').write_text(result,encoding='utf8')
print(len(pics),'images verified')

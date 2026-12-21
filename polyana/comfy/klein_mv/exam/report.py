"""Readable, self-contained view report; embedded reduced copies of the real views."""
from pathlib import Path
import base64,io,sys,html,json,os
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parent))
from gate import read
from evaluate import score,views

work,run=map(Path,sys.argv[1:])
control=read(run/'control.json')
specs=read(work/'spec.json')
cases=read(run/"items.json")
stages=["grade"]+(["recheck"] if (run/"recheck.json").exists() else [])
results={s:read(run/(s+".json")) for s in stages}
esc=html.escape
names={"grade":"Первая оценка","recheck":"После уточнения"}
labels={"P":"Принят","X":"Ошибка","U":"Неясно"}
actions=dict(ACCEPT="Принять",REBUILD="Пересобрать",RECHECK="Уточнить",FIX_LOCAL="Локальная правка",CAMERAS="Запросить ракурс",STOP_HUMAN="Передать человеку")
def mark(v):return '<span class="'+v+'">'+labels[v]+'</span>'
def image(path):
    with Image.open(path) as im:
        im.thumbnail((680,680), Image.Resampling.LANCZOS)
        buf=io.BytesIO()
        im.convert("RGB").save(buf,"JPEG",quality=95,subsampling=0)
        return '<img src="data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()+'">'
page=['''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Устье · Слепая проверка снаряжения</title>
<style>body{background:#161c20;color:#ede8df;margin:0 auto;padding:24px;max-width:1480px;font:16px/1.5 "Segoe UI",sans-serif}h1,h2,h3,b,summary{color:#eccfa2}h1,h2{font:normal 2.2em Georgia}a{color:#9edbda;margin-right:22px}section{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}article{border-top:1px solid #53656a;margin-top:32px}figure{background:#242d32;margin:0;padding:14px;min-width:0}img{width:100%;display:block}summary{cursor:pointer}details{margin:.8em 0;overflow-wrap:anywhere}span{font-weight:bold;float:right}.P{color:#94dbb6}.X{color:#ffa092}.U{color:#ffdc91}small{color:#afbdc1} @media(max-width:1000px){section{grid-template-columns:repeat(2,1fr)}} @media(max-width:570px){section{grid-template-columns:1fr}}</style>
<h1>Устье · Слепая проверка снаряжения</h1>
<p>Контроль Codex по изображениям. DeepSeek составил требования заранее, затем получил независимые описания Molmo3. Вердикты рассчитаны контроллером 0.2.0. Отсутствие сведений учитывается отдельно. Оценка относится к заявленному признаку ракурса.</p>''']
for stage in stages:
    r=score(run,stage)
    page.append(f'<p><b>{names[stage]}</b> · Обнаружено {r["XX"]}/10 · Пропущено с допуском {r["XP"]} · Ложных тревог {r["PX"]}/10 · Без решения {r["PU"]+r["XU"]}/20</p>')
for obj in cases:page.append(f'<a href="#{obj["id"]}">{esc(obj["name"])}</a>')
for obj in cases:
    k=obj['id']
    folder=Path(os.environ["LOCALAPPDATA"])/'Comfy-Desktop/ComfyUI-Shared/output/Seneschal'/(run.name+'_'+k)/'turn'
    page.append('<article id="'+k+'"><h2>'+esc(obj['name'])+'</h2><p>'+esc(obj["source"])+'</p>')
    page.append('<details><summary>Задание художника</summary><p>'+esc(obj["prompt"])+'</p><p>'+esc(obj["mv"])+'</p></details><section>')
    for i,v in enumerate(views):
        p=folder/f"View_{i+1:05}_.png"
        page.append('<figure>'+image(p)+'<h3>'+['Анфас','Первый профиль','Оборот','Второй профиль'][i]+'</h3>')
        page.append('<p>'+esc(obj['criteria'][[0,1,2,1][i]])+'</p>')
        page.append('<p>Codex '+mark(control[k]["grade"][i])+'</p>')
        for stage in stages:
            row=results[stage][k]
            page.append('<p>'+names[stage]+mark(row["decision"]["verdicts"][v])+'</p>')
        page.append('<p>'+esc(control[k]["why"][i])+'</p>')
        for stage in stages:
            rec=results[stage][k]["input"]["views"][v]
            if stage!="grade" and rec==results["grade"][k]["input"]["views"][v]:continue
            page.append('<details><summary>'+names[stage]+' · основание</summary><p>'+esc(rec["text"])+'</p>')
            for claim in rec["claims"]:page.append('<small>Цитата</small><p>'+esc(claim["quote"])+'</p>')
            page.append('</details>')
        page.append('</figure>')
    page.append('</section>')
    for stage in stages:
        decision=results[stage][k]["decision"]
        page.append('<p>'+names[stage]+' · <b>'+actions[decision['action']]+'</b></p>')
        if decision.get('prompt_klein'):page.append('<details><summary>Предложение Klein</summary>'+esc(decision['prompt_klein'])+'</details>')
    page.append('</article>')
(run/'review.html').write_text(''.join(page)+'</html>',encoding='utf-8')

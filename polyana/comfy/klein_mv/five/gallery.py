"""Local-only review, no absolute paths or prompts rendered as HTML markup."""
from pathlib import Path
import sys,json,html,os
from urllib.parse import quote
sys.path.insert(0,str(Path(__file__).resolve().parent))
from batch import items,out
run=Path(sys.argv[1]).resolve()
def data(p):return json.loads(p.read_text(encoding="utf-8-sig"))
def esc(v):return html.escape(str(v),quote=True)
def url(p):return quote(os.path.relpath(p,run).replace('\\','/'),safe='/')
def pic(p,caption):
    return f'<figure><a href="{url(p)}"><img src="{url(p)}" loading="lazy" alt="{esc(caption)}"></a><figcaption>{esc(caption)}</figcaption></figure>'
def details(title,body):return '<details><summary>'+esc(title)+'</summary>'+body+'</details>'
def block(a):return '<p>'+esc(a)+'</p>'
base=data(run/'control.json')
reviews={r["id"]:r for r in data(run/'descriptions-review.json')}
choice=data(run/'selection.json')
notes=data(run/'notes.json')
page=['''<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Устье · Пять предметов</title><style>
body{font:17px/1.53 "Segoe UI",sans-serif;background:#191e20;color:#ebe5da;max-width:1340px;margin:auto;padding:2vw}h1,h2{font:normal 2.2em Georgia;color:#f2d49d}h1{font-size:3em}h2{margin-bottom:8px}article{border-top:1px solid #736247;margin-top:2em;padding-top:8px}
a,summary,b{color:#eac18a}a{margin-right:1em}figure a{margin:0}summary{cursor:pointer;padding:.45em 0}figure{margin:0}img{width:100%;display:block;background:#101315}figcaption{font-size:.9em;color:#d4cbba;padding:.42em 0}section{display:grid;grid-template-columns:repeat(5,1fr);gap:10px;margin:12px 0}details{background:#242b2e;padding:4px 14px;margin:8px 0;border-radius:4px}small{color:#b4c0bd}
@media(max-width:850px){section{grid-template-columns:repeat(2,1fr)}h1{font-size:2em}}
</style><h1>Устье · Пять предметов</h1><p>Клик по картинке открывает оригинал. Верхний ряд показывает рисунок и исходные виды MV до правок. Нижний ряд — снимки фактического GLB в Godot. Оценки в порядке анфас, первый профиль, оборот, второй профиль. P — принят, X — ошибка, ? — недостаточно данных.</p>''']
for o,d in items(run):page.append(f'<a href="#{o["id"]}">{esc(o["name"])}</a>')
for o,d in items(run):
    key=o["id"]
    f=out/d.name
    q=data(d/"qa.json")
    r=reviews[key]
    page += [f'<article id="{key}"><h2>{esc(o["name"])}</h2>',block(notes[key]),'<section>',pic(f/"text/text_00001_.png","Klein 4B")]
    for j,c in enumerate(["Анфас","Профиль 1","Оборот","Профиль 2"],1):
        page.append(pic(f/"turn"/f"View_{j:05}_.png",c))
    page+=['</section><section>']
    for tag,c in [('front','3D · спереди'),('side','Профиль 1'),('back','Оборот'),('other','Профиль 2'),('game','Игровой ракурс')]:
        page.append(pic(d/"shots"/f"item_{tag}.png",c))
    page+=['</section>',f'<a href="{url(f/"mesh/PBR_00001.glb")}">GLB</a><a href="{url(f/"mesh/PBR_00001.blend")}">Blender</a><a href="{url(f/choice[key]/"Sheet_00001_.png")}">Лист для Pixal3D</a><small>{q["triangles"]:,} треугольников · {q["boundary_edges"]} открытых рёбер · {q["edges_over_two"]} рёбер с 3+ гранями</small>']
    page.append(details("Форма и дополнительные ракурсы",'<section>'+''.join(pic(d/"shots"/f"item_{k}.png",k) for k in ('angle','rear','above','below','clay'))+'</section>'))
    page.append(details("Художник · задание и критерии",block(o["source"])+block(o["prompt"])+block(o["mv"])+''.join(block(c) for c in o['criteria'])))
    evidence=block("Codex · "+base[key][0]+" · "+base[key][1])+block("DeepSeek · "+r["grade"]+" · "+r["why"])+block(r["prompt"])
    for variant in ["fix","alt"]:
        if (d/variant/"checked.json").exists():
            evidence+=pic(f/variant/"Sheet_00001_.png","Проба "+variant+(" · выбрана" if choice[key]==variant else " · отклонена"))
    page.append(details("Сверка оценок и правка · "+base[key][0]+" / "+r["grade"],evidence))
    j=list(base).index(key)+1
    page.append(details("Molmo3 · независимые описания",''.join(block(k+" · "+data(run/"molmo"/f"{j}_{i}.json")["answer"]) for i,k in enumerate("FLBR"))))
    page.append('</article>')
(run/'review.html').write_text(''.join(page)+'</html>',encoding='utf-8')

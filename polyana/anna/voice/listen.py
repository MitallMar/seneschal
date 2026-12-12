"""Generate a local, offline listening sheet beside the sample WAVs."""
from html import escape
import json
from pathlib import Path
from workflows import speech,root

items=json.loads((root/"tests/quality.json").read_text(encoding="utf-8"))
names=[("reference","Образец","Синтетический голос, другая реплика"),
       ("02","По тексту","VoxCPM2 с образцом"),
       ("source","Дубль","Синтетическая актёрская проба"),
       ("03","Seed-VC","Перенос интонации · автоматическая высота"),
       ("04","Seed-VC V2","Перенос тембра · стиль выключен"),
       ("03_16k","Seed-VC","Вход 16 кГц · моно"),
       ("04_16k","Seed-VC V2","Вход 16 кГц · моно"),
       ("style","Seed-VC V2","Перенос стиля включён")]
page="""<!doctype html><html lang="ru"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>Анна · Пробы голоса</title>
<style>
*{box-sizing:border-box}body{background:#121417;color:#f5f0e5;font:16px/1.45 'Segoe UI',sans-serif;
margin:0 auto;width:min(940px,94%);padding:46px 8px}header{color:#ebc08a;letter-spacing:3px;font-size:12px}
h1{font:normal clamp(38px,6vw,60px) Georgia;margin:14px 0}p{color:#b4bdc5;margin:6px 0 20px}
h2{font-size:17px;font-weight:600;color:#edc99b;margin:32px 0 12px}
article{border-top:1px solid #393f43;display:grid;align-items:center;gap:12px;
grid-template-columns:1fr minmax(240px,39%) 155px;padding:14px 0}
a{color:#fff3dc;text-decoration:none;font-weight:600;font-size:18px}a:hover{text-decoration:underline}
small{display:block;color:#aab8bf;font-size:14px}audio{width:100%;height:40px;color-scheme:dark}
aside{text-align:right;font-variant-numeric:tabular-nums}footer{margin-top:32px;color:#acb7bd;font-size:14px}
@media(max-width:720px){article{grid-template-columns:1fr auto}audio{grid-row:2;grid-column:span 2}}
</style><header>АННА &nbsp; / &nbsp; C1 &nbsp; · &nbsp; RU</header>
<h1>Пробы голоса</h1><p>«"""+speech+"""»</p>"""
sections={"reference":"01 &nbsp; Создание голоса","source":"02 &nbsp; Одна и та же актёрская проба",
          "03_16k":"03 &nbsp; Та же проба после пересчёта до 16 кГц","style":"04 &nbsp; Изменение манеры речи"}
for key,title,note in names:
    if key not in items:
        continue
    if key in sections:
        page+="<h2>"+sections[key]+"</h2>"
    v=items[key]
    rate=f"{v['sr']/1000:g}".replace(".",",")
    dur=str(v["seconds"]).replace(".",",")
    page+=f"""<article><div><a href="samples/{key}.wav">{escape(title)} ↗</a>
    <small>{escape(note)}</small></div><audio controls preload="metadata" src="samples/{key}.wav"></audio>
    <aside>{dur} с · {rate} кГц<small>Медиана F0 &nbsp; {v['median_F0']} Гц</small></aside></article>"""
page+="""<footer>Все пробы синтетические. Микрофон не использовался. Громкость исходных файлов сохранена.
Названия открывают WAV. При запуске следующей записи предыдущая останавливается.</footer>
<script>const players=document.querySelectorAll('audio');for(const p of players)p.onplay=()=>{
for(const q of players)if(q!==p)q.pause()}</script></html>"""
(root/"Listen.html").write_text(page,encoding="utf-8")

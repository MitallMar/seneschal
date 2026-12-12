from pathlib import Path
import json,html
root=Path('Anna01/listen')
result=json.loads((root/'report.json').read_text(encoding='utf8'))
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Анна C1 · Проба RVC</title>
<style>*{box-sizing:border-box}body{margin:auto;max-width:960px;padding:36px 22px 65px;background:#12181b;color:#f5f2e9;font:16px/1.5 'Segoe UI',sans-serif}header,h2{color:#efc48d}header{font-size:12px;letter-spacing:3px}h1{font:normal clamp(36px,6vw,52px) Georgia;margin:12px 0}h2{font-size:18px;margin:26px 0 8px}article{display:grid;grid-template-columns:1fr minmax(240px,38%) 110px;gap:14px;align-items:center;padding:11px 0;border-top:1px solid #354043}small,p,details{color:#b3c2c5}small{display:block}a{color:inherit;text-decoration:none;font-weight:600}a:hover{text-decoration:underline}audio{width:100%;height:38px;color-scheme:dark}aside{text-align:right;font-variant-numeric:tabular-nums}summary{cursor:pointer}details{font-size:13px}article:has(audio.play){background:#213638} @media(max-width:680px){article{grid-template-columns:1fr auto}audio{grid-row:2;grid-column:span 2}}</style>
<header>АННА C1 &nbsp; / &nbsp; ЛАБОРАТОРИЯ ГОЛОСА &nbsp; / &nbsp; 01</header><h1>Пробы RVC</h1>
<p>«Подожди… Ты правда веришь, что я всё забыла? Посмотри на меня. Я помню».</p>
<p>Сравнивайте внутри каждой группы. Обратите внимание на паузы, «забыла» и последнюю фразу. Громкость исходная. Название открывает WAV.</p>"""
for group,items in [
('01 · Тембр',[('ref','Речь из контрольной выборки','Другая фраза, вне обучения')]),
('02 · Текст и голосовой образец',[('vox','VoxCPM2','Прямой синтез по образцу'),('vox5','VoxCPM2 → RVC','5 эпох'),('vox10','VoxCPM2 → RVC','10 эпох')]),
('03 · Одинаковое исполнение',[('source','Исходный дубль','Синтетическая реплика VoxCPM2'),('seed','Seed-VC 44','Автоматическая высота'),('source5','Дубль → RVC','5 эпох'),('source10','Дубль → RVC','10 эпох')])]:
 page+=f'<h2>{group}</h2>'
 for key,title,note in items:
  d=result[key]
  page+=f"""<article><div><a href="{key}.wav">{title} ↗</a><small>{note}</small><details><summary>Распознавание</summary>{html.escape(d['asr'])}</details></div><audio controls preload="metadata" src="{key}.wav"></audio><aside>{d['seconds']:.3f} с<small>{d['sr']/1000:g} кГц</small></aside></article>"""
page+="""<p>Пилотная модель Anna01 · HiFi-GAN 40 кГц · ContentVec · RMVPE · индекс 0,30 · без сдвига высоты. Выбор тембра и манеры открыт. Распознавание Whisper может ошибаться.</p><script>const ps=document.querySelectorAll('audio');for(const p of ps){p.onplay=()=>{for(const q of ps)if(q!==p)q.pause();p.classList.add('play')};p.onpause=()=>p.classList.remove('play')}</script></html>"""
(root/'Listen.html').write_text(page,encoding='utf8')

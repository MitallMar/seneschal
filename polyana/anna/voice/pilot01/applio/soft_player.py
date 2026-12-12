from soft_stats import *
from pathlib import Path
import subprocess,re
m=json.loads((d/'stats.json').read_text())
items=[('live','Живая речь','Стрим после отделения музыки'),('before','1 · Выбранный тембр','Контроль из предыдущей пробы'),('both','1А · Мягче','Плавнее начало и окончания, больше высоких частот'),('breath','1Б · С дыханием','Версия 1А и три фрагмента дыхания из записи'),('edges','Только динамика','Изменена громкость на границах фраз'),('air','Только спектр','Избирательно усилены верхние частоты'),('vox','VoxCPM2','Прямой синтез перед RVC')]
clips=[];cards=[]
for j,(k,title,note) in enumerate(items):
 y,s=sf.read(d/(k+'.wav'))
 assert s==sr and abs(y).max()<.95
 stop=(3.32 if k=='live' else 4.49)+m[k]['offset']
 start={'live':9.92,'vox':10.395}.get(k,10.395)+m[k]['offset']
 if j<4:
  z=y[:round(stop*s)].copy()
  z[-480:]*=np.linspace(1,0,480)
  clips.extend([z,np.zeros(18000)])
 cards.append(f"""<article><button data-name="{k}" data-last="{start}" data-first="{stop}">{title}</button><small>{note}</small><a href="{k}.wav">WAV ↗</a></article>""")
sf.write(d/'First.wav',np.concatenate(clips[:-1]),s,subtype='PCM_24')
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Анна · Мягкость речи</title>
<style>*{box-sizing:border-box}body{max-width:900px;margin:auto;padding:36px 20px 60px;background:#11171c;color:#f5f2ea;font:16px/1.5 'Segoe UI',sans-serif}header,a,b{color:#99e3d2}header{font-size:12px;letter-spacing:3px}h1{font:normal clamp(31px,5vw,47px) Georgia;margin:9px 0}p,small{color:#becdd2}button{cursor:pointer;background:#23343a;border:1px solid #495d65;color:#f5f2ea;padding:9px 12px;border-radius:8px;font:inherit}button.on,button:hover{background:#a5e3d3;color:#132020}section{background:#182229;border:1px solid #38484f;padding:14px;border-radius:15px;position:sticky;top:0}audio{width:100%;height:38px;color-scheme:dark;margin-top:12px}article{display:grid;grid-template-columns:230px 1fr 70px;gap:14px;align-items:center;padding:12px 0;border-bottom:1px solid #37454b}article button{text-align:left}summary{cursor:pointer;color:#a6e3d3}details{margin:18px 0} @media(max-width:700px){article{grid-template-columns:1fr 65px;gap:6px}article small{grid-column:1/-1;grid-row:2}body{font-size:14px;padding:15px 9px}button{padding:7px}}</style>
<header>АННА C1 &nbsp; / &nbsp; ПРОБА 05</header><h1>Мягкость речи</h1>
<p>Сравните «А я покупала» и окончание слова «рублей». Сначала выберите часть рассказа, затем версию. <a href="First.wav">Четыре начала подряд ↗</a></p>
<section><div id="parts"><button>Весь рассказ</button> <button>Начало</button> <button>Финал</button> &nbsp;<label><input id="loop" type="checkbox"> Повтор</label></div>
<audio id="sound" controls preload="metadata" src="both.wav"></audio><b id="title">1А · Мягче</b></section>
MAIN
<details><summary>Послушать изменения по отдельности</summary>EXTRA</details>
<p>Вариант 1А сохраняет высоту и длительность версии 1. Вариант 1Б содержит живое дыхание, поэтому начинается раньше и заканчивается позже. Уровни выровнены по среднеквадратичному значению.</p>
<small><a href="../register/Listen.html">Высота и окраска ↗</a> &nbsp; <a href="../story/actual.wav">Живая запись с начальным вдохом ↗</a></small>
<script>const a=document.getElementById('sound'),parts=[...document.querySelectorAll('#parts button')],list=[...document.querySelectorAll('button[data-name]')],loop=document.getElementById('loop');let active=list[2],mode=0;
function play(){if(a.readyState<1){a.onloadedmetadata=play;return}a.onloadedmetadata=null;a.currentTime=mode===2?Number(active.dataset.last):0;a.play().catch(()=>{})}
function change(b){active=b;list.forEach(x=>x.classList.toggle('on',x===b));document.getElementById('title').textContent=b.textContent;a.src=b.dataset.name+'.wav';play()}
active.classList.add('on');parts[0].classList.add('on');list.forEach(b=>b.onclick=()=>change(b));parts.forEach((b,i)=>b.onclick=()=>{mode=i;parts.forEach(x=>x.classList.toggle('on',x===b));play()});
function tick(){if(!a.paused&&mode===1&&a.currentTime>=Number(active.dataset.first)){a.pause();a.currentTime=0;if(loop.checked)play()}requestAnimationFrame(tick)}tick();a.onended=()=>{if(loop.checked)play()};
</script></html>""".replace('MAIN',''.join(cards[:4])).replace('EXTRA',''.join(cards[4:]))
(d/'Listen.html').write_text(page,encoding='utf8')
for ref in re.findall(r'(?:src|href)="([^"]+)"',page):assert (d/ref).is_file()
subprocess.run(['node','--check','-'],input=page.split('<script>')[1].split('</script>')[0].encode(),check=True)
print(sf.info(d/'First.wav').duration)

from pathlib import Path
import numpy as np,soundfile as sf,json,re,subprocess
from scipy.signal import resample_poly
d=Path('Anna01/register')
m=json.loads((d/'metrics.json').read_text())
names={'live':'Живая речь','B':'Б · прежний вариант','T':'1 · Темнее','L':'2 · Ниже','LT':'3 · Ниже и темнее','D':'4 · Самый низкий'}
notes=['Без музыки и вводного вдоха','Контрольный синтез','Сдвиг спектральной огибающей','−1,5 полутона в разговоре','−1,5 полутона и сдвиг огибающей','−2,5 полутона в разговоре']
parts=[];cards=[]
for j,(k,title) in enumerate(names.items()):
 p=d/(k+'.wav') if k!='live' else d.parent/'story/spoken.wav'
 y,s=sf.read(p);y=resample_poly(y,48000,s);y*=.075/np.std(y)
 assert abs(y).max()<.96 and np.isfinite(y).all()
 sf.write(d/('play_'+k+'.wav'),y,48000,subtype='PCM_24')
 if j<5:
  z=y[:int(48000*(3.32 if k=='live' else 4.49))].copy()
  z[-480:]*=np.linspace(1,0,480)
  parts+=[z,np.zeros(18000)]
 cards.append(f"""<article><button data-key="{k}">{title}</button><small>{notes[j]}</small><span>{round(m[k]['body'])} Гц</span><span>{round(m[k]['end'])} Гц</span><a href="play_{k}.wav">WAV</a></article>""")
sf.write(d/'First.wav',np.concatenate(parts[:-1]),48000,subtype='PCM_24')
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Анна · Высота и окраска</title>
<style>*{box-sizing:border-box}body{max-width:970px;margin:auto;padding:32px 20px 60px;background:#11171c;color:#f5f2ea;font:16px/1.5 'Segoe UI',sans-serif}header,a,b{color:#99e3d2}header{font-size:12px;letter-spacing:3px}h1{font:normal clamp(31px,5vw,47px) Georgia;margin:9px 0}p,small{color:#b9c9ce}span{color:#ffcb90;font-variant-numeric:tabular-nums}button{cursor:pointer;background:#23343a;border:1px solid #495d65;color:#f5f2ea;padding:9px 10px;border-radius:8px;font:inherit}button.on,button:hover{background:#a5e3d3;color:#132020}section{background:#182229;border:1px solid #38484f;padding:14px;border-radius:15px;position:sticky;top:0}audio{width:100%;height:38px;color-scheme:dark;margin-top:12px}article{display:grid;grid-template-columns:208px 1fr 85px 85px 52px;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #37454b}article button{text-align:left}summary{cursor:pointer;color:#a6e3d3}details{margin:18px 0} @media(max-width:740px){article{grid-template-columns:1fr 54px 54px 37px;gap:6px}article small{grid-column:1/-1;grid-row:2}body{font-size:14px;padding:15px 9px}button{padding:7px}}</style>
<header>АННА C1 &nbsp; / &nbsp; ПРОБА 04</header><h1>Высота и окраска голоса</h1>
<p>Начните с живой речи, затем сравните Б и 1 на словах «шоколадку в детстве». Выберите часть рассказа и нажимайте на версии. <a href="First.wav">Пять начал подряд ↗</a></p>
<section><div id="parts"><button class="on">Первая фраза</button> <button>Весь рассказ</button> <button>Финал</button> &nbsp;<label><input id="repeat" type="checkbox"> Повтор</label></div>
<audio id="sound" controls preload="auto" src="play_live.wav"></audio><b id="title">Живая речь</b></section>
<article><b>Вариант</b><small>Что меняется</small><span>Начало</span><span>Финал</span><i></i></article>CARDS
<p>Начало — медиана высоты первых двух предложений. Финал — последние 1,1 секунды. Во всех синтетических версиях сохранён подъём на «двенадцать». Громкость выровнена по среднеквадратичному уровню.</p>
<details><summary>Как сравнивать</summary><p>Б и 1 отделяют влияние окраски. Б, 2 и 4 показывают разницу в высоте. Вариант 3 сочетает обе правки. Сравнение с живой записью приблизительное, ритм исполнения отличается. В версии 1 спектральная огибающая в области гласных сдвинута вниз примерно на 6 %. Это проба обработки, без нового обучения.</p></details>
<a href="../intonation/Listen.html">Предыдущая проба ↗</a>
<script>
const a=document.getElementById('sound'),parts=[...document.querySelectorAll('#parts button')],list=[...document.querySelectorAll('button[data-key]')],loop=document.getElementById('repeat');let current=list[0],mode=0;
function start(){if(a.readyState<1){a.onloadedmetadata=start;return}a.onloadedmetadata=null;a.currentTime=mode===2?(current===list[0]?9.92:10.395):0;a.play().catch(()=>{})}
function change(b){current=b;list.forEach(x=>x.classList.toggle('on',x===b));document.getElementById('title').textContent=b.textContent;a.src='play_'+b.dataset.key+'.wav';start()}
list[0].classList.add('on');list.forEach(b=>b.onclick=()=>change(b));parts.forEach((b,i)=>b.onclick=()=>{mode=i;parts.forEach(x=>x.classList.toggle('on',x===b));start()});
function tick(){if(!a.paused&&mode===0&&a.currentTime>=(current===list[0]?3.32:4.49)){a.pause();a.currentTime=0;if(loop.checked)start()}requestAnimationFrame(tick)}tick();a.onended=()=>{if(loop.checked)start()};
</script></html>""".replace('CARDS',''.join(cards))
(d/'Listen.html').write_text(page,encoding='utf8')
for ref in re.findall(r'(?:src|href)="([^"]+)"',page):assert (d/ref).is_file()
subprocess.run(['node','--check','-'],input=page.split('<script>')[1].split('</script>')[0].encode(),check=True)
print(sf.info(d/'First.wav').duration)

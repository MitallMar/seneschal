from pathlib import Path
import numpy as np,soundfile as sf,json,subprocess,re
from scipy.signal import resample_poly
d=Path('Anna01/intonation');s=d.parent/'story'
stats=json.loads((d/'comparison.json').read_text())
stats.update({k:v for k,v in json.loads((s/'comparison.json').read_text()).items() if k in ['actual','result','rvc5']})
keys={'actual':'Живая речь','rvc5':'Прошлая проба','balanced':'А · Умеренно','strong':'Б · Выразительно','result':'VoxCPM2','baseline':'Контроль RVC','smooth':'Сглаживание','mid':'68 %','full':'96 %','lowindex':'Индекс 0,08','noindex':'Без индекса'}
labels=['Без музыки, с начальным вдохом','Из опыта 02, пять эпох','Перенос 68 %, короче пауза','Перенос 96 %, короче пауза','Прямой синтез','Повтор с фиксированным seed','Только сглаживание высоты','Перенос без обработки звука','Перенос без обработки звука','Перенос 68 %, меньше индекса','Перенос 68 %, индекс выключен']
cards=[];parts=[];plots={}
for j,(k,title) in enumerate(keys.items()):
 folder=s if k in ['actual','result','rvc5'] else d
 p=folder/(k+'.wav')
 y,sr=sf.read(p);y=resample_poly(y,48000,sr)
 assert np.isfinite(y).all()
 if k=='actual':y=y[46080:]
 y=y*min(.075/np.sqrt(np.mean(y*y)),.88/abs(y).max())
 sf.write(d/('play_'+k+'.wav'),y,48000,subtype='PCM_24')
 if j<4:
  part=(y[round(9.92*48000):round(12.855*48000)] if k=="actual" else y[round(10.395*48000):]).copy();part[:480]*=np.linspace(0,1,480);part[-480:]*=np.linspace(1,0,480)
  parts.extend([part,np.zeros(19200)])
 f=np.load(folder/(k+'.npy'))
 plots[k]=''.join(('M' if i==0 or not np.isfinite(f[i-1]) or abs(f[i-1]-v)>75 else 'L')+f'{i*880/len(f):.1f} {200-v*.34:.1f}' for i,v in enumerate(f) if np.isfinite(v) and 110<v<545)
 a=stats[k]
 link=('../story/' if folder==s else '')+k+'.wav'
 cards.append(f"""<article><button data-key="{k}">{title}</button><div>{labels[j]}</div><span>{a['end'][0]} Гц</span><a href="{link}">WAV ↗</a></article>""")
sf.write(d/'Finals.wav',np.concatenate(parts[:-1]),48000,subtype='PCM_24')
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Анна · Подъём голоса</title>
<style>*{box-sizing:border-box}body{max-width:920px;margin:auto;padding:28px 20px 55px;background:#11171c;color:#f5f2ea;font:16px/1.5 'Segoe UI',sans-serif}header,a,b{color:#99e3d2}header{font-size:12px;letter-spacing:3px}h1{font:normal clamp(31px,5vw,47px) Georgia;margin:9px 0}p,small,article div{color:#b9c9ce}em,span{color:#ffcb90;font-style:normal}button{cursor:pointer;background:#23343a;border:1px solid #495d65;color:#f5f2ea;padding:9px 12px;border-radius:8px;font:inherit}button.on,button:hover{background:#a5e3d3;color:#132020}section{background:#182229;border:1px solid #38484f;padding:14px;border-radius:15px}audio{width:100%;height:38px;color-scheme:dark;margin:11px 0}article{display:grid;grid-template-columns:210px 1fr 85px 70px;gap:12px;align-items:center;padding:10px 0;border-bottom:1px solid #37454b}svg{display:block;width:100%;background:#10181d;margin-top:12px}summary{cursor:pointer;color:#a6e3d3}details{margin:18px 0} @media(max-width:680px){article{grid-template-columns:1fr 65px 62px;gap:7px}article div{grid-column:1/-1;grid-row:2}body{font-size:14px;padding:15px 10px}}</style>
<header>АННА C1 &nbsp; / &nbsp; ПРОБА 03</header><h1>Подъём голоса в финале</h1>
<p>Выберите версию ниже. Сравните «десять рублей» в начале и «двенадцать» в конце. <a href="Finals.wav">Четыре финала подряд ↗</a></p>
<section><button id="tail">Последние 3,42 с</button> <button id="all">С начала</button> <label><input id="loop" type="checkbox"> Повтор</label><audio id="audio" controls preload="metadata" src="play_balanced.wav"></audio>
<small>Высота по ходу фразы &nbsp; <b>● Запись</b> &nbsp; <em id="label">● А · Умеренно</em></small>
<svg viewBox="0 0 880 205"><path stroke="#33444b" d="M0 64H880 M0 132H880"/><g fill="#b3c5ca" font-size="14"><text x="5" y="58">400 Гц</text><text x="5" y="151">200 Гц</text></g><g stroke-width="2" fill="none"><path id="original" stroke="#99e3d2"/><path id="current" stroke="#ffcb90"/></g><path id="cursor" stroke="white" d="M0 0V205"/></svg></section>
<p>Справа указана медиана высоты за последние 1,1 секунды. В плеере уровни выровнены и убран начальный вдох записи. Ссылки WAV ведут к полным файлам.</p>MAIN
<details><summary>Технические варианты и проверка дребезга</summary><p>Сравните «68 %» с тем же переносом при уменьшенном и отключённом индексе. Сравните «Контроль RVC» со сглаживанием. Во всех трёх случаях условия генерации RVC фиксированы.</p>EXTRA</details>
<small>Шкала графика нормирована по длине каждой реплики. Отдельные скачки возможны из-за ошибок определения высоты. Проценты задают долю переноса интонации в логарифмической шкале. <a href="../story/Listen.html">Предыдущая проба ↗</a></small>
<script>const plots=PLOTS,id=x=>document.getElementById(x),a=id('audio'),btns=[...document.querySelectorAll('[data-key]')];let tail=true;
function play(){if(a.readyState<1){a.onloadedmetadata=play;return}a.onloadedmetadata=null;a.currentTime=tail?Math.max(0,a.duration-3.42):0;a.play()}
function select(b,start){const k=b.dataset.key;for(const x of btns)x.classList.toggle('on',x===b);id('label').textContent='● '+b.textContent;id('current').setAttribute('d',k==='actual'?'':plots[k]);if(start){a.src='play_'+k+'.wav';play()}}
id('original').setAttribute('d',plots.actual);for(const b of btns)b.onclick=()=>select(b,true);select(btns[2],false);
function mode(t){tail=t;id('tail').classList.toggle('on',tail);id('all').classList.toggle('on',!tail)}mode(true);a.onloadedmetadata=()=>{a.currentTime=a.duration-3.42;a.onloadedmetadata=null};id('tail').onclick=()=>{mode(true);play()};id('all').onclick=()=>{mode(false);play()};a.onended=()=>{if(id('loop').checked)play()};a.ontimeupdate=()=>{if(a.duration)id('cursor').setAttribute('transform','translate('+880*a.currentTime/a.duration+' 0)')};</script></html>"""
page=page.replace('MAIN',''.join(cards[:4])).replace('EXTRA',''.join(cards[4:])).replace('PLOTS',json.dumps(plots))
(d/'Listen.html').write_text(page,encoding='utf8')
for p in re.findall(r'(?:src|href)="([^"]+)"',page):assert (d/p).exists()
subprocess.run(['node','--check','-'],input=page.split('<script>')[1].split('</script>')[0].encode(),check=True)
print(sf.info(d/'Finals.wav'))

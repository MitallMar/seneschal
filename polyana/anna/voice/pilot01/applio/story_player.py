from pathlib import Path
import numpy as np,soundfile as sf,json,subprocess as sp
from scipy.signal import resample_poly
d=Path('Anna01/story')
sr=48000
def get(k):
 w,r=sf.read(d/(k+'.wav'))
 return resample_poly(w,sr,r)
def level(y):return y*min(.085/np.mean(y*y)**.5,.87/np.max(abs(y)))
def fit(x,n):return np.pad(x[:n],(0,max(n-len(x),0)))
orig=get('actual')
cut=round(.96*sr)
orig=level(orig[cut:]);size=len(orig)
sf.write(d/'spoken.wav',orig,sr,subtype='PCM_24')
for k in ['result','rvc5','rvc10']:
 y=get(k)
 raw=sp.check_output(['ffmpeg','-v','error','-i',str(d/(k+'.wav')),'-af',f'rubberband=tempo={len(y)/size}:pitch=1','-ar',str(sr),'-f','f32le','-'])
 fast=np.frombuffer(raw,dtype='<f4')
 print(k,len(y)/size,len(fast)/sr)
 assert abs(len(fast)-size)<sr*.1
 for mode,w in [('free',level(y)),('sync',level(fit(fast,size)))]:
  n=max(len(w),size)
  pair=np.column_stack([fit(orig,n),fit(w,n)])
  sf.write(d/(k+'_'+mode+'.wav'),pair,sr,subtype='PCM_24')
  assert np.max(abs(pair))<1
  if mode=='sync':sf.write(d/(k+'_solo.wav'),w,sr,subtype='PCM_24')
stats=json.loads((d/'comparison.json').read_text())
plots={}
for k in stats:
 f=np.load(d/(k+'.npy'))
 commands=[]
 for i,h in enumerate(f):
  if not np.isfinite(h):continue
  px=i/max(1,len(f)-1)*900
  py=180-(min(600,max(60,h))-60)*.32
  cmd='M' if i==0 or not np.isfinite(f[i-1]) or abs(f[i-1]-h)>60 else 'L'
  commands.append(f'{cmd}{px:.1f} {py:.1f}')
 plots[k]=''.join(commands)
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Анна · Рассказ про шоколадку</title>
<style>*{box-sizing:border-box}body{max-width:970px;margin:auto;padding:30px 20px 60px;background:#11171c;color:#f8f2e7;font:16px/1.5 'Segoe UI',sans-serif}header{font-size:12px;letter-spacing:3px;color:#99ddce}h1{font:normal clamp(31px,5vw,47px) Georgia;margin:9px 0}h2{font-size:19px;margin:22px 0 8px}p,small,summary{color:#bdc9ce}p{margin:8px 0}a{color:#a7e5d6}b{color:#95e0d1}em{color:#ffc383;font-style:normal}button,select{cursor:pointer;font:inherit;border:1px solid #53606a;background:#202a31;border-radius:8px;padding:8px 12px;color:#faf4ea;margin:3px 1px}button.on{color:#122023;background:#abe4d7;border-color:#abe4d7}section{border:1px solid #39444b;border-radius:15px;background:#172027;padding:16px;margin:18px 0}audio{width:100%;height:40px;color-scheme:dark;margin-top:12px}svg{display:block;width:100%;background:#10181d;border-radius:8px;margin-top:12px;cursor:pointer}table{border-collapse:collapse;width:100%;font-variant-numeric:tabular-nums}td,th{font-weight:400;text-align:right;padding:8px 4px;border-bottom:1px solid #39444b}td:first-child,th:first-child{text-align:left}th{color:#adbbc4;font-size:14px}summary{cursor:pointer} @media(max-width:600px){body{padding:18px 10px;font-size:14px}section{padding:10px}td,th{padding:6px 2px;font-size:13px}}</style>
<header>АННА C1 &nbsp; / &nbsp; ГОЛОС &nbsp; / &nbsp; 02</header><h1>Рассказ про шоколадку</h1>
<p>Наденьте наушники. <b>Слева — запись</b>, <em>справа — синтез</em>. Сравните, как звучат «десять рублей» в начале и «двенадцать» в конце.</p>
<section><select id="model" aria-label="Модель"><option value="rvc5">VoxCPM2 → RVC · 5 эпох</option><option value="result">VoxCPM2 напрямую</option><option value="rvc10">VoxCPM2 → RVC · 10 эпох</option></select>
<div id="choices"><button data-mode="sync" class="on">Вместе · общий темп</button><button data-mode="free">Вместе · свой темп</button><button data-mode="left">Только запись</button><button data-mode="solo">Только синтез · общий темп</button></div>
<audio id="sound" controls preload="metadata" src="rvc5_sync.wav"></audio>
<small id="status">Начало речи совмещено, синтез равномерно ускорен до длительности записи.</small>
<h2>Высота голоса</h2><small>Показана относительная позиция внутри каждой реплики. Нажмите на график для перехода. Разрывы соответствуют участкам без уверенного определения тона.</small>
<svg id="chart" viewBox="0 0 900 196"><g stroke="#35414b"><path d="M0 71.2H900 M0 135.2H900"/></g><g fill="#a3afb4" font-size="15"><text x="5" y="66">400 Гц</text><text x="5" y="151">200 Гц</text></g><g fill="none" stroke-width="2.2"><path id="real" stroke="#95e0d1"/><path id="fake" stroke="#ffc383"/></g><path id="line" stroke="white" d="M0 0V196"/></svg>
<button id="end">Послушать финал</button> <a id="download" href="rvc5_sync.wav">Открыть WAV</a></section>
<h2>Записи в исходном темпе</h2>
<table><tr><th>Открыть WAV</th><th>Длина</th><th>Медиана F0</th><th>Финал</th><th>CAMPPlus</th></tr>"""
for k,title in zip(stats,['Живая речь','VoxCPM2','RVC · 5 эпох','RVC · 10 эпох']):
 v=stats[k]
 sim='—' if k=='actual' else str(v['cosine']).replace('.',',')
 dur=str(v['duration']).replace('.',',')
 page+=f"""<tr><td><a href="{k}.wav">{title}</a></td><td>{dur} с</td><td>{v['f0'][1]} Гц</td><td>{v['end'][0]} Гц</td><td>{sim}</td></tr>"""
page+="""</table><p>Финал — медиана высоты на последних 1,1 с по озвученным кадрам. CAMPPlus сравнивает тембр с этой конкретной записью по косинусу между векторами. Это не процент узнаваемости.</p>
<details><summary>Текст и условия опыта</summary><p>TEXT</p>
<p>Третий стрим, 39:48,50–40:02,68. В обучении этот диапазон не участвовал. <a href="mix.wav">Исходное стерео с музыкой</a> · <a href="reference.wav">Другой образец для синтеза</a>.</p>
<p>В строке «Живая речь» сохранено начало с вдохом после удаления музыки. Для наложений и графика убраны первые 0,96 с перед словами. Обе дорожки выровнены по среднеквадратичному уровню с ограничением пиков. Общий темп получен через Rubber Band без изменения высоты. Слова и внутренние паузы не подгонялись. График нормирован по длине речи, в режиме своего темпа курсор показывает время записи.</p></details>
<p><a href="../listen/Listen.html">Короткая реплика и сравнение с Seed-VC ↗</a></p>
<script>
const plots=PLOTS,$=id=>document.getElementById(id),s=$('sound'),sel=$('model');let mode='sync';
$('real').setAttribute('d',plots.actual);
function update(){
 const t=s.currentTime,playing=!s.paused,key=sel.value;
 const path=mode==='left'?'spoken.wav':key+'_'+mode+'.wav';
 $('fake').setAttribute('d',plots[key]);$('download').href=path;
 document.querySelectorAll('button[data-mode]').forEach(x=>x.classList.toggle('on',x.dataset.mode===mode));
 $('status').textContent=({sync:'Общий темп · 13,22 с. Внутренние паузы сохранены пропорционально.',free:'Совмещены только первые слова. Дальше темп свободный.',left:'Очищенная запись без начального вдоха.',solo:'Синтез с общей длительностью 13,22 с.'})[mode];
 if(s.getAttribute('src')!==path){s.src=path;s.onloadedmetadata=()=>{s.currentTime=t<s.duration?t:0;if(playing)s.play()}}
}
sel.onchange=update;document.querySelectorAll('button[data-mode]').forEach(b=>b.onclick=()=>{mode=b.dataset.mode;update()});
$('end').onclick=()=>{s.currentTime=10.4;s.play()};
$('chart').onclick=e=>{let r=$('chart').getBoundingClientRect();s.currentTime=13.22*(e.clientX-r.left)/r.width;s.play()};
s.ontimeupdate=()=>$('line').setAttribute('transform','translate('+Math.min(899,900*s.currentTime/13.22)+' 0)');update()
</script></html>"""
page=page.replace('TEXT',json.loads((d/'job.json').read_text(encoding='utf8'))['text']).replace('PLOTS',json.dumps(plots))
(d/'Listen.html').write_text(page,encoding='utf8')

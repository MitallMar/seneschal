"""Standalone local result page. Never embed binary production data in Git."""
import json
import numpy as np
from statistics import median
from pathlib import Path
rows=[json.loads(line) for line in Path('timings.jsonl').read_text().splitlines()]
clips=json.loads(str(np.load('reference.npz')['clips']))
legs=np.fromfile('work/legs.bin','<f8').reshape(3,4,6725,11)[1]
flags=np.fromfile('work/rt_ik.bin','<f8').reshape(3,4,6725,4)[1,:,:,0]
names={'run':'Бег','start':'Старт','stop':'Торможение','trotRun':'Рысь → бег','runTrot':'Бег → рысь'}
cases=[]
for name,(start,n) in clips.items():
    for side,i in zip(*np.where(flags[:,start:start+n]==0)):
        a,b,m=legs[side,start+i,:9].reshape(3,3)
        v=b-a; pole=m-a
        d=np.linalg.norm(v)
        x=np.dot(pole,v)/d
        y=np.linalg.norm(pole-x*v/d)
        l,r=legs[side,start+i,9:]
        assert d>l+r
        cases.append([names[name],['левая','правая'][side],i/4,*[round(val*1000,5) for val in (d,x,y,l,r,d-l-r)]])
cases.sort(key=lambda t:-t[-1])
assert len(cases)==53 and cases[0][:3]==['Торможение','правая',4.0]
fmt=lambda x:f'{x:.3f}'.replace('.',',')
wall=json.loads(Path('wall.json').read_text(encoding='utf8'))
body=''
for k,title in [('py','Python · циклы'),('np','Python · NumPy'),('cpp','C++ · MSVC /O2'),('rt','Rattle · O3')]:
    a=[r for r in rows if r['kind']==k]
    body+='<tr><th>'+title+'</th>'
    for task in ['fk','ik']:
        t=[r[task] for r in a]
        body+=f'<td>{fmt(median(t))}<small>{fmt(min(t))} – {fmt(max(t))}</small></td>'
    body+='</tr>'
choices=''.join(f'<option value="{i}">{i+1}. {a} · {b} · кадр {c:g} · {fmt(e[-1])} мм</option>' for i,(a,b,c,*e) in enumerate(cases))
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Гончая v11 · Кинематика</title><style>
*{box-sizing:border-box}body{margin:0 auto;max-width:1060px;background:#111b20;color:#f6f1e7;font:17px/1.48 'Segoe UI',sans-serif;padding:32px 5% 56px}
h1,h2{font-family:Georgia,serif;font-weight:400;line-height:1.15;margin:14px 0}h1{font-size:clamp(34px,5vw,58px)}h2{font-size:30px}
header{color:#8edaca;letter-spacing:2px;font-size:13px}p,small{color:#bccbce}small{display:block;font-size:14px;font-weight:400}
table{width:100%;border-collapse:collapse;font-variant-numeric:tabular-nums}th,td{font-weight:500;padding:10px 6px;border-bottom:1px solid #35444a;text-align:right}th:first-child{text-align:left}thead{color:#baccd1}tbody tr:last-child{color:#8edaca}section{margin-top:32px}
select{max-width:100%;background:#22333b;color:#fff;padding:11px;border:1px solid #52666e;border-radius:6px;font-size:16px}
svg{display:block;width:100%;background:#19272e;border-radius:8px;margin:12px 0;color:#e3eeee}text{fill:currentColor;font:17px 'Segoe UI',sans-serif}
#summary{color:#ffc479;font-size:19px}strong{color:#fff} @media(max-width:600px){body{font-size:14px}small{font-size:11px}th,td{padding:7px 3px}}
</style>
<header>УСТЬЕ &nbsp; / &nbsp; DI-0001 · v11 &nbsp; / &nbsp; 27.12.2026</header>
<h1>Кинематика Гончей</h1>
<p>33 клипа · 6 725 поз · 32 кости · один поток Ryzen 7 7700</p>
<table><thead><tr><th>Расчёт</th><th>Весь скелет, мс</th><th>Два звена лапы, мс</th></tr></thead><tbody>ROWS</tbody></table>
<p>Медиана восьми серий и диапазон. Слева 215 200 мировых матриц, справа 80 700 задач обратной кинематики. Отдельно измеренный запуск с чтением и записью, прогревом и одним проходом обеих задач занял MSCPP мс у C++ и MSRT мс у Rattle.</p>
<section><h2>Где не хватает длины лапы</h2>
<p>Укорачиваем два верхних звена на 5% и сохраняем прежнее положение запястья. Из 26 900 проверок недостижимы 53, все на передних лапах. Это эксперимент с пропорциями, исходная модель не изменена.</p>
<label for="case">Положение по убыванию нехватки длины</label><br>
<select id="case">CHOICES</select>
<svg viewBox="0 0 760 299" aria-label="Исходная цепь и предел досягаемости после укорочения">
<text x="50" y="27">Исходная передняя лапа</text>
<path id="chain" stroke="#8edaca" fill="none" stroke-width="6" stroke-linejoin="round"/>
<circle cx="55" cy="172" r="7" fill="#8edaca"/><circle cx="697" cy="172" r="7" fill="#8edaca"/><circle id="joint" r="7" fill="#8edaca"/>
<text x="45" y="199">Плечо</text><text x="622" y="199">Запястье</text><text id="elbow">Локоть</text>
<text x="50" y="235">При полном распрямлении укороченной лапы</text>
<path id="short" stroke="#b3c0c5" stroke-width="6"/><path id="gap" stroke="#ffc479" stroke-width="8"/>
<circle id="mid" cy="264" r="7" fill="#b3c0c5"/><path d="M697 250v28" stroke="#8edaca" stroke-width="2"/>
</svg>
<div id="summary"></div>
<small>Обе схемы в плоскости трёх суставов. Масштаб одинаков внутри выбранной пары. Жёлтым показан недостающий отрезок. Нумерация кадров от нуля, четверть кадра при 60 Гц.</small>
</section>
<p>Контроль в беге на исходном теле · вынос 75,32 см в кадре 3, сгиб 12,08° в кадре 20,75, уход правой опоры от начала контакта 0,818 мм. Проверена геометрия, без оценки сетки и внешнего вида. Rattle собран с --unproved.</p>
<script>
const data=DATA, el=id=>document.getElementById(id);
function show(){
 const [clip,side,frame,d,x,y,l,r,gap]=data[Number(el('case').value)],s=642/d;
 const a=55+x*s,b=172-y*s,end=55+(l+r)*s;
 el('chain').setAttribute('d','M55 172 L'+a+' '+b+' L697 172');
 el('joint').setAttribute('cx',a);el('joint').setAttribute('cy',b);
 el('elbow').setAttribute('x',a-27);el('elbow').setAttribute('y',b-12);
 el('mid').setAttribute('cx',55+l*s);
 el('short').setAttribute('d','M55 264 H'+end);
 el('gap').setAttribute('d','M'+end+' 264 H697');
 const mm=v=>v.toFixed(2).replace('.',',');
 el('summary').textContent='До цели '+mm(d)+' мм. Длина звеньев '+mm(l+r)+' мм. Не хватает '+mm(gap)+' мм.';
}
el('case').onchange=show;show();
</script></html>"""
Path('index.html').write_text(page.replace('MSCPP',fmt(median(wall['cpp']))).replace('MSRT',fmt(median(wall['rt']))).replace('ROWS',body).replace('CHOICES',choices).replace('DATA',json.dumps(cases)),encoding='utf-8')
print('worst',cases[0],'max elbow lift',max(642*t[5]/t[3] for t in cases))

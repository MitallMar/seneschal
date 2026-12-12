import json,csv,html
from pathlib import Path
rows=list(csv.DictReader(open('clips.csv',encoding='utf-8-sig')))
rows.sort(key=lambda x: (not x['review'],x['id'][:3]!='3_1',x['id']))
page="""<!doctype html><html lang="ru"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Анна C1 · Сравнение речи</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1060px;background:#111719;color:#eef3f1;font:16px/1.5 'Segoe UI',sans-serif;padding:32px 20px}small,em{font-style:normal;color:#a6babd}h1{font:normal clamp(30px,5vw,48px) Georgia;margin:12px 0}header,b{color:#f5ca91}header{font-weight:600;letter-spacing:3px;font-size:12px}nav{background:#111719;position:sticky;top:0;padding:14px 0;border-bottom:1px solid #495653;z-index:2}button,input,select{background:#1b282b;border:1px solid #405253;border-radius:9px;color:#eef3f1;font:inherit;padding:8px 13px;margin:3px;max-width:100%}button{cursor:pointer}button:hover,button.active{background:#f5ca91;color:#121719}article{display:grid;grid-template-columns:1fr auto;align-items:center;gap:12px;padding:19px 0;border-bottom:1px solid #304040}article.play{background:#1a2426}audio{width:100%;margin-top:8px;height:36px}a{color:#96dbcd}p{margin:6px 0}#status{color:#a7e4d7}#cards small{display:block} @media(max-width:680px){article{display:block}nav{position:static}body{padding:16px}}
</style><header>АННА C1 &nbsp; / &nbsp; ГОЛОС &nbsp; / &nbsp; ПРОБА 01</header>
<h1>Речь до и после очистки</h1>
<p>Начните со скороговорок. Сравните музыку на вдохе и чёткость согласных. Кнопки запускают фразу с начала. Вариант «До» сведён в моно, у пары одинаковые границы и исходный уровень записи.</p>
<small>Три стрима · 1:04:09 исходного материала · 260 кандидатов · 32:29. Расшифровка Whisper может ошибаться. Уровень громкости между фрагментами меняется.</small>
<nav><select id="group"><option value="review">9 примеров на слух</option><option value="candidate">260 кандидатов</option><option value="reserve">214 в резерве</option><option value="all">Все 483 пары</option></select>
<select id="stream"><option value="">Все стримы</option><option value="1">Стрим 1</option><option value="2">Стрим 2</option><option value="3">Стрим 3</option></select>
<input type="search" id="search" placeholder="Поиск по тексту и времени" aria-label="Поиск"> <small id="count"></small>
<audio id="sound" controls preload="none"></audio><div id="status">Выберите фрагмент</div></nav>
<section id="cards"></section><script>
const data=DATASET;
const el=id=>document.getElementById(id), sound=el('sound');
const names={candidate:'Кандидат',reserve:'Резерв',style:'Стиль',control:'Контроль'};
function show(){
 const q=el('search').value.toLowerCase(), g=el('group').value;
 const found=data.filter(x=>(g==='all'||(g==='review'?x.review:x.file.startsWith(g+'/')))&&x.id.startsWith(el('stream').value)&&[x.start,x.text,x.review,x.reason,x.id].join(' ').toLowerCase().includes(q));
 el('count').textContent=found.length+' из 483';el('cards').replaceChildren();
 for(const x of found){
 const row=document.createElement('article'),desc=document.createElement('div'),tools=document.createElement('div');
 const add=(tag,txt)=>{const a=document.createElement(tag);a.textContent=txt;desc.append(a);return a};
 let cat=x.file.split('/')[0];
 add('small','Стрим '+x.id[0]+'   ·   '+x.start+' — '+x.end+'   ·   '+names[cat]);
 if(x.review)add('b',x.review);
 add('p',x.text.slice(0,200));
 if(x.reason&&cat==='reserve')add('small',x.reason);
 const link=add('a',x.method==='raw'?'WAV · оригинал моно':'WAV · очищенный');link.href=x.file;
 for(const [key,label] of [['before','До'],['after','После']]){
 const btn=document.createElement('button');btn.textContent=label;
 btn.onclick=()=>{document.querySelectorAll('.active,.play').forEach(e=>e.classList.remove('active','play'));btn.classList.add('active');row.classList.add('play');sound.src=key+'/'+x.id+'.wav';el('status').textContent='Стрим '+x.id[0]+' · '+x.start+' · '+label;sound.play().catch(()=>{el('status').textContent='Не удалось открыть WAV'})};tools.append(btn)}
 row.append(desc,tools);el('cards').append(row)}
}
for(const id of ['search','stream','group'])el(id).oninput=show;show();
</script></html>"""
page=page.replace('DATASET',json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c'))
Path('Listen.html').write_text(page,encoding='utf8')

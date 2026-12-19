const $=q=>document.querySelector(q), main=$('#main'), query=$('#query')
const groups={sites:'Ярусы',zones:'Районы',animals:'Существа',families:'Семейства',lots:'Находки',hazards:'Угрозы',...extraGroups}
const single={sites:'Ярус',zones:'Район',animals:'Существо',families:'Семейство',lots:'Находка',hazards:'Угроза',scenes:'Разбор'}
const all={},kind={},docs={}
const list=g=>Object.keys(d[g])
const norm=s=>s.toLowerCase().replaceAll('ё','е').replace(/[^a-zа-я0-9]+/g,' ').trim()
const esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]))
const num=k=>k.slice(6).padStart(2,'0')
for(const g in groups) for(const [k,v] of Object.entries(d[g])){all[k]=v;kind[k]=g}
const name=k=>all[k]?.name || d.inputs?.[k] || '—'
const label=k=>kind[k]==='sites'?num(k)+' · '+name(k):name(k)
const link=(k,s=label(k),cls='chip')=>`<a class="${cls}" href="#${k}">${esc(s)}</a>`
const title=t=>`<h2>${esc(t)}</h2>`
const block=s=>`<div class="block">${s}</div>`
const note=s=>`<p class="note">${esc(s)}</p>`
const tip=(h,s,w=false)=>`<div class="tip${w?' warn':''}"><span class="stamp">${esc(h)}</span><p>${esc(s)}</p></div>`
const facts=p=>block('<dl>'+p.filter(([a,b])=>b!=null).map(([a,b])=>`<div><dt>${esc(a)}</dt><dd>${esc(b)}</dd></div>`).join('')+'</dl>')
const metrics=p=>'<div class="vitals">'+p.map(([v,u])=>`<div><strong>${esc(v)}</strong>${esc(u)}</div>`).join('')+'</div>'
const chips=keys=>'<div class="chips">'+keys.map(k=>all[k]?link(k):`<span class="chip">${esc(name(k))}</span>`).join('')+'</div>'
const related=(t,ids)=>ids.length?title(t)+chips(ids):''
const items=(g,key,x)=>list(g).filter(k=>all[k][key]===x)
const cat=k=>d.categories.lots[all[k].kind]
const excerpt=k=>{let v=all[k];return v.trace||v.warn||v.sign||v.lead||v.terrain||v.shape||v.seen}
const meta=k=>[kind[k]==='lots'?cat(k):single[kind[k]],kind[k]==='sites'?num(k):all[k].floor?'ярус '+num(all[k].floor):''].filter(Boolean).join(' · ')
const card=(k,summary=excerpt(k))=>`<a href="#${k}" class="card"><small>${esc(meta(k))}</small><h3>${esc(name(k))}</h3><p>${esc(summary)}</p></a>`
const grid=(ids,func=k=>card(k))=>'<div class="grid">'+ids.map(func).join('')+'</div>'
const headed=(t,ids)=>ids.length?title(t)+grid(ids):''
const bread=ids=>'<div class="rail">'+ids.map(k=>link(k,label(k),'')).join('<span>›</span>')+'</div>'
const intro=(k,v)=>bread([v.floor,v.zone,v.family].filter(Boolean))+`<span class="over">${esc(meta(k))}</span><h1>${esc(v.name)}</h1>`
const lead=t=>`<p class="lead">${esc(t)}</p>`
const sameSite=(k,n)=>!n||k===n||all[k].floor===n||all[k].floors?.includes(n)
function searchText(k){
 const r=all[k]
 return norm([k,Object.values(r).flat().join(' '),name(r.family),name(r.zone),name(r.source),
    cat(k)||'',kind[k]==='sites'?Object.values(d.web[k]).join(' '):''].join(' '))
}
for(const k in all) docs[k]=searchText(k)
const browse=(g='',floor='',q='',type='',sort='')=>'browse?'+new URLSearchParams({g,floor,q,type,sort})
const opts=(entries,first,value)=>`<option value="">${first}</option>`+Object.entries(entries).map(([k,v])=>`<option value="${k}"${k===value?' selected':''}>${esc(v)}</option>`).join('')
const floorNames=Object.fromEntries(list('sites').map(k=>[k,label(k)]))
const where=(k,v)=>v.floor?link(v.floor,'Все записи яруса '+num(v.floor)):''
function overview(){
 let paths=''
 for(let i=0;i<15;i++){
  const y=20+i*20,x=105+Math.sin(i*.68)*46
  paths+=`<path d="M470 ${y-32} Q375 ${y-21} 338 ${y-2} T223 ${y+4} Q195 ${y-4} ${x} ${y+16} T-4 ${y-10}" stroke="${[0,1,3,7].includes(i)?'#edc085':'#51837c'}" fill="none" stroke-width="1.1"/>`
 }
 return `<section class="hero"><svg viewBox="0 0 450 330" preserveAspectRatio="xMaxYMid slice" aria-hidden="true">${paths}
 <path d="M260 0 244 35 280 54 238 72 256 94 209 121 267 156 194 182 249 214 223 239 253 267 238 313" stroke="#f3cf92" fill="none" stroke-width="2.2" stroke-dasharray="4 5"/>
 <g fill="#ffdca6" stroke="#153f3a" stroke-width="3"><circle cx="244" cy="35" r="6"/><circle cx="238" cy="72" r="6"/><circle cx="267" cy="156" r="7"/><path d="M238 285 252 309 238 326 224 309Z"/></g></svg>
 <small>Доля искателя　 /　 ${esc(edition)}</small><h1>Живая кромка</h1><p>${esc(summary)}</p>
 <div class="chips">${link('atlas_1','К первой вылазке','chip main')}${startLink}</div></section>`+
 metrics([[list('families').length,'семейств'],[list('animals').length,'форм'],[list('lots').length,'находок'],[list('hazards').length,'угроз']])+
 title('Пятнадцать ярусов')+note('Проба зрелого лабиринта в прилив. Статья описывает возможные встречи. На месте может не оказаться ни следа, ни добычи.')+
 grid(list('sites'))
}
function showFloor(k,r){
 const w=d.web[k],n=list('sites').indexOf(k)
 const first=k==='atlas_1'?tip('Поручение капитана','Найди три зарубки. Из бокового гнезда сними три огонька, у развилки свет оставь. Если уже срезали, покажи пустую пятку. До работы проверь место в сумке. За косой иди, только если кузнец ещё берёт скобы.')+chips(['atlas_wick','atlas_scrape','atlas_iron']):''
 return lead(r.lead)+first+facts([['Дорога',r.route],['Где спокойно',r.quiet],['Перед работой',r.advice]])+
 tip('Решение на месте',w.question,true)+`<details><summary>Что советует капитан</summary><p>${esc(w.judgement)}</p></details>`+
 floorExtra(k)+headed('Районы',items('zones','floor',k))+
 headed('Возможные угрозы',items('hazards','floor',k))+headed('Кого можно встретить',items('animals','floor',k))+
 headed('Что искать',items('lots','floor',k))+
 '<hr class="hline">'+chips([list('sites')[n-1],list('sites')[n+1]].filter(Boolean))
}
function article(k){
 const r=all[k],g=kind[k]
 let s=intro(k,r)
 if(g==='sites')return s+showFloor(k,r)
 if(g==='zones')s+=lead(r.terrain)+tip('На месте',r.test)+['hazards','animals','lots'].map(t=>headed(groups[t],items(t,'zone',k))).join('')
 if(g==='families')s+=lead(r.shape)+headed('Как различить родичей',items('animals','family',k))
 if(g==='animals'){
  s+=lead(r.trace)+facts([['Где заметить',r.home],['Можно спутать',r.false],['При встрече',r.reaction]])+
   tip('Как разойтись',r.avoid)+facts([['Слабое место',r.weak]])+related('Пригодные части',items('lots','source',k))+
   headed('Родственные формы',items('animals','family',r.family).filter(x=>x!==k))
 }
 if(g==='lots'){
  s+=lead(r.sign)+facts([['Можно спутать',r.false],['Чем и как взять',r.method],['Качество',r.grade]])+
   metrics([[r.count,'ед. в партии'],[r.g+' г','без тары'],[r.ml+' мл','в укладке'],[r.work_s+40+' с','всего на месте']])+
   note('Обычный навык. Осмотр 20 с, работа '+r.work_s+' с, упаковка 20 с. Подходит любой искатель с инструментом.')+
   facts([['Что портит',r.spoil],['Польза внизу',r.below],['Обработка',r.process],['Кому наверху',r.buyer]])+
   (r.source?tip('Только с останков','Сверить вид и состояние. Одни останки дают одну партию, если их ещё не разделали и не растащили.')+chips([r.source]):'')+
   (r.kind==='relic'?tip('Чужая вещь','Записать место и знак, опечатать. Найти владельца до решения о передаче. Отклик может запаздывать.',true):'')
 }
 if(g==='hazards') s+=lead(r.warn)+facts([['Граница',r.boundary],['Что произойдёт',r.effect],['Как действовать',r.counter]])+tip('Когда отступить',r.retreat,true)
 s+=articleExtra(k,g,r)
 if(r.zone)s+=related('В том же районе',['hazards','animals','lots'].flatMap(t=>items(t,'zone',r.zone)).filter(x=>x!==k))
 return s+'<hr class="hline"><div class="chips">'+where(k,r)+link(browse(g),'Весь раздел «'+groups[g]+'»')+'</div>'
}
function how(){
 return '<span class="over">Полевой опыт II</span><h1>Как читать атлас</h1>'+lead('Начинай с того, что видишь. Сравни похожие признаки и реши, стоит ли проверять их сейчас.')+
 facts([['Найти запись','Нажми клавишу / или выбери строку вверху. Можно вводить часть слова или несколько слов в любом порядке. Е и ё равноправны. Например, «полоса капли», «стелька» или «обойма».'],
 ['Перейти','Выбери ярус или район. С карточки существа можно перейти к родичам или части, с находки к месту сбора. «Назад» возвращает к прежней выборке.'],
 ['Проверить','Признак допускает ошибку. Время дано в игровых секундах. Сначала осмотр. Если не подходит или уже пусто, на этом можно закончить.'],
 ['Сложить груз','Масса указана на всю партию без тары. Объём учитывает укладку. Инструмент, тару и запасы не прибавляли. В мастерской обработка требует отдельного времени.'],
 ['Пройти мимо','Тихие участки дают место для осмотра, ожидания и смены ноши. Глубина продолжает действовать. Переход на соседнюю ступень не обещает готовой дороги.']])+
 tip('Границы опыта','Это гипотеза Astra о зрелом лабиринте с пятнадцатью ярусами. Эпоха, место, возраст и местное свойство открыты. Редкий второй стук действует у определённых пород. Большинство неприятностей имеет другие причины.')+howExtra()
}
function browseView(params){
 const g=params.get('g')||'', n=params.get('floor')||'',q=params.get('q')||'', type=params.get('type')||'', sort=params.get('sort')||''
 query.value=q
 const words=norm(q).split(/\s+/).filter(Boolean)
 let keys=Object.keys(all).filter(k=>(!g||kind[k]===g)&&sameSite(k,n)&&words.every(w=>docs[k].includes(w))&&(!type||g!=='lots'||all[k].kind===type))
 const score=k=>words.length&&words.every(w=>norm(name(k)).includes(w))?0:1
 keys.sort((a,b)=>score(a)-score(b)||(g==='lots'&&['g','ml','work_s'].includes(sort)?all[a][sort]-all[b][sort]:g==='sites'?+num(a)-num(b):name(a).localeCompare(name(b),'ru')))
 const select=(k,h,p,v)=>`<select id="${k}" aria-label="${h}">${opts(p,h,v)}</select>`
 return '<span class="over">Указатель</span><h1>'+esc(groups[g]||'Все записи')+'</h1><div class="filters">'+select('group','Все разделы',groups,g)+select('floor','Все ярусы',floorNames,n)+
 (g==='lots'?select('type','Все виды',d.categories.lots,type)+select('sort','По алфавиту',{g:'Легче',ml:'Компактнее',work_s:'Быстрее'},sort):'')+
 link(browse(),'Сбросить')+'</div><p class="count" aria-live="polite">Найдено записей · '+keys.length+(q?' по запросу «'+esc(q)+'»':'')+'</p>'+
 (keys.length?grid(keys,k=>card(k,kind[k]==='lots'?all[k].g+' г　·　'+all[k].ml+' мл　·　'+(all[k].work_s+40)+' с　/　'+excerpt(k):excerpt(k))):tip('Нет совпадений','Оставь часть слова без окончания либо убери ограничение по ярусу.'))
}
const jump=$('#jump')
jump.innerHTML=opts(floorNames,'На ярус','')
jump.onchange=()=>{if(jump.value)location.hash=jump.value}
$('#index').innerHTML=Object.entries(groups).map(([k,g])=>`<a data-kind="${k}" href="#${browse(k)}">${g}<b>${list(k).length}</b></a>`).join('')
$('#floors').innerHTML=list('sites').map(k=>`<a href="#${k}"><b>${num(k)}</b>${esc(name(k))}</a>`).join('')
$('#find').onsubmit=e=>{e.preventDefault();location.hash=browse('','',query.value.trim());query.blur()}
document.addEventListener('keydown',e=>{if(e.key==='/'&&!e.ctrlKey&&!e.metaKey&&document.activeElement!==query){e.preventDefault();query.focus();query.select()}})
main.addEventListener('change',e=>{
 if(!['group','floor','type','sort'].includes(e.target.id))return
 const g=$('#group').value
 location.hash=browse(g,$('#floor').value,query.value.trim(),g==='lots'?$('#type')?.value:'',g==='lots'?$('#sort')?.value:'')
})
const opened=history.length
$('#prev').onclick=()=>{if(history.length>opened&&location.hash&&location.hash!=='#home')history.back();else location.hash='home'}
function display(){
 const [k,p]=location.hash.slice(1).split('?'),args=new URLSearchParams(p)
 const valid=Object.hasOwn(all,k)
 const focus=valid?(kind[k]==='sites'?k:all[k].floor):args.get('floor')
 const group=valid?kind[k]:args.get('g')
 jump.value=focus||''
 for(const a of document.querySelectorAll('nav a'))a.classList.toggle('current',a.hash==='#'+focus||Boolean(group&&a.dataset.kind===group))
 main.innerHTML=valid?article(k):k==='browse'?browseView(args):k==='how'?how():overview()
 document.title=(valid?name(k):k==='browse'?'Указатель':'Живая кромка')+' · '+edition
 afterRender(k)
 window.scrollTo(0,0)
 main.focus({preventScroll:true})
}
window.addEventListener('hashchange',display)
display()

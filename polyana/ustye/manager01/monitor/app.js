'use strict';
const $=s=>document.querySelector(s);
const host=window.chrome?.webview;
const shapes={
 disk:'M3 13l3-9h12l3 9M3 13h18v7H3zM6 16.5h2m3 0h1',
 bin:'M3 6h18M9 6V3h6v3m-10 0 1 15h12l1-15m-9 4v7m4-7v7',
 wallet:'M20 9V6H6a2 2 0 0 1 0-4h11v4M4 4v15c0 1 1 2 2 2h14v-5m1-6h-5a3 3 0 0 0 0 6h5zM16 13h1',
 book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14',
 folder:'M2 7V5a1 1 0 0 1 1-1h6l3 3h9a1 1 0 0 1 1 1v11H2zM2 10h20',
 person:'M16 8a4 4 0 1 1-8 0 4 4 0 1 1 8 0M5 21v-2a7 5 0 0 1 14 0v2',
 magic:'M11 3Q10 11 3 12q7 1 8 9 1-8 8-9-7-1-8-9ZM19 2v5m-2.5-2.5h5M4 16v4m-2-2h4',
 sword:'M3 21l5-5m-3-3 6 6m-4-4L17 4l4-1-1 5L9 17M3 19l2 2',
 shield:'M12 2q-3 3-9 4 0 12 9 16 9-4 9-16-6-1-9-4ZM12 6v12',
 paw:'M5 14c3-4 4-4 7-4s4 0 7 4c3 5-1 7-4 6l-3-1-3 1c-3 1-7-1-4-6ZM8 7a1.8 2.4 0 1 1 .01 0M16 7a1.8 2.4 0 1 1 .01 0M3.3 12a1.6 2 0 1 1 .01 0M20.7 12a1.6 2 0 1 1 .01 0',
 office:'M3 4h18v13H3zM12 17v4M8 21h8M3 8h18M10 8v9',
 search:'M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 1 1 15 0M16 16l5 5',
 file:'M6 3h8l5 5v13H5V3h1M14 3v6h5M9 13h6m-6 4h5',
 sync:'M20 9a8.4 8.4 0 0 0-15-2L3 10m0-6v6h6m-5 5a8.4 8.4 0 0 0 15 2l2-3m0 6v-6h-6',
 next:'M4 12h16m-6-6 6 6-6 6',chevron:'m9 6 6 6-6 6',
 launch:'M14 4h6v6m0-6L10 14m0-9H4v15h15v-6',
 close:'m6 6 12 12M6 18 18 6',
 copy:'M8 8h12v13H8zM15 5V3H4v13h1'
};
function icon(kind){
 const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
 const path=document.createElementNS(svg.namespaceURI,'path');
 svg.setAttribute('viewBox','0 0 24 24');svg.setAttribute('aria-hidden','true');
 path.setAttribute('d',shapes[kind]||shapes.folder);
 svg.append(path);return svg
}
function el(tag,cls='',content=''){
 const e=document.createElement(tag);e.className=cls;e.textContent=content;return e
}
function glyph(kind,cls=''){const i=el('i',cls);i.append(icon(kind));return i}
for(const i of document.querySelectorAll('i[data-icon]'))i.append(icon(i.dataset.icon));
const states=['decision','review','ready','active','fresh','check'];
let snapshot=null, selected='', filter='', expanded=false, pending=null;
function emit(message){host?.postMessage(message)}
function note(s){$('#warning').textContent=s;$('#warning').hidden=!s}
function local(t,options){
 return new Date(t).toLocaleString('ru-RU',{timeZone:'Europe/Moscow',...options})
}
function status(x){return el('span','status '+x.state,x.status)}
function group(x){return (x.number?'№'+x.number+' · ':'')+x.section}
function details(x){
 const box=$('#detail');box.replaceChildren();
 if(!x){box.append(el('div','empty','Выберите тему из списка'));return}
 const meta=el('div','meta');meta.append(el('span','over',group(x)),status(x));
 const done=el('div','last');done.append(el('h3','',x.unverified?'Состояние данных':'Последний итог'),el('p','',x.result));
 const next=el('div','next'), h=el('h3');
 h.append(glyph('next'),x.state==='decision'?'Что решить':'Следующий шаг');
 next.append(h,el('p','',x.next));
 const info=el('div','info');
 info.append(el('strong','',x.source),document.createTextNode(' · Тред '+local(x.time*1000,{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})));
 if(x.limited)info.append(el('div','','Доступны только отчёты разработки'));
 const actions=el('div','actions');
 const go=el('button','primary','Открыть тред');go.append(glyph('launch'));
 go.onclick=()=>emit('open:'+x.id);
 actions.append(go);
 if(x.basis){
  const button=el('button','secondary','Основания');
  button.title='Показать материалы по выбранной теме';
  button.onclick=()=>{
   $('#modalTitle').textContent='Основания';
   const evidence=$('#evidence');
   evidence.replaceChildren(el('h3','last',x.source),el('p','',x.basis.topic),
    el('h3','last','Что установлено'),el('p','',x.basis.body),
    el('h3','last','При следующем обращении'),el('p','',x.basis.step));
   $('#sources').showModal()
  };actions.append(button)
 }
 box.append(meta,el('h2','',x.title),done,next,info,actions)
}
function draw(){
 if(!snapshot)return;
 const cards=snapshot.cards;
 const bar=$('#filters'), compact=$('#compactFilter');
 bar.replaceChildren();compact.replaceChildren();
 if(filter&&!cards.some(x=>x.state===filter))filter='';
 for(const key of ['',...states]){
  const set=key?cards.filter(x=>x.state===key):cards;
  if(key&&!set.length)continue;
  const btn=el('button','tab',!key?'Все':set[0].status);
  compact.add(new Option(btn.textContent+' ('+set.length+')',key,false,key===filter));
  btn.setAttribute('aria-pressed',String(filter===key));
  btn.append(el('b','',set.length));
  btn.onclick=()=>{filter=key;expanded=false;selected='';draw();bar.querySelector('[aria-pressed=true]')?.focus({preventScroll:true})};
  bar.append(btn)
 }
 const norm=s=>s.toLowerCase().replaceAll('ё','е');
 const q=norm($('#search').value.trim());
 const hits=cards.filter(x=>(!filter||x.state===filter)&&norm([x.name,group(x),x.title,x.line,x.result,x.next].join(' ')).includes(q));
 const list=$('#list');list.replaceChildren();
 const show=$('#show');show.hidden=hits.length<=7;show.textContent=expanded?'Свернуть':'Все темы ('+hits.length+')';
 const view=expanded?hits:hits.slice(0,7);
 $('#counter').textContent=(q?'Найдено':'Актуальные темы')+' · '+(view.length<hits.length?view.length+' из ':'')+hits.length;
 if(!view.length){
  list.append(el('div','empty',cards.length?'Совпадений нет. Измените поиск или фильтр.':'Нет актуальных тем в рабочем разделе.'));
 }
 const chosen=view.find(x=>x.id===selected)||view[0];
 selected=chosen?.id||'';
 for(const x of view){
  const row=el('button','row');
  row.dataset.id=x.id;row.title=x.name+' — '+x.line;
  row.setAttribute('aria-pressed',String(x.id===selected));
  const name=el('span','name');name.append(el('strong','',x.title),el('small','',x.line));
  row.append(glyph(x.icon,'avatar'),name,status(x),glyph('chevron','arrow'));
  row.onclick=()=>{
   selected=x.id;
   for(const e of list.children)e.setAttribute('aria-pressed',String(e===row));
   details(x);
   if(innerWidth<=740)$('#detail').scrollIntoView({block:'start'})
  };
  row.onkeydown=e=>{
   if(['ArrowDown','ArrowUp'].includes(e.key)){
    e.preventDefault();
    const target=e.key==='ArrowDown'?row.nextElementSibling:row.previousElementSibling;
    if(target){target.focus();target.click()}
   }
  };
  list.append(row)
 }
 details(chosen)
}
function apply(data){
 const focus=$('#list :focus')?.dataset.id;
 snapshot=data;
 const info=data.resources||{};
 $('#metrics').hidden=false;
 $('#disk').textContent=info.disk?.label||'Нет данных';
 $('#disk').parentElement.title=info.disk?'Всего на диске '+info.disk.size+'. 1 ГБ = 1 000 000 000 байт.':'Нет данных о диске';
 $('#marked').textContent=info.queue?.totalLabel||'Нет данных';
 $('#marked').parentElement.title=info.queue?'Файлов в ожидании: '+info.queue.count.toLocaleString('ru-RU')+'. Место освободится только после проверки и удаления.':'Очередь недоступна';
 for(const [i,id] of ['#due','#d1','#d2','#d3'].entries()){
  $(id).textContent=info.queue?.labels[i]||'—';
  $(id).parentElement.title='По сроку пометки, без гарантии удаления. Интервалы от момента обновления.';
 }
 $('#paid').textContent=info.paid?.label||'Нет данных';
 $('#fees').title=info.paid?.note||'Источники недоступны';
 $('#brief').disabled=false;
 $('#day').textContent=local(data.updated,{weekday:'long',day:'numeric',month:'long',year:'numeric'}).replace(/^./,s=>s.toUpperCase());
 $('#sync').textContent='Обзор на '+local(data.updated,{hour:'2-digit',minute:'2-digit'})+' МСК';
 $('#time').textContent=data.memory?'Память сверена '+local(data.memory,{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+' МСК':'Дата сверки памяти неизвестна';
 draw();
 if(focus&&selected===focus)$('#list [aria-pressed=true]')?.focus({preventScroll:true});
}
$('#show').onclick=()=>{expanded=!expanded;draw()};
$('#compactFilter').onchange=e=>{filter=e.target.value;expanded=false;selected='';draw()};
$('#search').oninput=()=>{expanded=true;draw()};
$('#reload').onclick=()=>emit('refresh');
$('#files').onclick=()=>emit('folder');
$('#fees').onclick=()=>{
 const p=snapshot.resources?.paid;
 $('#modalTitle').textContent='Расходы за сегодня';
 const e=$('#evidence');
 e.replaceChildren(el('h3','last',local(snapshot.updated,{day:'numeric',month:'long'})+' · по Москве'));
 if(p?.lines.length)for(const l of p.lines)e.append(el('p','',l));
 else e.append(el('p','',p?.label==='Нет записей'?'В подключённом учёте пока нет записей за этот день.':'Расходы за этот день не подтверждены.'));
 e.append(el('h3','last','Полнота учёта'),el('p','',p?.note||'Нет связи с учётом.'),
   el('p','last','Показаны данные по связанным с проектом заданиям. Расчёт DeepSeek идёт по времени начала хода. Оценка может отличаться от списания.'));
 $('#sources').showModal()
};
$('#brief').onclick=()=>{
 $('#preview').textContent=snapshot.brief;$('#clipmsg').textContent='';
 $('#stale').hidden=!$('#sync').classList.contains('bad');$('#dialog').showModal()
};
$('#close').onclick=()=>$('#dialog').close();
$('#dismiss').onclick=()=>$('#sources').close();
$('#dialog').onclose=()=>{if(pending){apply(pending);pending=null}};
$('#copy').onclick=()=>emit('copy');
document.addEventListener('keydown',e=>{
 if(e.ctrlKey&&e.code==='KeyR'){e.preventDefault();emit('refresh')}
 if(e.ctrlKey&&e.code==='KeyF'&&!$('#dialog').open){e.preventDefault();$('#search').focus()}
});
function receive(e){
 const msg=e.data;
 if(msg.type==='busy'){$('#reload').classList.add('busy');$('#reload').disabled=true;return}
 if(msg.type==='copied'){$('#clipmsg').textContent=msg.message;return}
 if(msg.type==='notice'){note(msg.message);return}
 $('#reload').classList.remove('busy');$('#reload').disabled=false;
 if(msg.type==='snapshot'){
  if($('#sources').open)$('#sources').close();
  if($('#dialog').open)pending=msg.data;else apply(msg.data);
  $('#sync').classList.toggle('bad',!!msg.message);
  note(msg.message||'')
 }else if(msg.type==='failure'){
  $('#sync').classList.add('bad');note(msg.message);
  if($('#dialog').open)$('#stale').hidden=false;
  if(!snapshot){$('#sync').textContent='Нет данных';$('#list').replaceChildren(el('div','empty','Нажмите «Обновить», чтобы повторить проверку.'))}
 }
}
if(host){host.addEventListener('message',receive);emit('ready')}
else note('Откройте приложение «Управляющий» через ярлык на рабочем столе.');

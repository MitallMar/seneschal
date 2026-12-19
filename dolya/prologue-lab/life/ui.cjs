'use strict'
const G=require('./game.cjs')
const {short,C,H,O}=G
const el=id=>document.getElementById(id)
const root=el('root'),panel=el('panel')
let world,ids=[],path=[],mode='menu',state=null,filter='ready'
const escape=s=>String(s??'').replace(/[<>"&']/g,c=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'})[c])
const para=a=>a.filter(Boolean).map(x=>'<p>'+escape(x)+'</p>').join('')
const meta=t=>'<small>'+escape(t)+'</small>'
const tag=t=>'<div class="tag">'+escape(t)+'</div>'
const title=t=>'<h1 tabindex="-1">'+escape(t)+'</h1>'
const op=(id,label,hint,cmd='step')=>'<button class="opt" data-cmd="'+cmd+'" data-id="'+escape(id)+'"><span><b>'+escape(label)+'</b>'+meta(hint)+'</span></button>'
const btn=(cmd,l,id='',cl='')=>'<button class="'+cl+'" data-cmd="'+cmd+'" data-id="'+escape(id)+'">'+escape(l)+'</button>'
function modal(what,html){
 el('ptitle').textContent=what
 el('page').innerHTML=html
 if(!panel.open)panel.showModal()
 panel.scrollTop=0
}
function menu(){
 mode='menu';ids=[];path=[];state=null;world=null
 root.innerHTML='<div class="cover"><div class="art">'+el('art').innerHTML+'<div class="cap">УСТЬЕ &nbsp; / &nbsp; БРОД У ГОРНА</div></div><article>'+
 tag('Самостоятельная история · 02')+title('Крытый ряд')+
 para(['Два рывка — и тот, кто стоит на берегу, должен выбрать верёвку. Теперь на берегу вы.','Три года с собственной командой. Лада ждёт денег на мастерскую, а дома хотят знать, когда накрывать на стол.'])+
 '<nav>'+op('dry','Начать капитаном','С вами Яр и Олеш. Первый приказ — провести смену с углём.','start')+
 op('skip','Выбрать своё прошлое','Вспомнить решения у весов, выбрать выучку и отряд.','start')+
 op('play','Сыграть «Два рывка»','Начать рядовым у Дары и продолжить с теми же решениями.','start')+'</nav>'+
 '<details><summary>Другие начала и условия читки</summary><div class="row"><label for="world" class="sans">Внешние события</label><select id="world"><option value="">Случайная запись</option>'+
 Object.keys(G.cases).map(k=>'<option>'+k+'</option>').join('')+'</select></div><nav>'+
 op('ash','После пустого выхода','Рута, щит, чертёж для сестры.','start')+op('lamp','После вспышки','Ива, малая искра, бухта Лады.','start')+
 '</nav>'+meta('Буквы задают разные записи внешних событий для повторной проверки. Выбор действует при любом начале. События не предсказывают обычную частоту встреч.')+'</details></article></div>'+
 '<div class="foot sans">Читка работает без сети. Сохраните путь в файл до закрытия страницы.</div>'
 head()
}
function head(){
 document.querySelector('[data-cmd="save"]').disabled=mode==='menu'
 document.querySelector('[data-cmd="journal"]').disabled=mode!=='life'
 document.querySelector('[data-cmd="restart"]').disabled=mode==='menu'
}
function enter(id){
 world=el('world').value||Object.keys(G.cases)[Math.floor(Math.random()*Object.keys(G.cases).length)]
 if(Object.hasOwn(G.kits,id)){ids=G.kits[id].split(' ');mode='life'}
 else{ids=[id];mode='short'}
 draw()
}
function roster(p){
 const ready=p.choices.filter(o=>o.group==='ready').length
 const blocked=p.choices.length-ready
 if(!blocked)filter='ready'
 const list=p.choices.filter(o=>o.group===filter)
 return '<div class="row" style="margin-top:18px">'+['ready','closed'].map((k,i)=>'<button class="tab" data-cmd="filter" data-id="'+k+'" aria-pressed="'+(k===filter)+'">'+(i?'Есть условия · '+blocked:'Согласны · '+ready)+'</button>').join('')+
 '</div><div class="choices">'+list.map(o=>'<button class="person" data-cmd="profile" data-id="'+o.id+'"><b>'+o.label+'</b>'+meta(C.crew[o.id].role)+meta(C.edges[C.crew[o.id].edge])+'</button>').join('')+'</div>'
}
function profile(id){
 const q=C.crew[id],why=C.available(state,id)
 const other=state.members[0]
 const bond=other&&C.links.find(l=>[l.a,l.b].includes(id)&&[l.a,l.b].includes(other))
 modal('За столом найма',tag(q.role)+'<h2>'+q.name+'</h2>'+para([q.bio,q.goal,why?'Для найма нужно, чтобы выполнялось условие «'+why+'».':'«'+q.join+'»'])+
 '<dl><dt>Что умеет в походе</dt><dd>'+q.field+'</dd>'+
 (bond?'<dt>'+q.name+' и '+C.crew[other].name+'</dt><dd>'+bond.bond+'</dd>':'')+'</dl>'+
 op(id,why?'Обсудить отказ':'Взять в отряд',why?'Выслушаете ответ и сможете позвать другого человека.':'На долю. Личное снаряжение при себе.'))
}
function people(s){
 return s.members.map(id=>'<div class="note">'+C.crew[id].name+' · '+C.crew[id].role+
 meta(s.trust[id]===undefined?'Первый выход':C.standing(s,id))+'</div>').join('')||meta('Идёт найм')
}
function orders(s){
 const a=Object.entries(s.orders)
 return a.length?a.map(([id,h])=>'<div class="note">'+O.tasks[id].name+meta((h[0].role==='issuer'?'Мой заказ':'Чужая просьба')+' · '+O.status[h.at(-1).state])+'</div>').join(''):meta('Открытых поручений нет')
}
function side(s){
 if(!s)return '<aside>'+tag('Первая доля')+'<h3>Два рывка</h3>'+meta('Пролог. Ваши решения перейдут в продолжение. Прежняя короткая версия открывается отдельно.')+'</aside>'
 return '<aside>'+tag(['Первый','Второй','Третий'][s.year-1]+' год')+
 '<section><h2>'+s.coins+' мед.</h2>'+meta('Свободно после обычных расходов')+btn('journal','Книга капитана','diary','open')+'</section>'+
 '<section>'+tag('В отряде')+people(s)+'</section>'+
 (s.aim?'<section>'+tag('Дома')+'<p>'+H.aims[s.aim].name+'</p>'+meta(H.households[s.kin].person)+(s.roof?meta(s.roof===1?'Первый взнос':'Пай оплачен'):'')+'</section>':'')+
 '<section>'+tag('Последние дела')+orders(s)+'</section></aside>'
}
function journal(id){
 if(!state)return
 const s=state
 id=id||'diary'
 let body='<div class="row">'+[['diary','Ход событий'],['money','Расчёт'],['roster','Люди'],['orders','Дела']].map(([k,l])=>btn('journal',l,k,'tab')).join('')+'</div>'
 if(id==='diary'){
   body+='<section>'+tag('До первого приказа')+para([G.history(s)])+'</section>'
   body+=s.log.slice().reverse().map(e=>'<section>'+tag(e.where)+'<h3>'+escape(e.action)+'</h3>'+para([e.result])+meta(e.delta?'Изменение кошелька '+e.delta+' мед.':'')+'</section>').join('')
 }else if(id==='money'){
   body+='<h2>Осталось '+s.coins+' мед.</h2>'+meta('Только свободные деньги этого капитана. Расходы отряда и обычный постой уже учтены в готовых выдачах.')+
     s.entries.map(e=>'<div class="row between note"><span>'+escape(e.why)+'</span><b>'+(e.n>0?'+':'')+e.n+'</b></div>').join('')
   const bill=short.bills[short.end[s.p.finish][0]]
   body+='<section>'+tag('Архив Дары · отдельно')+para(['За первый выход до службы вы получили '+String(bill[3]).replace('.5','½')+' мед. Этой строки в нынешнем кошельке нет.'])+'</section>'
 }else if(id==='roster'){
   if(s.kin)body+='<section>'+tag('Дом')+para([H.households[s.kin].want])+'</section>'
   for(const k of new Set([...s.members,...s.left,s.p.mate,'yar'])){
     const q=C.crew[k]
     body+='<section>'+tag(q.role)+'<h3>'+q.name+'</h3>'+meta(s.members.includes(k)?'С вами':s.left.includes(k)?'Покинул состав':'Прежний отряд')+
       para([q.bio,q.goal])+s.relations.filter(a=>a.id===k).map(e=>meta(e.reason)).join('')+
       (s.paths[k]?.promised&&!('help' in s.paths[k])?para(['Дано слово · '+q.pledge]):'')+'</section>'
   }
 }else{
   body+=Object.keys(s.orders).length?'':meta('Договоров ещё нет.')
   for(const [k,v] of Object.entries(s.orders))body+='<section>'+tag(v[0].role==='issuer'?'Заказчик — вы':O.tasks[k].client)+'<h3>'+O.tasks[k].name+'</h3>'+v.map(r=>para([O.status[r.state]+' · '+r.why])).join('')+'</section>'
   if(s.decision)body+='<section>'+tag('Просьба Дары')+para([{now:'Вы идёте сразу.',later:'Вы идёте со второй сменой.',decline:'Вы отказали.',ignore:'Вы оставили просьбу без ответа.'}[s.response],s.news?'Получено известие. Смотрите ход событий.':'Исход пока неизвестен.'])+'</section>'
 }
 modal('Книга капитана',body)
}
function exportData(){
 return {version:'prologue-life-2',world,first:ids,path,mode}
}
function restore(data){
 if(!data||data.version!=='prologue-life-2'||!['short','life'].includes(data.mode)||!Object.hasOwn(G.cases,data.world)||typeof data.world!=='string')throw Error('format')
 if(!Array.isArray(data.first)||!data.first.length||data.first.length>16||!Array.isArray(data.path)||data.path.length>110)throw Error('length')
 if(![...data.path,...data.first].every(v=>typeof v==='string'&&v.length<32))throw Error('id')
 if(data.mode==='life')G.replay(data)
 else{if(data.path.length)throw Error('mixed');short.walk(data.first)}
 mode=data.mode;world=data.world;ids=data.first;path=data.path;draw()
}
function save(){
 const a=document.createElement('a'),url=URL.createObjectURL(new Blob([JSON.stringify(exportData())],{type:'application/json'}))
 a.href=url;a.download='Крытый-ряд-'+(ids.length+path.length)+'-'+Date.now()+'.json';a.click();setTimeout(()=>URL.revokeObjectURL(url),2000)
}
function transition(id){
 if(mode==='short'){
   if(id==='gate'&&short.walk(ids).scene==='gate')mode='life'
   else ids.push(id)
 }else path.push(id)
 filter='ready';draw()
}
function back(){
 if(path.length)path.pop()
 else if(mode==='life')mode='short'
 else if(ids.length>1)ids.pop()
 else return menu()
 filter='ready';draw()
}
function draw(keep=false){
 state=mode==='life'?G.replay(exportData()):null
 const p=state?G.page(state):short.page(short.walk(ids)),options=p.choices||p.options
 const hire=state&&['hire','replace'].includes(state.scene)
 const stamp=state?(p.where+' · '+state.coins+' мед.'):'Устье · До своего отряда'
 const echo=state?.echo?'<div class="echo">'+escape(state.echo)+'</div>':''
 const body=hire?roster(p):'<nav>'+options.map(o=>op(o.id,o.label,o.hint)).join('')+(!state&&!options.length?op('gate','Удержать конец','Продолжить с тем же отрядом.'):state&&!options.length?op('diary','Перечитать свою книгу','Посмотреть, как менялись решения и доли.','journal'):'')+'</nav>'
 root.innerHTML='<div class="wrap"><article>'+tag(stamp)+title(p.title)+echo+para(p.lines)+body+
  (p.detail?'<details><summary>'+(state?'Как это получилось':'Договор и расчёт')+'</summary>'+para([p.detail])+'</details>':'')+
  '<footer class="row between">'+btn('prev','← Назад')+btn('restart','К началу')+'</footer></article>'+side(state)+'</div>'
 head()
 if(!keep){window.scrollTo(0,0);root.querySelector('h1').focus({preventScroll:true})}
}
function warn(t){
 const b=el('alert');b.textContent=t;b.hidden=false;setTimeout(()=>b.hidden=true,4500)
}
el('upload').onchange=async e=>{
 const file=e.target.files[0];e.target.value=''
 if(!file)return
 try{
   if(file.size>32768)throw Error()
   restore(JSON.parse(await file.text()))
 }catch{warn('Запись не подходит. Ваш текущий путь сохранён на экране.')}
}
document.addEventListener('click',e=>{
 const b=e.target.closest('button[data-cmd]')
 if(!b)return
 const {cmd,id}=b.dataset
 switch(cmd){
   case 'close':panel.close();break
   case 'start':enter(id);break
   case 'step':if(panel.open)panel.close();transition(id);break
   case 'filter':filter=id;draw(true);break
   case 'profile':profile(id);break
   case 'journal':journal(id);break
   case 'prev':back();break
   case 'save':save();break
   case 'load':el('upload').click();break
   case 'restart':modal('Вернуться к началу?',para(['Несохранённые решения этой читки потеряются.'])+op('menu','Вернуться к обложке','Открытые файлы сохранений останутся на месте.','confirm'));break
   case 'confirm':panel.close();menu();window.scrollTo(0,0);break
 }
})
menu()

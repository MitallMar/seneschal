import {DAY,YEAR,cap,clock,motives,places,things,talents,docked,bag} from './common.mjs'
import {History} from './session.mjs'
import {here,local,account} from './scale.mjs'
import {stages} from './ground.mjs'
import {request,incident,timeline,playerView,reality,choose,H,cause} from './dara.mjs'

const $=id=>document.getElementById(id)
const num=x=>Number(x.toFixed(2)).toLocaleString('ru')
const kg=g=>num(g/1000)+' кг'
const metrics=items=>'<div class="stats">'+items.map(([v,k])=>'<div><span class="num">'+v+'</span><small>'+k+'</small></div>').join('')+'</div>'
const bar=f=>'<div class="bar"><i style="width:'+Math.min(100,f*100)+'%"></i></div>'
const link=(id,text)=>'<button class="text" data-person="'+id+'">'+text+'</button>'
const who=(w,id)=>w.people[id].name+' · '+(id+1)
const phase={town:'В Устье',site:'На месте',march:'К цели',camp:'Стоянка',back:'Домой',distress:'Нужна помощь',jobs:'В городе',closed:'Распалась'}
const variants={base:{},dry:{growth:0},spring:{growth:0,renew:10*YEAR+DAY},rich:{growth:20},silent:{exchange:false},single:{targets:1},fatal:{fatal:true}}
const logKinds={team:'Отряд',all:'Все',jobs:'Общество',people:'Состав',aid:'Помощь',ground:'Участки'}
const logTests={jobs:['job','resume','trade','contract','explore','report','post'],people:['hire','leave','succession','form','merge','disband','lost'],
  aid:['wound','rescue','clash','ally','cover','storeUse','critical','selfAid'],ground:['build','decay','detour','deposit']}
let h,selected=0,page='world',subject=0,mode='base',scope='team',timer=null,saved=null
const key=location.hash==='#qa'?'world.society.qa':'world.society.save'
function message(s=''){$('status').textContent=s}
function stop(){if(timer)clearInterval(timer);timer=null;$('play').textContent='▶ Ход'}
function reset(initial=false){
  stop()
  const seed=Math.trunc(Math.abs(Number($('seed').value)||0))%10000000
  $('seed').value=seed
  mode=$('scenario').value;h=new History(seed,variants[mode])
  page='world';selected=0;subject=0;scope='team'
  if(initial){
    h.advance(60*DAY,'all',(w,n)=>w.events.some(e=>e.n>n&&e.key==='meet')&&w.active.some(j=>h.w.groups[j].phase==='site'))
    const meeting=h.w.events.findLast(e=>e.key==='meet')
    selected=meeting?.teams.find(j=>here(h.w.groups[j]))??0
  }
  message(initial?'Первая встреча. Выберите артель, сравните записи капитана с миром или проследите 20 лет Ильи.':'Мир создан. Ход времени остановлен.')
  drawUI()
}
function journal(w,a,privateMode){
  const k=privateMode?'team':scope
  const rows=k==='team'?a.log.filter(e=>!privateMode||e.t>=a.leaders.at(-1).t):
    w.events.filter(e=>k==='all'||logTests[k].includes(e.key))
  return '<section><div class="pad line"><h3>Журнал</h3>'+(privateMode?'<small>Свои записи</small>':
    '<select aria-label="События" id="filter">'+Object.entries(logKinds).map(([v,n])=>'<option value="'+v+'" '+(v===k?'selected':'')+'>'+n+'</option>').join('')+'</select>')+
    '</div><div class="scroll">'+(rows.slice(-42).reverse().map(e=>{
      const title=[e.teams?.map(id=>w.groups[id].name).join(', '),places[e.i]?.name].filter(Boolean).join(' · ')
      return '<div class="entry '+e.key+'"><time>'+clock(e.t).replaceAll(' · ','<br>')+'</time><div><strong>'+(title||'Устье')+'</strong><br>'+e.msg+'</div></div>'
    }).join('')||'<p class="pad small">Среди последних событий таких записей нет.</p>')+'</div></section>'
}
function floor(w,a,privateMode){
  const site=here(a)
  const actors=site?local(w,a.i).actors:[]
  const height=Math.max(138,...actors.map(p=>p.y*17+42))
  let body=''
  if(site){
    const labels=new Set()
    for(const p of actors){
      const x=106+p.x*37,y=5+p.y*17
      const color=p.sick?'#ffa78f':p.group===a.id?'#edc489':'#81d0bb'
      if(!labels.has(p.group)){
        labels.add(p.group)
        body+='<text x="20" y="'+(y+6)+'" fill="'+color+'">'+w.groups[p.group].name+'</text>'
      }
      body+='<g transform="translate('+x+' '+y+')"><title>'+p.name+' · '+p.action+'</title><circle r="11" stroke="'+color+'" stroke-width="1.5" fill="#192d34"/><text text-anchor="middle" fill="'+color+'" y="4" font-size="12">'+(p.sick?'+':p.skill===1?'Р':p.skill===2?'Щ':p.skill===4?'О':p.skill===3?'Л':p.skill===0?'З':'И')+'</text>'+
        (p.cargo.length?'<rect x="9" y="6" width="7" height="7" fill="#edc489"/>':'')+'</g>'
    }
    const seen=privateMode?cap(w,a).book[a.i]:w.sites[a.i]
    body+='<g transform="translate(419 '+(height/2-9)+')"><path d="M-25 8L-26 -21 -13 -13 -5 -40 10 -21 19 -28 27 1 11 15 -14 15Z" stroke="#edc489" fill="#554634"/><path d="M-14 15L-13 -13 1 15 -5 -40M10 -21L6 15 19 -28" stroke="#edc489" fill="none"/><text fill="#edc489" y="35" text-anchor="middle">'+seen.stock+' ед.</text><text fill="#a8b9bc" y="54" text-anchor="middle">Гнездо '+seen.nest+'</text></g>'
  }else{
    const t=docked(a)?0:(w.t-a.since)/(a.at-a.since),k=a.phase==='back'?1-t:t
    body='<path d="M40 65H453" stroke="#65818a" stroke-dasharray="4 5" stroke-width="2"/><path d="M23 65V46L40 32 57 46V65ZM34 65V53H46V65M453 65L441 44 453 23 465 44Z" fill="#253b42" stroke="#edc489" stroke-width="2"/><circle cx="'+(40+k*413)+'" cy="65" r="7" fill="#edc489"/><text x="20" y="100" fill="#b3cbcd">Устье</text><text text-anchor="middle" x="250" y="48" fill="#edc489">'+(a.job||'До решения '+(a.at-w.t)+' ч')+'</text><text text-anchor="end" x="472" y="100" fill="#b3cbcd">'+(places[a.i]?.name||'')+'</text>'
  }
  return '<svg viewBox="0 0 500 '+height+'" style="background:#102028" role="img" aria-label="Положение участников"><defs><pattern id="grid" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22 0H0V22" fill="none" stroke="#233d44" stroke-width=".7"/></pattern></defs><rect width="100%" height="100%" fill="url(#grid)"/>'+body+'</svg>'
}
function orderPanel(w,a,privateMode){
  if(h.previewing)return '<div class="note"><div class="line">Приказ ещё не принят<div class="tools"><button id="commit">Принять</button><button id="cancel">Отмена</button></div></div></div>'
  if(a.phase==='site')return '<div class="note line">Можно прекратить работы<button id="back">Приказать отход</button></div>'
  if(docked(a)){
    const p=cap(w,a)
    return '<div class="pad cut"><div class="tools"><select id="prefer" aria-label="Приоритет">'+places.map((r,i)=>p.known[i]?'<option value="'+i+'">'+r.name+'</option>':'').join('')+'</select><button id="assign">Назначить приоритет</button></div><small>Капитан проверит возможность выхода, вместимость и обратную дорогу.</small></div>'
  }
  return ''
}
function panel(w,a,privateMode){
  const p=cap(w,a),f=account(w,a.id),r=places[a.i]
  const route=here(a)?' · резерв '+f.reserve.h+' ч с обходом':''
  const routeLine=a.route.map(i=>places[i].name).join(' → ')
  return '<section><div class="pad"><div class="line"><span class="tag">'+a.name+'</span><small>'+motives[p.aim]+' · риск '+p.risk+'/5</small></div>'+
    '<h2 class="space">'+p.name+' · '+(r?.name||'Устье')+'</h2><p>'+phase[a.phase]+' · '+a.why+'</p>'+
    '<p class="small space">'+(routeLine||'Сборы')+route+'</p>'+
    metrics([[kg(f.bag.g),'С собой'],[kg(a.cargoG),'Доставлено'],[a.empty+' / '+a.returned,'Пустые / все']])+
    '</div>'+floor(w,a,privateMode)+orderPanel(w,a,privateMode)+
    '<div class="pad"><div class="line"><h3>Состав</h3><span class="small">Доза '+num(a.dose)+' · в пути '+f.h+' ч</span></div>'+
    f.people.map(x=>'<div class="crew cut"><div>'+(privateMode?x.name:link(x.id,x.name))+(x.id===p.id?' ★':'')+'</div><small>'+x.action+'<br>'+x.item.name+'</small><small>'+(here(a)?num(x.x)+' × '+num(x.y)+' м':'')+' '+(x.cargo.length?kg(x.cargo.reduce((s,l)=>s+things[places[l.i].kind].g,0)):'')+'</small></div>').join('')+
    '<div class="small cut">Оценка доставленного · '+num(a.value)+' мед. · споров '+a.disputes+' · помогли '+a.help+' раз</div></div></section>'
}
function districts(w,a,privateMode){
  const book=account(w,a.id)
  return '<div class="line gap"><h2>'+(privateMode?'Последние сведения':'Участки и следы')+'</h2><small>'+(privateMode?'Скорость обозначает доступную прибавку после конкуренции':'Остаток / предел · проходы · пакеты на складе')+'</small></div><div class="tiles">'+
    (privateMode?book.known.map(({record:m,i,clue,forecast:f,name,tier})=>'<div class="tile"><b>'+tier+' · '+name+'</b><br>'+
      (m?'<small>'+(m.source==='self'?'Свой осмотр':'Сообщение №'+(Number(m.source.split('.').at(-1))+1))+' · '+f.age+' ч назад</small><p>Было '+m.stock+' ед. · гнездо '+m.nest+'</p>'+bar(f.units/places[i].prior)+
        '<b class="gold">Ожидает '+num(f.units)+' ед.</b><br><small>'+num(f.rate)+' ед./сут. · замеров '+m.samples+' · пустых подряд '+m.blanks+'</small>'+
        (m.trace!=null?'<br><small>Следы в час '+m.trace+'</small>':'')+(f.after!=null?'<p class="small">Проверка с часа '+f.after+'</p>':''):
        '<p class="small">'+(clue?'Известен лишь ход':'Место известно, осмотра нет')+'</p>')+'</div>').join(''):
    w.sites.map((s,i)=>'<div class="tile '+(a.i===i?'active':'')+'"><div class="line"><b>'+places[i].tier+' · '+places[i].name+'</b></div><small>'+things[places[i].kind].name+' · '+s.stock+' / '+s.limit+'</small>'+bar(s.stock/s.limit)+
      '<span class="gold">'+stages[s.stage]+'</span> · '+s.traffic+' прох.<br><small>Гнездо '+s.nest+' · пакетов '+s.store+(s.blocked>w.t?' · завал':'')+
      (s.trace&&w.t-s.trace.t<48?' · '+s.trace.kind+' '+(w.t-s.trace.t)+' ч':'')+'</small><br><small>Пик · '+stages[s.peak]+' · спадов '+s.ruins+'</small></div>').join(''))+'</div>'
}
function overview(w,privateMode){
  if(!w.active.includes(selected))selected=w.active[0]
  if(selected==null)return '<section class="pad">Артели распущены. Сведения о людях остаются в биографиях.</section>'
  const a=w.groups[selected],active=w.active.map(id=>w.groups[id])
  const menu=privateMode?'<section class="pad"><h3>'+a.name+'</h3><p class="space">Видны свои сведения и люди поблизости.</p><small>Откройте «Общество», чтобы выбрать другого капитана.</small><h3 class="gap">Последний выбор</h3>'+
    a.priorities.map(x=>'<div class="cut space">'+places[x.i].name+'<br><small>'+x.reason+'</small></div>').join('')+'</section>':
    '<section><div class="pad line"><h3>Артели</h3><span class="tag">'+active.length+' в строю</span></div><div class="scroll">'+active.map(q=>'<button class="row '+(q.id===selected?'active':'')+'" data-team="'+q.id+'"><div class="line"><b>'+q.name+'</b><small>'+phase[q.phase]+'</small></div>'+cap(w,q).name+'<br><small>'+(q.job||places[q.i]?.name||'Устье')+' · '+q.members.length+' чел.</small></button>').join('')+'</div></section>'
  return (privateMode?'':'<section class="pad" style="margin-bottom:14px">'+metrics([
    [num(w.totals.depart||0),'Выходов'],[num(w.totals.empty||0),'Пустых возвратов'],[active.filter(x=>x.phase==='jobs').length,'На другой работе'],
    [num(w.totals.rescue||0),'Спасений'],[num((w.totals.disband||0)+(w.totals.merge||0)),'Распадов и слияний'],[w.pool.length,'Ищут места']])+'</section>')+
    '<div class="grid">'+menu+panel(w,a,privateMode)+journal(w,a,privateMode)+'</div>'+districts(w,a,privateMode)
}


function biography(w){
  const p=w.people[subject]||w.people[0]
  const friends=Object.entries(p.partners).sort((a,b)=>b[1]-a[1])
  const entries=[...p.bio,p.lastWound,p.lastRescue].filter(Boolean).sort((l,r)=>l.t-r.t)
  const status=p.state==='lost'?'Погиб в опытной серии':p.state==='city'?p.work:p.state==='crew'?w.groups[p.team].name:'Ищет место'
  return '<div class="twocol"><section class="pad"><div class="tag">Личные дела · '+w.people.length+'</div>'+
    '<select id="book" class="space" aria-label="Искатель">'+w.people.map(q=>'<option value="'+q.id+'" '+(q===p?'selected':'')+'>'+who(w,q.id)+(q.commanded!=null?' ★':'')+'</option>').join('')+'</select>'+
    '<h2 class="space">'+p.name+'</h2><p>'+status+'</p><p class="small">'+talents[p.skill]+' · '+motives[p.aim]+' · риск '+p.risk+'/5</p>'+
    '<div class="gap">'+metrics([[p.voyages,'Выходов'],[p.led,'Капитаном'],[p.wounds,'Ранений'],[p.saves,'Спасений']])+'</div>'+
    '<p class="gap">'+(p.medal?'Знак проводника · ':'')+num(p.quote)+' мед. по оценке долей</p><p class="small">Личная вещь №'+(p.id+1)+' · '+(p.onRope?'знает верёвку':'без спуска по верёвке')+'</p>'+
    '<h3 class="gap">Товарищи</h3>'+friends.map(([id,n])=>'<div class="line cut space">'+link(id,who(w,id))+'<small>'+n+' выходов</small></div>').join('')+
    '</section><section class="pad"><div class="line"><h2>Путь искателя</h2>'+(bookmark?'<button id="return">Обратно к биографии</button>':'')+'</div><p class="small">Записаны вехи службы, первые три и последняя рана или помощь. Нажмите на дату для просмотра того часа.</p>'+
    '<div class="timeline gap">'+entries.map(e=>'<div class="story"><button data-jump="'+e.t+'">'+clock(e.t)+'</button><p>'+e.msg+'</p>'+
      '<small>'+e.withIds.map(id=>who(w,id)).join(' · ')+'</small></div>').join('')+'</div></section></div>'
}
let daraH=30,truth=false,condition='fixed',answer=null
const choices={help:'Помочь',decline:'Отказаться',ignore:'Не вмешиваться'}
const outcome={on_time:'Вернулись вовремя',withdrawal_with_injury:'Ушли в обход, один ранен',player_rescue:'Помощь успела',patrol_rescue:'Помог дозор'}
function trialDara(){
  const c=condition==='seed'?cause(h.w.seed):{...incident,blocked:condition!=='clear',relay:condition!=='lost',patrol:condition==='patrol'}
  return timeline(request,c,answer)
}
function dara(){
  const story=trialDara(),now=daraH*H
  const hero=playerView(story,now),facts=reality(story,now)
  const call=hero.mail.find(x=>x.kind==='help_request'),news=hero.mail.find(x=>x.kind==='outcome_report')
  const rows=truth?facts.facts.map(e=>[e.t,e.kind==='decision'?choices[e.text]:e.text]):[
    ...hero.mail.map(m=>[m.delivered_at_s??m.learned_at_s,m.report||outcome[m.outcome]]),
    ...(hero.decision?[[hero.decision.decided_at_s,choices[hero.decision.choice]]]:[]),...hero.witnessed.map(e=>[e.t,e.text])].sort((a,b)=>a[0]-b[0])
  return '<section class="pad"><div class="line"><h2>Восьмой ярус · Дара</h2><div class="tools">'+
    '<select id="cause" aria-label="Условия истории">'+Object.entries({fixed:'Контрольный пример',seed:'По зерну мира',clear:'Путь свободен',lost:'Вестовой не прошёл',patrol:'Выходит дозор'}).map(([v,n])=>'<option value="'+v+'" '+(condition===v?'selected':'')+'>'+n+'</option>').join('')+'</select>'+
    '<button id="perspective">'+(truth?'Что знает герой':'Показать истину')+'</button><button id="restart">Сначала</button></div></div>'+
    '<p class="small space">Самостоятельный опыт для №07. Отсчёт от договорённости о встрече. Часы этого примера не двигают другие артели.</p>'+
    '<div class="tools gap"><span class="num">'+daraH+' ч</span><input id="dh" aria-label="Время истории" type="range" min="0" max="90" value="'+daraH+'">'+
    [25,30,36,43,48,61].map(n=>'<button data-dh="'+n+'">'+n+' ч</button>').join('')+'</div></section>'+
    '<div class="twocol gap"><section class="pad"><div class="tag">'+(truth?'Истинное состояние':'Дошедшие сведения')+'</div>'+
    (truth?'<h2 class="space">'+(facts.outcome?outcome[facts.outcome.outcome]:'История продолжается')+'</h2>'+facts.people.map(p=>'<div class="line cut space">'+p.uid+'<small>'+p.where+(p.injured?' · ранение':'')+'</small></div>').join(''):
      '<h2 class="space">'+(news?outcome[news.outcome]:call?'Просьба о помощи':'Нет известий')+'</h2>'+
      (call?'<p>'+call.report+'</p><p class="small">Развилка восьмого яруса · наблюдение в 25 ч · доставка на форпост в 30 ч.</p>':'')+
      (news?'<p>Исход в '+news.resolved_at_s/H+' ч, известие в '+news.learned_at_s/H+' ч.</p>':''))+
      (call&&!news&&!answer?'<div class="gap tools"><button class="primary" data-help="6">Помочь · путь 6 ч</button><button data-help="18">Помочь · путь 18 ч</button><button data-help="decline">Отказ</button><button data-help="ignore">Не вмешиваться</button></div>':'')+
      (hero.decision?'<p class="note gap">'+choices[hero.decision.choice]+(hero.decision.arrived_at_s?' · прибытие в '+hero.decision.arrived_at_s/H+' ч':hero.decision.choice==='help'?' · в пути':'')+'</p>':'')+
    '</section><section class="pad"><h3>Ход событий</h3><div class="timeline gap">'+rows.map(([t,msg])=>'<div class="story"><b class="gold">'+t/H+' ч</b> · '+msg+'</div>').join('')+'</div><small>Переход назад до решения отменяет его. Если герой не вмешался, события всё равно идут.</small></section></div>'
}
let bookmark=null
function drawUI(){
  const w=h.w
  $('controls').hidden=page==='dara'
  $('settings').hidden=page==='captain'||page==='dara'
  $('life').hidden=page==='captain'
  $('date').textContent=clock(w.t)
  $('rewind').max=w.t;$('rewind').value=w.t
  for(const btn of document.querySelectorAll('[data-tab]'))btn.classList.toggle('active',btn.dataset.tab===page)
  $('main').innerHTML=page==='bio'?biography(w):page==='dara'?dara():overview(w,page==='captain')
}
function go(hours,meeting=false){
  if(h.previewing){stop();message('Сначала примите или отмените приказ.');return}
  message()
  const until=meeting||timer?(w,seq)=>{
    const a=w.groups[selected]
    if(!a||a.phase==='closed')return true
    if(!here(a))return false
    return w.events.some(e=>e.n>seq&&e.key==='meet'&&e.teams.includes(selected))
  }:null
  const from=h.w.t
  h.advance(hours,h.w.groups[selected]?.i??-1,until)
  if(h.w.t<from+hours||meeting){
    stop();message(h.w.groups[selected]?.phase==='closed'?'Артель распалась.':h.w.t===from+hours?'Период пройден.':'Встреча на участке · время остановлено.')
  }
  if(page==='captain'&&!h.w.active.includes(selected))page='world'
  drawUI()
}
function restore(t){
  stop();h.rewind(t);message('Возврат · '+clock(t))
  if(!h.w.people[subject])subject=0
  if(page==='captain'&&!h.w.active.includes(selected))page='world'
  drawUI()
}
function storyTime(t){
  daraH=t
  if(answer&&answer.decided_at_s>t*H)answer=null
}
function snapshot(){
  return JSON.stringify({state:h.save(),selected,subject,page,mode})
}
function read(raw){
  const data=JSON.parse(raw),recipe=JSON.parse(data.state)
  if(!Object.hasOwn(variants,data.mode)||recipe.t>YEAR*1000||!Number.isInteger(recipe.seed))throw Error()
  const expected=new History(recipe.seed,variants[data.mode])
  if(JSON.stringify(expected.w.c)!==JSON.stringify(recipe.c))throw Error()
  const loaded=History.open(data.state)
  if(!loaded.w.groups[data.selected]||!loaded.w.people[data.subject])throw Error()
  h=loaded;mode=data.mode;selected=data.selected;subject=data.subject;page=data.page
  $('scenario').value=mode;$('seed').value=h.w.seed
  drawUI()
}
$('new').onclick=()=>{bookmark=null;reset()}
$('scenario').onchange=$('new').onclick
$('play').onclick=()=>{
  if(timer)return stop()
  $('play').textContent='Ⅱ Пауза'
  timer=setInterval(()=>go(Number($('speed').value)),1000)
}
$('rewind').oninput=()=>{stop();message('Вернуться · '+clock(+$('rewind').value))}
$('rewind').onchange=()=>restore(+$('rewind').value)
$('main').onchange=e=>{
  stop()
  const {id,value}=e.target
  if(id==='filter')scope=value
  if(id==='book')subject=Number(value)
  if(id==='cause'){condition=value;answer=null;daraH=30}
  if(id==='dh')storyTime(Number(value))
  if(id!=='prefer')drawUI()
}
document.addEventListener('click',e=>{
  const btn=e.target.closest('button')
  if(!btn||btn.id==='play'||btn.id==='new')return
  const d=btn.dataset,id=btn.id
  stop();message()
  if(d.tab){
    h.cancel();page=d.tab
    if(page==='bio')subject=h.w.groups[selected]?.leader??subject
    if(page==='dara'){truth=false;message('Проверочный пример. Измените время, чтобы увидеть новые сведения.')}
  }
  if(d.team!=null){h.cancel();selected=+d.team;scope='team'}
  if(d.person!=null){h.cancel();subject=+d.person;page='bio'}
  if(d.jump!=null){
    bookmark=snapshot()
    restore(+d.jump)
    selected=h.w.people[subject]?.team??selected
    page='world';message('Час из биографии. Откройте «Биографии», чтобы вернуться.')
  }
  if(id==='return'&&bookmark){read(bookmark);bookmark=null;return}
  if(id==='undo')return restore(Math.max(0,h.w.t-1))
  if(d.h)return go(Number(d.h))
  if(id==='meet')return go(90*DAY,true)
  if(id==='fifty')return go(Math.max(0,50*YEAR-h.w.t))
  if(id==='life'){
    if(!saved)saved=snapshot()
    $('scenario').value='base';$('seed').value=1847
    reset();h.advance(20*YEAR);page='bio';subject=51;bookmark=null
    message('Зерно 1847 · Илья Ясень. Это история из расчёта. Нажмите на дату, чтобы вернуться к событию.')
  }
  if(id==='back'||id==='assign')h.preview(selected,id==='back'?'back':'prefer',id==='assign'?+$('prefer').value:null)
  if(id==='commit'){h.commit();message('Приказ передан. Время продвинуто до ближайшего решения отряда.')}
  if(id==='cancel'){h.cancel();message('Приказ отменён. Время и груз не изменились.')}
  if(id==='save'){
    saved=snapshot()
    try{localStorage.setItem(key,saved);message('Мир сохранён в этом браузере.')}
    catch{message('Снимок доступен до закрытия страницы.')}
  }
  if(id==='open'){
    try{read(saved||localStorage.getItem(key));bookmark=null;message('История восстановлена.')}
    catch{message('Подходящего сохранения нет.')}
  }
  if(id==='restart'){daraH=0;answer=null}
  if(id==='perspective')truth=!truth
  if(d.dh)storyTime(+d.dh)
  if(d.help){
    const hours=Number(d.help)
    answer=choose(request,hours?'help':d.help,daraH*H,hours?(daraH+hours)*H:null)
  }
  drawUI()
})
reset(true)

import {Session,create,duel,people,scene,load,trades,notebook} from './world.mjs'
const $=id=>document.getElementById(id)
const phase={rest:'В Устье',out:'К цели',site:'На месте',back:'Домой'}
const stamp=h=>'День '+(1+Math.floor(h/24))+' · '+String(h%24).padStart(2,'0')+':00'
const kg=g=>Number((g/1000).toFixed(2)).toLocaleString('ru')+' кг'
let s,id=0,timer=null,snapshot,mode='live'
const key=location.hash==='#qa'?'world.lab03.qa':'world.lab03.save.v1'
function stop(){clearInterval(timer);timer=null;$('play').textContent='▶ Ход'}
function message(msg){$('note').textContent=msg}
function initial(seed,mode){
  return mode==='duel'?duel(seed):create(seed,mode==='solo'?1:10,{
    absentUntil:['absent','cover','solo'].includes(mode)?720:0,growth:mode==='dry'?0:mode==='lush'?20:5})
}
function reset(){
  stop()
  const seed=Math.abs(Math.trunc(Number($('seed').value)||0))%10000000
  $('seed').value=seed
  mode=$('example').value;id=mode==='duel'?1:0
  const story=['cover','solo'].includes(mode)
  $('scope').value=story?'cave':mode==='live'?'all':'own'
  s=new Session(initial(seed,mode))
  s.run(story?774:mode==='duel'?4:mode==='absent'?720:mode==='live'?4:0)
  message(story?'На зерне 1847 пройдите 5 часов до осмотра, затем двое суток. Сравните оба варианта Малого свода.':mode==='duel'?'Последняя партия руды. Сравните «+1 ч» с уступкой жилы.':
    mode==='absent'?'Рада пропустила 30 суток. Пройдите 4 часа до осмотра Медного порога на зерне 1847.':
    'Выберите капитана для ближнего расчёта. «До встречи» ищет пересечение выбранного отряда за 30 суток.')
  render()
}
function run(h,until=false){
  if(s.pending){message('Подтвердите или отмените уступку.');stop();return}
  const a=s.w.teams[id],before=a.meetingCount
  for(let i=0;i<h;i++){
    s.run(1,a.route)
    if((until||timer)&&a.meetingCount>before&&a.phase==='site'&&company(s.w,a).length>1){
      stop();message('Встреча у цели. Можно уступить участок или продолжить ход.');render();return
    }
  }
  message(until?'За 30 суток совместной остановки с соперником не было.':'')
  render()
}
function company(w,a){return w.teams.filter(x=>x.phase==='site'&&x.route===a.route)}
function drawStage(w,a,r,own) {
  const local=a.phase==='site',travel=a.phase==='back'||a.phase==='out'
  const group=local?company(w,a):[a]
  const actors=local?scene(w,a.route).actors:people(w,a)
  const h=local?Math.max(180,group.length*78+38):165
  let marks=''
  if(local){
    group.forEach((g,k)=>{
      const color=g.id===a.id?'#efc378':'#82cbb5'
      marks+='<text x="20" y="'+(54+k*78)+'" fill="'+color+'" font-size="16">'+g.name+'</text>'
      for(const p of actors.filter(p=>p.id.startsWith(g.uid+'.'))){
        const x=83+p.x*45,y=10+p.y*19.5
        marks+='<g transform="translate('+x+' '+y+')"><title>'+p.name+' · '+p.activity+' · '+p.x.toFixed(1)+' м, '+p.y+' м</title>'+
          '<circle r="11" fill="#192d2b" stroke="'+color+'" stroke-width="1.5"/><text y="4" fill="'+color+'" font-size="12" text-anchor="middle">'+(p.slot===4?'Мс':p.slot===3?'Мг':p.role[0])+'</text>'+
          (p.cargo.length?'<rect x="9" y="6" width="7" height="7" fill="#efc378"/>':'')+'</g>'
      }
    })
    const seen=own?a.memory[a.route]:w.sites[a.route]
    marks+='<g transform="translate(432 '+h/2+')"><path d="M-32 4L-29 -19 -13 -6 -3 -42 12 -23 20 -29 30 -5 16 15 -18 15Z" stroke="#efc378" stroke-width="2" fill="#584632"/><path d="M-18 15L-13 -6 0 15 -3 -42M12 -23L6 15 20 -29" stroke="#efc378" fill="none"/><text text-anchor="middle" fill="#efc378" y="39">'+seen.stock+' ед.</text><text text-anchor="middle" fill="#acc0b6" y="59">Гнездо '+seen.nest+'</text></g>'
  }else{
    const x=48+390*actors[0].frac
    marks='<path d="M48 82H438" stroke="#71938b" stroke-dasharray="3 6" stroke-width="2"/>'+
      '<path d="M31 82V61L48 47 65 61V82ZM42 82V70H54V82M438 82L426 61 438 40 450 61Z" fill="#263e3a" stroke="#eac68b" stroke-width="2"/>'+
      '<circle cx="'+x+'" cy="82" r="8" fill="#eac68b" stroke="#193331" stroke-width="3"/>'+
      '<text x="23" y="115" fill="#bbcfc5">Устье</text><text x="470" y="115" fill="#bbcfc5" text-anchor="end">'+(r?.name||'Отдых')+'</text>'+
      '<text x="250" y="60" text-anchor="middle" fill="#efc378">'+(travel?'Осталось '+(a.until-w.t)+' ч':a.id===0&&w.t<w.c.absentUntil?'Вне походов':a.injured>=0?'Лечение':'На поверхности')+'</text>'
  }
  return '<svg viewBox="0 0 500 '+h+'" role="img" aria-label="Положение отряда"><defs><pattern id="grid" width="25" height="25" patternUnits="userSpaceOnUse"><path d="M25 0H0V25" fill="none" stroke="#29433e" stroke-width=".8"/></pattern></defs><rect width="100%" height="100%" fill="url(#grid)"/><g stroke="#33524b" fill="none" opacity=".8">'+
    [0,6,12,18].map(k=>'<path transform="translate(0 '+k+')" d="M-5 24Q65 -24 125 0T265 -7T440 0L516 28"/><path transform="translate(0 '+(h-k)+')" d="M-15 -32Q72 16 145 -4T339 1T515 -25"/>').join('')+'</g>'+marks+'</svg>'
}
function render(){
  const w=s.w,a=w.teams[id],c=w.c,r=c.routes[a.route],bag=load(c,a),own=$('view').value==='own',book=notebook(w,id)
  $('clock').textContent=stamp(w.t)
  $('rewind').max=w.t;$('rewind').value=w.t
  if(own)$('scope').value='own'
  $('scope').disabled=own
  $('total').textContent=w.teams.length+' отр.'
  $('teams').innerHTML=w.teams.map(x=>{
    const visible=!own||x.id===id
    const location=x.route<0?'Устье':c.routes[x.route].name
    return '<button class="row '+(x.id===id?'active':'')+'" data-id="'+x.id+'"><div class="line"><b>'+x.name+'</b><span class="pill">'+(visible?phase[x.phase]:'')+'</span></div>'+
      (visible?'<div class="line"><small>'+location+'</small><small>'+kg(load(c,x).grams)+'</small></div><div class="bar"><i style="width:'+people(w,x)[0].frac*100+'%"></i></div>':'<small>Открыть записи</small>')+'</button>'
  }).join('')
  $('focus').innerHTML='<div class="line"><span class="label">'+trades[a.trade]+' · риск '+a.risk+'/5</span><small>Защита '+a.guard+' · '+(a.rope?'умеют спускаться':'без навыка спуска')+'</small></div>'+
    '<h2 style="margin:8px 0">'+a.name+' · '+(r?.name||'Устье')+'</h2><p>'+phase[a.phase]+' · '+a.reason+'</p>'+
    '<small>'+(a.phase==='rest'?'Прошлый выход · '+(a.last||'—'):a.phase==='out'?'Ярус '+r.tier+' · путь туда '+r.out+' ч, домой '+r.back+' ч':a.plan)+'</small>'+
    '<div class="stats"><div><span class="num">'+kg(bag.grams)+'</span><small>С собой</small></div><div><span class="num">'+kg(a.delivered)+'</span><small>Доставлено</small></div><div><span class="num">'+a.empty+' / '+a.returns+'</span><small>Пустые / все</small></div></div>'
  $('stage').innerHTML=drawStage(w,a,r,own)
  const crowd=company(w,a)
  $('decision').innerHTML=s.pending?'<div class="pad">Проба через час · '+s.pending.next.teams[id].reason+
    (own?'':' · '+s.pending.next.teams.filter(x=>x.bag.length&&x.route===a.route).map(x=>x.name+' несёт '+kg(load(c,x).grams)).join(', '))+
    '<button id="commit">Принять</button><button id="cancel">Отмена</button></div>':
    crowd.length>1?'<div class="pad">Рядом · '+crowd.filter(x=>x!==a).map(x=>x.name).join(', ')+'<button id="yield">Уступить жилу</button></div>':''
  const members=people(w,a,Math.max(0,crowd.indexOf(a)))
  $('crew').innerHTML='<div class="line"><h3>Люди и вещи</h3><span class="small">Доза '+a.dose+' · встреч '+a.meetingCount+'</span></div>'+
    members.map(p=>'<div class="member"><b>'+p.name+'</b><span>'+p.role+'</span><span>'+p.activity+'</span><small>'+p.item.name+'</small><small>'+(p.cargo.length?kg(p.cargo.length*c.goods[r.kind].g):'—')+'</small><small>'+(a.phase==='site'?p.x.toFixed(1)+' × '+p.y+' м':'')+'</small></div>').join('')+
    '<p class="small" style="margin-top:10px">По прейскуранту доставлено на '+a.value.toLocaleString('ru')+' мед.</p>'
  const scope=own?'own':$('scope').value
  const rows=scope==='own'?book.events.map(e=>({t:e.seconds/3600,kind:e.kind,msg:e.msg,name:c.routes.find(x=>x.id===e.route)?.name})):
    w.events.filter(e=>scope==='all'||(scope==='meet'?e.kind==='meet':scope==='cave'?e.route===8:['hurt','clear','nest'].includes(e.kind)))
      .map(e=>({...e,name:[e.ids.map(j=>w.teams[j].name).join(', '),c.routes[e.route]?.name].filter(Boolean).join(' · ')}))
  $('events').innerHTML=rows.slice(-32).reverse().map(e=>'<div class="entry '+e.kind+'"><div class="time">Д '+(Math.floor(e.t/24)+1)+'<br>'+String(e.t%24).padStart(2,'0')+':00</div><div><strong>'+(e.name||'Устье')+'</strong><br>'+e.msg+'</div></div>').join('')||'<p class="pad small">Записей пока нет</p>'
  $('sites').innerHTML='<div class="line" style="margin-bottom:10px"><h3>'+(own?'Последний осмотр · '+a.name:'Состояние участков')+'</h3><small>'+(own?'Сведения могут устареть':'Суточное пополнение до '+c.growth+'% · остаток / предел')+'</small></div><div class="sites">'+c.routes.map((route,i)=>{
    const site=own?a.memory[i]:w.sites[i],trail=own?site?.trace:site?.trace?.t
    return '<div class="site"><b>'+route.tier+' · '+route.name+'</b><br><small>'+c.goods[route.kind].name+' · '+(site?site.stock+' / '+route.prior+' ед.':'нет данных')+'</small>'+
    '<div class="bar"><i style="width:'+100*(site?.stock||0)/route.prior+'%"></i></div><small>'+(site?'Гнездо '+site.nest+(trail!=null&&w.t-trail<48?' · следы':'')+(own?' · '+(w.t-site.t)+' ч назад':''):'')+'</small></div>'
  }).join('')+'</div>'
}
$('teams').onclick=e=>{const btn=e.target.closest('button');if(btn){stop();s.cancel();id=+btn.dataset.id;$('scope').value='own';render()}}
$('decision').onclick=e=>{
  stop()
  if(e.target.id==='yield')s.preview(id)
  if(e.target.id==='commit')s.commit()
  if(e.target.id==='cancel')s.cancel()
  render()
}
$('new').onclick=$('example').onchange=reset
$('view').onchange=$('scope').onchange=render
$('play').onclick=()=>{
  if(timer)return stop()
  $('play').textContent='Ⅱ Пауза'
  timer=setInterval(()=>run(1),1000/Number($('speed').value))
}
$('speed').onchange=()=>{if(timer){stop();$('play').click()}}
for(const [button,h] of Object.entries({hour:1,day:24,week:168,meet:720}))
  $(button).onclick=()=>{stop();run(h,button==='meet')}
function back(t){stop();s.rewind(t);message('Возврат к выбранному часу.');render()}
$('undo').onclick=()=>back(Math.max(0,s.w.t-1))
$('rewind').oninput=()=>{stop();message('Вернуться · '+stamp(+$('rewind').value))}
$('rewind').onchange=()=>back(+$('rewind').value)
$('save').onclick=()=>{
  stop();snapshot=JSON.stringify({raw:s.save(),id,mode})
  try{localStorage.setItem(key,snapshot);message('Сохранено в браузере · '+stamp(s.w.t))}
  catch{message('Сохранено до закрытия страницы')}
}
$('open').onclick=()=>{
  stop()
  try{
    const data=JSON.parse(snapshot||localStorage.getItem(key))
    const {base}=JSON.parse(data.raw)
    if(!Number.isSafeInteger(base.seed)||JSON.stringify(base)!==JSON.stringify(initial(base.seed,data.mode)))throw Error()
    const loaded=Session.open(data.raw)
    if(!loaded.w.teams[data.id])throw Error()
    s=loaded;id=data.id;mode=data.mode;$('example').value=mode;$('seed').value=s.w.seed
    message('Загружено, ход событий проверен.');render()
  }catch{message('Нет подходящего сохранения')}
}
reset()

const CREW=[0,1,2,3,4,5]
const JOBS={
 turn:['Проверить поворот',100,'Осмотр ближайшего изгиба, до 60 м'],
 bypass:['Найти обход',460,'Сравнить два устья. До конца пройти альтернативу'],
 branch:['Проследить ответвление',300,'Пройти в сторону и снять приметы в конце'],
 camp:['Проверить стоянку',360,'Отдельно отметить место и нынешние угрозы'],
 evacuation:['Найти путь эвакуации',540,'Проверить в обе стороны с учётом носилок'],
 hazard:['Обследовать опасный участок',260,'Осмотреть следы и породу на первом участке'],
 mark:['Дойти до ориентира',380,'Замерить до ближайшей опорной метки'],
 missing:['Почему пропал отряд',660,'Искать зарубки, следы отступления и оставленные вещи']
}
function setup(options={}){
  const {map='amethyst',seed=3417,tier='deep',world='A',epoch=1}=options
  need(MAPS[map]&&TIERS[tier]&&['A','B','C'].includes(world))
  const s={
    schema:'charts/2',map,seed,tier,epoch,t:BASE,trip:1,pos:0,coins:140,pass:0,cart:72,ink:'ink',
    hidden:{variant:world},replaced:false,conditions:{dark:false,rush:false,tired:false,poison:false,fight:false,ward:true},
    fault:'none',sheets:Object.fromEntries([...ROLES.map(r=>r[0]),'Яра'].map(name=>[name,[]])),
    counts:{},book:[],picks:{},decisions:[],versions:[],faded:{},coatings:{},events:[],away:null,
    lost:false,marker:null,retreat:[],losses:[],sales:[],orders:[],bought:[],trust:50,
    exposures:0,policy:'crew',cargo:0,wounded:false,run:null,receipts:[],dara:null
  }
  documentPlace(s,0,CREW)
  noteEvent(s,'Сбор у первой метки. Осмотрите устья и назначьте путь.')
  return s
}
function free(s){need(!s.away&&!s.run,'Сначала завершите поручение или переход')}
function fact(s,who,kind,k,reason,fields={},share=true){
  const n=issue(s,who,{kind,k,reason,...fields})
  if(share)receive(s,n,'Личный осмотр')
  return n
}
function arrival(s,eye,ids=CREW,share=true){
  if(eye.state!=='open')return
  const p=terrain(s.map).places.findIndex(x=>x.mark===eye.mark)
  documentPlace(s,p,ids,share)
  const who=person(s,ids.includes(1)?1:ids[0])[0]
  if(p===3){
    fact(s,who,'ore','ore','У кромки воды заметны крупные кристаллы.',{to:eye.to,mark:eye.mark,secret:true},share)
    fact(s,who,'pattern','pattern','У слюдяного венца вода холоднее. Проверьте этот признак в следующий выход.',{to:eye.to,mark:eye.mark},share)
  }
}
function walk(s,k,automatic=false){
  if(!automatic)free(s)
  need(!s.lost,'Сначала найдите свою метку')
  const e=need(terrain(s.map).edges[k])
  const eye=observe(s,k,s.pos)
  const seconds=Math.ceil((eye.state==='blocked'?2:1)*eye.metres*(s.conditions.rush?.78:1)*(1+s.cargo/100000+(s.wounded?.45:0)))
  const charge=automatic?2:1
  moveTime(s,seconds,charge)
  const fault=automatic?'none':s.fault
  perceive(s,eye,CREW,true,fault)
  if(!automatic)s.fault='none'
  if(eye.state==='open'){
    s.pos=other(e,s.pos)
    if(s.retreat.at(-1)===k)s.retreat.pop()
    else s.retreat.push(k)
    arrival(s,eye)
  }
  if(['position','lost'].includes(fault)){
    s.lost=true
    s.marker=fault==='position'?eye.from:'Неизвестный уступ'
  }
  const msg=eye.state==='blocked'?'путь перекрыт, возврат к устью':s.lost?'отряд не уверен в позиции':eye.to
  noteEvent(s,ROUTES[k]+' · '+msg+' · '+seconds+' с · '+charge+' мед.')
  return eye
}
function locate(s,mode){
  free(s);need(s.lost)
  const own=surroundings(s,s.pos).place
  if(mode==='match'){
    need(anchors(usable(s))[own.mark],'Не с чем сопоставить знак')
    moveTime(s,45)
  }else{
    need(mode==='survey')
    moveTime(s,240,2)
    documentPlace(s,s.pos,CREW)
  }
  s.lost=false;s.marker=null
  fact(s,'Мир','trace','fix','Позиция уточнена по знаку «'+own.mark+'».',{to:own.name})
  noteEvent(s,'Нашли опору · '+own.name)
}
function changeGuide(s,how){
  free(s);need(!s.replaced&&['share','leave','death'].includes(how))
  const privateRows=s.sheets['Тихон'].filter(n=>!s.book.some(m=>m.id===n.id)&&!s.faded[n.id])
  if(how==='share')for(const n of privateRows)receive(s,n,'Передача перед уходом')
  s.losses.push({t:s.t,how,saved:how==='share'?privateRows.length:0,lost:how==='share'?0:privateRows.length})
  s.sheets['Тихон']=[];s.replaced=true
  noteEvent(s,(how==='death'?'Гибель проводника. ':'Смена проводника. ')+'Яра приняла переданные копии. Личный лист начала заново.')
}
// Advancing an expedition never rewrites an observation. Surface damage is
// separately tracked, including for undelivered paper.
function depart(s,days,medium){
  free(s)
  need([1,30,365,3650].includes(days)&&INKS[medium])
  need(s.pos===0,'Для следующего выхода вернитесь к старту')
  moveTime(s,0,INKS[medium][1]);archive(s)
  const before=fadedInBook(s)
  const severity={top:.02,middle:.16,deep:.46,limit:.82}[s.tier]
  for(const n of [...s.book,...Object.values(s.sheets).flat()]){
    if(s.faded[n.id]||n.foreign||s.coatings[n.id]==='spell'||s.coatings[n.id]===s.trip)continue
    s.coatings[n.id]=medium==='spell'?'spell':s.trip
    const cover=medium==='spell'?0:medium==='ink'?.12:1
    if(roll(s.seed,n.id,s.trip,'paper')<severity*cover)s.faded[n.id]=s.t
  }
  for(const [k,d] of Object.entries(s.picks))if(d.id&&s.faded[d.id])delete s.picks[k]
  moveTime(s,days*DAY);s.trip++;s.epoch++;s.ink=medium;s.retreat=[]
  documentPlace(s,0,CREW)
  noteEvent(s,'Следующий выход через '+days+' дн. Утрачено записей при подъёме · '+(fadedInBook(s)-before))
}
function taskCost(s,job,pair){
  const rate=JOBS[job][1]
  return {seconds:rate+(s.replaced?40:0)+(pair?50:0),coins:pair?5:3,
    risk:Math.round(clamp(.23+(s.conditions.dark?.12:0)+(s.conditions.tired?.08:0)-(pair?.16:0))*100)}
}
function sendTeam(s,job,k,pair,radio,problem='normal',alternative=''){
  free(s)
  need(!s.lost&&JOBS[job]&&['normal','late','missing','risk'].includes(problem))
  const g=terrain(s.map)
  const options=mouths(g,s.pos)
  need(options.some(q=>q.k===k))
  const cost=taskCost(s,job,pair)
  const ids=pair?[0,1]:[0]
  const start=s.t
  moveTime(s,Math.floor(cost.seconds/2),cost.coins)
  const eventRoll=roll(s.seed,s.trip,job,k,start,'delay')
  const result=problem==='risk'?eventRoll<cost.risk/200?'missing':eventRoll<cost.risk/100?'late':'normal':problem
  const team=ids.map(i=>person(s,i)[0])
  // Private note counts must not show up in the next public ids.
  s.patrolSerial=(s.patrolSerial||0)+1
  s.writing={pass:0,counts:{}}
  const previous=team.map(w=>s.sheets[w].length)
  const eye=observe(s,k,s.pos,['turn','hazard','bypass'].includes(job))
  const eyes=[eye]
  const write=()=>perceive(s,eyes.at(-1),ids,false)
  write()
  const extra=(kind,reason,data={})=>fact(s,team.at(-1),kind,k,reason,data,false)
  if(job==='bypass'){
    // Select a visible entrance. Its distant endpoint cannot guide the order.
    const optionsHere=options.filter(q=>q.k!==k)
    const alt=alternative?need(optionsHere.find(q=>q.k===alternative)):optionsHere.at(-1)
    if(alt){
      const otherEye=observe(s,alt.k,s.pos);eyes.push(otherEye);write()
      if(otherEye.state==='open')arrival(s,otherEye,ids,false)
      extra('trace',otherEye.state==='open'?
        'Второе устье вывело к знаку «'+otherEye.mark+'». Сверьте его с целью.':'Во втором устье путь преграждают плиты.')
    }else extra('trace','Другого устья у этой метки не видно.')
  }
  if(eye.state==='open')arrival(s,eye,ids,false)
  if(job==='branch'&&eye.state==='open'){
    const mouthsCount=mouths(g,other(g.edges[k],s.pos)).length
    extra('trace','Сосчитаны устья у знака «'+eye.mark+'» · '+mouthsCount+'. Без схемы за ними.')
  }
  if(job==='camp'&&eye.state==='open'){
    const tracks=roll(s.seed,s.epoch,k,'tracks')<.53
    extra('threat',tracks?'У кострища свежие следы. Стоянку проверить ещё раз.':'Следов у стоянки не видно в момент осмотра.',{mark:eye.mark,state:tracks?'tracks':'quiet'})
  }
  if(job==='evacuation'&&eye.state==='open'){
    const reverse=observe(s,k,other(g.edges[k],s.pos))
    eyes.push(reverse);write()
    extra('trace',k==='inner'?'На обратном уступе с носилками тесно.':'Оба направления отмечены. На повороте носилки развернули.',{evac:k!=='inner'})
  }
  if(job==='hazard')extra('threat',eye.state==='blocked'?'Свежий камнепад.':'Сухой скрежет у стены. Нужен дозор.',{state:'danger'})
  if(job==='missing'){
    extra('trace',eye.state==='blocked'?'Под осыпью торчит брошенная лямка. Причина ещё не ясна.':pair?'Из двух зарубок и следа носилок ясно, что отряд вынес раненого по другому ходу.':'Найдена зарубка отхода. Второй знак не удалось разобрать.',{resolved:pair&&eye.state==='open'})
  }
  if(pair&&job!=='missing')extra('trace','Передовая отдельно сверила метку и запомнила следы у входа.')
  const privateNotes=team.flatMap((w,i)=>s.sheets[w].slice(previous[i]))
  delete s.writing
  s.away={job,k,team,start,cost,radio,phase:result,eyes,privateNotes,sent:false,waiting:cost.seconds-Math.floor(cost.seconds/2)}
  noteEvent(s,'Поручение · '+JOBS[job][0]+'. '+team.join(' и ')+'. '+(result==='normal'?'Срок связи.':result==='late'?'Задержка.':'На связь не вышли.'))
}
function dispatchReport(s,via){
  const a=need(s.away)
  if(a.sent)return
  for(const n of a.privateNotes)receive(s,n,via)
  a.sent=true
  noteEvent(s,via+' · получено записей '+a.privateNotes.length)
}
function teamAction(s,action){
  const a=need(s.away)
  switch(action){
    case 'radio':need(a.phase!=='missing');a.radio=!a.radio;break
    case 'report':need(a.radio&&a.phase==='normal'&&!a.sent);dispatchReport(s,'Сигнал');break
    case 'wait':need(a.phase==='late');moveTime(s,180);a.phase='normal';noteEvent(s,'Спустя 180 с отозвались.');break
    case 'search':need(a.phase==='missing');moveTime(s,540,6);a.phase='normal';a.radio=false;noteEvent(s,'Поисковая пара нашла своих. Листы ещё в пути.');break
    case 'return':
    case 'silent':
      need(a.phase==='normal')
      moveTime(s,a.waiting)
      if(action==='return')dispatchReport(s,'При встрече')
      else noteEvent(s,'Проводник оставил свой лист у себя.')
      s.away=null
      break
    default:throw Error('Нет такого приказа')
  }
}
function pressure(s,key){
  free(s);need(Object.hasOwn(PRESSURES,key));s.conditions[key]=!s.conditions[key]
}
// All examples use the same commands as free play. The comparison rows are
// obtained by marching the same group under one changed condition each time.
function audition(s){
  const configs={base:'Без помех',...PRESSURES,all:'Всё сразу'}
  return Object.entries(configs).map(([key,title])=>{
    const test=setup({map:s.map,tier:s.tier,seed:s.seed,epoch:0})
    for(const k of Object.keys(PRESSURES))test.conditions[k]=key==='all'||key===k
    for(const k of ['inner','neck','west','east','neck','inner'])walk(test,k)
    return {title,key,crew:CREW.map(i=>{
      const {name}=ability(test,i)
      const list=test.sheets[name], roads=list.filter(n=>n.kind==='road')
      const errors=roads.map(n=>Math.abs(n.metres-terrain(test.map).edges[n.k].metres))
      return {name,count:roads.length,places:list.filter(n=>n.kind==='place').length,
        metres:roads.length?Math.round(errors.reduce((a,b)=>a+b,0)/roads.length):null}
    })}
  })
}

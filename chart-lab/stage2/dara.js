// Replaceable contract with the world, depth and story prototypes. Times are
// absolute game seconds from the common origin, separate from the notebook day.
const REQUEST={event_id:'dara-8-01',kind:'help_request',captain_id:'dara',party_id:'dara-party',messenger_id:'scout-1',level:8,last_known_place:'fork-8',delivered_at_place:'outpost',due_at_s:86400,observed_at_s:90000,delivered_at_s:108000,report:'Обратный путь перекрыт, нужна помощь'}
const SEARCH_PATHS={
 short:{name:'Короткий ход',seconds:3600,load:7200,claim:'В старом листе выведен к развилке. Не совпадает с недавним сообщением.'},
 oral:{name:'По словам раненого',seconds:7200,load:12600,claim:'Вторая арка или третья. Расположение нужно уточнить.'},
 relay:{name:'Дозорный обход',seconds:9900,load:10800,claim:'Сверка у чистильщиков и поиск маркировки за форпостом.'}
}
function startDara(event=REQUEST,window=25200){
  const e=copy(event),t=e.delivered_at_s
  need(e.kind==='help_request'&&e.event_id&&e.last_known_place&&e.delivered_at_place&&Number.isInteger(t)&&Number.isInteger(window)&&window>0&&Number.isInteger(e.observed_at_s)&&e.observed_at_s<=t&&Number.isInteger(e.due_at_s))
  const log=(source,at,received,reason,k,confidence)=>({source,at,received,reason,k,confidence})
  return {event:e,now:t,deadline:t+window,choice:null,resolution:null,location:e.delivered_at_place,teamFound:false,checked:[],blocked:[],away:null,records:[
    log('Свой лист',t-2*YEAR,t-2*YEAR,'Коротко под аркой до зарубки. Листу два года.','short','Старая дорога'),
    log('Чистильщики',t-3600,t-600,'Снята дорога до форпоста. Состояние ниже него на схеме не указано.','outpost','Проверено до форпоста'),
    log('Чистильщики',t-2700,t-600,'За первой аркой слышен обвал, место не сверено.','short','Предупреждение'),
    log('Раненый спутник',e.observed_at_s,t,'Шли за водой, обогнули плиту. Не помню, в какой арке поворот.','oral','Устно'),
    log('Посыльный',e.observed_at_s,t,e.report,e.last_known_place,'Просьба о помощи')
  ]}
}
function daraAppend(d,k,reason,at=d.now,source='Отряд'){
  d.records.push({source,at,received:d.now,reason,k,confidence:'Осмотр на месте'})
}
function daraEnd(d,outcome){
  d.resolution={event_id:d.event.event_id,resolved_at_s:d.now,outcome}
}
function daraPlans(d){
  return Object.entries(SEARCH_PATHS).map(([k,p])=>{
    const checked=d.checked.includes(k)
    const seconds=d.teamFound?p.load:p.seconds
    return {...p,k,checked,blocked:d.blocked.includes(k),seconds,
      estimate:seconds+(d.teamFound?0:p.load),margin:d.deadline-d.now-seconds-(d.teamFound?0:p.load)}
  })
}
function daraResult(s,k){
  if(k==='short')return s.hidden.variant==='B'?'open':'blocked'
  if(k==='oral')return s.hidden.variant==='C'?'blocked':'open'
  return 'open'
}
function daraStep(s,cmd,k){
  const d=need(s.dara)
  need(!d.resolution)
  if(cmd==='limit'){
    need(!d.choice&&[14400,21600,25200,36000].includes(k));d.deadline=d.now+k;return
  }
  if(!d.choice){
    need(['help','decline','ignore'].includes(cmd))
    d.choice={event_id:d.event.event_id,choice:cmd,decided_at_s:d.now,arrived_at_s:null}
    if(cmd==='ignore')d.now=d.deadline
    if(cmd!=='help')daraEnd(d,cmd==='ignore'?'unanswered':'declined')
    return
  }
  if(d.away){
    need(cmd==='receive')
    d.now+=1800
    const a=d.away
    daraAppend(d,a.k,a.text,a.at,'Передовая')
    ;(a.result==='open'?d.checked:d.blocked).push(a.k)
    d.away=null
    return
  }
  if(cmd==='cancel'){daraEnd(d,d.teamFound?'handoff_requested':'search_stopped');return}
  const p=need(daraPlans(d).find(q=>q.k===k&&!q.blocked))
  const result=daraResult(s,k)
  if(cmd==='scout'){
    need(!p.checked&&!d.teamFound)
    d.now+=1800
    d.away={k,result,at:d.now,text:result==='blocked'?'Поперёк лежат плиты.':'Повороты и выход к развилке сверены.'}
    return
  }
  need(cmd==='travel')
  if(result==='blocked'){
    d.now+=2400
    daraAppend(d,k,'Обвал, пришлось вернуться к последней метке.')
    d.blocked.push(k)
    return
  }
  const mistake=k==='oral'&&!p.checked
  d.now+=p.seconds+(mistake?3600:0)
  if(mistake)daraAppend(d,k,'Перепутали арки. Час на поиск зарубки.',d.now-p.seconds)
  if(!p.checked)d.checked.push(k)
  if(!d.teamFound){
    d.location=d.event.last_known_place
    d.choice.arrived_at_s=d.now
    daraAppend(d,k,'Подход к развилке нанесён по меткам.')
    if(d.now>d.deadline){daraEnd(d,'late_search');return}
    d.teamFound=true
    daraAppend(d,'dara','Нашли отряд. Для выноса раненого нужна обратная дорога.')
  }else{
    d.location=d.event.delivered_at_place
    daraAppend(d,k,'Перенесли раненого к форпосту. Замер выноса '+p.seconds+' с.')
    daraEnd(d,d.now<=d.deadline?'evacuated':'late_evacuation')
  }
}
function daraPublic(d,eyes=false){
  if(!d)return null
  return copy({...d,plans:daraPlans(d),away:d.away?(eyes?d.away:{k:d.away.k,at:d.away.at}):null})
}

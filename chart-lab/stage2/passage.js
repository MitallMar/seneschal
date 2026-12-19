const POLICIES={own:'Только свой проводник',crew:'Переданные листы',market:'Включая купленные'}
function gate(s,row,policy){
  const n=row.chosen
  if(row.stop)return 'Последний доклад о завале'
  if(row.disputed)return 'Нужно решение по спору'
  if(!row.age.fresh)return 'Нужна свежая проверка'
  if(n.state!=='open'||!n.to)return 'Нет сквозного замера'
  if(s.orders.some(o=>o.root===n.root&&o.fake))return 'Подделка'
  if(n.foreign&&policy!=='market')return 'Только чужая схема'
  if(policy==='own'&&!s.sheets[person(s,0)[0]].some(q=>q.root===n.root&&q.k===row.k&&q.state==='open'&&!s.faded[q.id]))
    return 'Новый проводник пути не знает'
  return ''
}
// Enumerate a bounded set of known, signed sequences. Never query geometry
// to validate them. An obstruction only becomes known at the step event.
function routes(s,policy=s.policy){
  if(s.lost)return []
  const start=surroundings(s,s.pos).place.name
  const rows=Object.values(collate(s))
  const variants=[]
  function append(name,path,visited){
    for(const row of rows){
      const n=row.chosen,reverse=n.to===name
      if(n.state!=='open'||!n.to||(!reverse&&n.from!==name))continue
      const goal=reverse?n.from:n.to
      if(visited.includes(goal))continue
      const line=[...path,{k:row.k,source:n.source,id:n.id,root:n.root,from:name,to:goal,reverse,metres:n.metres,reason:gate(s,row,policy)}]
      const metres=line.reduce((v,r)=>v+r.metres,0)
      const seconds=line.reduce((v,r)=>v+Math.ceil(r.metres*(s.conditions.rush?.78:1)*(1+s.cargo/100000+(s.wounded?.45:0))),0)
      const reason=line.find(r=>r.reason)?.reason||''
      variants.push({id:line.map(p=>p.k).join('.'),goal,line,metres,seconds,cost:line.length*2,reason})
      if(line.length<5)append(goal,line,[...visited,goal])
    }
  }
  append(start,[],[start])
  return variants.sort((a,b)=>a.seconds-b.seconds)
}
function startRoute(s,id){
  free(s)
  need(!s.lost)
  const target=need(routes(s).find(q=>q.id===id&&!q.reason),'Нет допуска по этим листам')
  need(s.coins>=target.cost)
  s.run={id:'charts-run-'+(s.receipts.length+1),target,index:0,paused:null,started:s.t,cash:s.coins}
  advance(s)
}
function receipt(s,run,stage,message,t,cash){
  const id=run.id+'-'+run.index+'-'+stage
  need(!s.receipts.some(r=>r.id===id),'Событие уже списано')
  const r={id,stage,from:t,to:s.t,coins:cash-s.coins,seconds:s.t-t,message}
  s.receipts.push(r)
}
function advance(s){
  const r=need(s.run)
  need(!r.paused)
  while(r.index<r.target.line.length){
    const step=r.target.line[r.index],t=s.t,cash=s.coins
    const here=surroundings(s,s.pos)
    if(!here.mouths.includes(step.k)||here.place.name!==step.from){
      moveTime(s,25)
      r.paused='wrong'
      receipt(s,r,'mark','Ожидаемая метка не найдена',t,cash)
      noteEvent(s,'Схема расходится с устьем. Нужна повторная привязка.')
      return
    }
    if(step.k==='inner'&&(s.cargo>=24000||s.wounded)&&r.helped!==r.index){
      r.paused='carry';break
    }
    const eye=walk(s,step.k,true)
    s.exposures++
    receipt(s,r,'step',ROUTES[step.k]+' · '+eye.reason,t,cash)
    r.index++
    if(eye.state==='blocked'||eye.to!==step.to){
      r.paused=eye.state==='blocked'?'blocked':'wrong'
      if(s.picks[step.k]?.mode!=='stop'){
        s.picks[step.k]={mode:'doubt',k:step.k,id:null,t:s.t,trip:s.trip}
        s.decisions.push(copy(s.picks[step.k]))
      }
      break
    }
    if(Math.abs(step.metres-eye.metres)>eye.metres*.20){r.paused='distance';break}

  }
  if(r.paused){
    noteEvent(s,'Переход прерван · '+PAUSES[r.paused])
  }else{
    noteEvent(s,'Дошли до цели · '+r.target.goal+'. Затрачено '+(s.t-r.started)+' с.')
    s.run=null
  }
}
const PAUSES={blocked:'Завал по ходу',wrong:'Не совпал ориентир',distance:'Длина отличается от ожидания',carry:'На уступе трудно нести груз или раненого'}
function resume(s,choice){
  const r=need(s.run)
  need(r.paused)
  if(choice==='manual'){s.run=null;noteEvent(s,'Управление возвращено капитану. Расходы сохранены.');return}
  const t=s.t,cash=s.coins
  if(r.paused==='carry'){
    need(['drop','assist'].includes(choice))
    const drop=choice==='drop'
    need(!drop||s.cargo>0)
    need(s.coins>=(r.target.line.length-r.index)*2+(!drop?3:0))
    moveTime(s,drop?(s.wounded?200:50):260,drop?0:3)
    if(drop)s.cargo=0
    r.helped=r.index
    receipt(s,r,'help',drop?'Груз оставлен. Учтён вынос раненого.':'Наняты носильщики.',t,cash)
  }else need(r.paused==='distance'&&choice==='accept')
  r.paused=null
  advance(s)
}

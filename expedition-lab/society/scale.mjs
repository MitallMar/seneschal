import {equipment,places,things,cap,docked,bag} from './common.mjs'
import {outlook} from './knowledge.mjs'
import {reserve} from './navigation.mjs'

export function fieldPeople(w,a){
  const passage=a.phase==='march'||a.phase==='back'
  const progress=passage?(w.t-a.since)/(a.at-a.since):null
  const pad=a.pad??0
  return a.members.map((id,k)=>{
    const p=w.people[id]
    const sick=p.fit>w.t
    const action=sick?'Ранение':a.phase==='jobs'?a.job:a.phase==='town'?'Отдых':
      a.phase==='camp'?'Стоянка':a.phase==='back'?'Подъём':passage?'Переход':
      a.stalled>w.t?'Спасение':a.phase==='distress'?'Эвакуация':
      id===a.leader?'Оценка пути':p.skill===2?'Охрана':p.skill===1?'Осмотр':
      a.collector===id?'Добыча':'Укладка'
    return {uid:p.uid,id,group:a.id,name:p.name,skill:p.skill,sick,action,progress,
      x:1.5+1.6*(k%3)+(a.collector===id?.45:0),y:1.5+pad*4+Math.floor(k/3)*1.5,
      item:{key:p.kit,name:equipment[p.skill]},badge:p.medal,
      cargo:a.bag.filter(l=>l.owner===id).map(l=>({...l,goods:things[places[l.i].kind].id}))}
  })
}
export function local(w,i){
  const list=w.active.map(id=>w.groups[id]).filter(a=>here(a)&&a.i===i)
  return {at_s:w.t*3600,place:places[i].id,actors:list.flatMap(a=>fieldPeople(w,a)),
    truth:structuredClone(w.sites[i]),events:structuredClone(w.events.filter(e=>e.i===i&&e.t===w.t))}
}
export function here(a){return ['site','distress','camp'].includes(a.phase)}

// A near worker and a far slot submit to one shared settlement, never to separate stocks.
export function duty(w,a,role,near){
  const offset=a.bag.length%a.members.length
  const preferred=role==='shield'?2:role==='tool'?5:null
  if(near){
    const people=fieldPeople(w,a)
    const p=people.find(p=>p.skill===preferred&&!p.sick)??people[offset]
    if(p.sick||!p.item.key)throw Error('Missing local participant')
    return p.id
  }
  return a.members.find(id=>w.people[id].skill===preferred&&w.people[id].fit<=w.t)??a.members[offset]
}
// Snapshot exposed to a captain or a future cartography UI. No links back to hidden state.
export function account(w,id){
  const a=w.groups[id],p=cap(w,a)
  if(!p)return {id,closed:true,log:structuredClone(a.log)}
  const known=[]
  for(let i=0;i<places.length;i++){
    if(!p.known[i])continue
    const m=p.book[i]
    const f=outlook(m,w.t,places[i].prior,w.c.fixed)
    known.push({i,id:places[i].id,name:places[i].name,clue:p.known[i]===1,tier:places[i].tier,
      kind:p.known[i]===1?null:places[i].kind,record:m?{...m}:null,forecast:m?f:null})
  }
  return {id,now:w.t,at_s:w.t*3600,leader:p.name,aim:p.aim,risk:p.risk,focus:a.focus,
    phase:a.phase,at:a.at,i:a.i,why:a.why,bag:bag(a),known,log:structuredClone(a.log),
    priorities:structuredClone(a.priorities),people:fieldPeople(w,a),
    visits:[...a.visits],h:docked(a)?0:w.t-a.left,
    reserve:here(a)?reserve(a.i,a.dose,w.t-a.left,0,0,a.skills.ward):null}
}

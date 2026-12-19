import {draw} from './common.mjs'

// A separate incident clock, in seconds since the rendezvous plan was recorded.
// 05-style exposure and route finding are external. The short relay times are a test input.
export const request={
  event_id:'dara-8-01',kind:'help_request',captain_id:'dara',party_id:'dara-party',
  messenger_id:'scout-1',level:8,last_known_place:'fork-8',delivered_at_place:'outpost',
  due_at_s:86400,observed_at_s:90000,delivered_at_s:108000,
  report:'Обратный путь перекрыт, нужна помощь'
}
export function cause(seed){
  return {blocked:draw(seed,0,11)<.55,relay:draw(seed,0,12)>.1,
    patrol:draw(seed,0,13)<.4,stock_s:draw(seed,0,14)>.5?90000:64800}
}
export const incident={blocked:true,relay:true,patrol:false,stock_s:64800}
export const H=3600
function integer(t){return Number.isSafeInteger(t)&&t>=0}
export function choose(input,choice,decided_at_s,arrived_at_s=null){
  if(!['help','decline','ignore'].includes(choice)||!integer(decided_at_s)||decided_at_s<input.delivered_at_s)
    throw Error('A decision needs a delivered report')
  if(choice==='help'?!integer(arrived_at_s)||arrived_at_s<=decided_at_s:arrived_at_s!==null)
    throw Error('Invalid assistance time')
  return {event_id:input.event_id,choice,decided_at_s,arrived_at_s}
}
export function timeline(input=request,condition=incident,answer=null){
  const m=structuredClone(input)
  const {blocked,relay,patrol,stock_s}=condition
  if(![m.due_at_s,m.observed_at_s,m.delivered_at_s,stock_s].every(integer)
    ||m.observed_at_s<m.due_at_s||m.delivered_at_s<m.observed_at_s||stock_s===0||
    m.kind!=='help_request'||m.messenger_id===m.captain_id)throw Error('Invalid report')
  if(answer){
    if(answer.event_id!==m.event_id||!blocked||!relay)throw Error('No matching request')
    answer=choose(m,answer.choice,answer.decided_at_s,answer.arrived_at_s)
  }
  const truth=[],messages=[]
  const event_id=m.event_id
  function fact(t,kind,where,who,text){truth.push({t,kind,where,who,text})}
  const group=m.party_id,scout=m.messenger_id,here=m.last_known_place,post=m.delivered_at_place
  const crisis=m.observed_at_s+stock_s
  const rescue=answer?.arrived_at_s??Infinity
  const backup=patrol&&relay?m.delivered_at_s+9*H:Infinity
  const first=Math.min(rescue,backup)
  let outcome,resolved_at_s
  if(!blocked){
    fact(m.due_at_s,'on_time',post,group,'Отряд вернулся к сроку')
    outcome='on_time';resolved_at_s=m.due_at_s
  }else{
    fact(m.due_at_s,'overdue',here,group,'Срок встречи прошёл')
    fact(m.observed_at_s,'blocked',here,scout,'Разведчик видит завал. Отряд ждёт у развилки')
    if(relay){
      fact(m.delivered_at_s,'delivered',post,scout,'Просьба доставлена на форпост')
      messages.push(m)
    }else fact(m.observed_at_s+H,'relay_failed',here,scout,'Выход вестового закрыт')
    // A patrol already on the way acts independently of the player's promise.
    if(first<=crisis){
      resolved_at_s=first
      outcome=backup<=rescue?'patrol_rescue':'player_rescue'
      fact(first,'rescued',here,group,backup<=rescue?'Вывела дежурная группа':'Помощь успела к отряду')
    }else{
      resolved_at_s=crisis
      outcome='withdrawal_with_injury'
      fact(crisis,'withdraw',here,group,'Запас времени исчерпан. Дара ведёт людей в обход, один ранен')
    }
    if(backup!==Infinity&&backup>resolved_at_s)fact(backup,'patrol_late',here,'world.patrol','Дозор видит следы ухода')
    if(answer){
      fact(answer.decided_at_s,'decision',post,'player',answer.choice)
      if(rescue!==Infinity&&outcome!=='player_rescue')fact(rescue,'late',here,'player','Группа уже ушла')
    }
  }
  const result={event_id,resolved_at_s,outcome}
  const home_s=resolved_at_s+(!blocked?0:outcome==='withdrawal_with_injury'?16:6)*H
  if(blocked)fact(home_s,'home',post,group,'Отряд достиг форпоста')
  // Seeing tracks is not proof of survival. Only direct assistance or a later witness confirms it.
  const learned_at_s=outcome==='player_rescue'?resolved_at_s:home_s+2*H
  messages.push({...result,kind:'outcome_report',learned_at_s})
  truth.sort((a,b)=>a.t-b.t)
  messages.sort((a,b)=>(a.learned_at_s??a.delivered_at_s)-(b.learned_at_s??b.delivered_at_s))
  return {input:m,truth,messages,decision:answer,result,home_s,learned_at_s,condition:{...condition}}
}
export function playerView(story,t){
  if(!integer(t))throw Error('Clock')
  const mail=story.messages.filter(m=>(m.learned_at_s??m.delivered_at_s)<=t)
  const decision=story.decision?.decided_at_s<=t?{...story.decision}:null
  if(decision && decision.arrived_at_s>t)decision.arrived_at_s=null
  const witnessed=story.truth.filter(e=>e.t<=t&&e.who==='player'&&e.kind==='late')
  return structuredClone({now_s:t,mail,decision,witnessed})
}
export function reality(story,t){
  const {input:m,condition:c,home_s,result}=story
  const resolved=t>=result.resolved_at_s
  const together=t>=home_s||!c.blocked||!c.relay||t<m.observed_at_s
  const main=t>=home_s?m.delivered_at_place:resolved?'return-8':m.last_known_place
  const messenger=together?main:t<m.delivered_at_s?'relay-8':m.delivered_at_place
  return {facts:story.truth.filter(e=>e.t<=t),outcome:resolved?{...result}:null,
    people:[m.captain_id,m.messenger_id,'world.dara.guard','world.dara.healer'].map(uid=>({
      uid,where:uid===m.messenger_id?messenger:main,
      injured:resolved&&uid==='world.dara.guard'&&result.outcome==='withdrawal_with_injury'}))}
}

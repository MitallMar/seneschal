'use strict'
// Часы принадлежат источнику события. Здесь только проверка, решение и доступная роль.
const choices=['help','decline','ignore']
const second=t=>Number.isSafeInteger(t)&&t>=0
const check=(x,reason)=>{if(!x)throw new Error(reason)}
function verify(m){
  check(m?.kind==='help_request'&&m.captain_id==='dara'&&m.level===8,'Чужая просьба')
  for(const key of ['event_id','messenger_id','party_id','last_known_place','delivered_at_place','report'])
    check(typeof m[key]==='string'&&m[key].trim(),'В просьбе отсутствует '+key)
  check(second(m.due_at_s)&&second(m.observed_at_s)&&
    (m.delivered_at_s===null||(second(m.delivered_at_s)&&m.delivered_at_s>=m.observed_at_s)),'Доставка раньше наблюдения')
}
function hear(m,at,place){
  check(second(at),'Нет времени наблюдателя')
  if(!m)return null
  verify(m)
  if(place!==m.delivered_at_place||m.delivered_at_s===null||at<m.delivered_at_s)return null
  return {...m}
}
function decide(m,choice,at,place){
  check(hear(m,at,place)&&choices.includes(choice),'Недоступное решение')
  return {event_id:m.event_id,choice,decided_at_s:at,arrived_at_s:null}
}
function arrival(d,eventId,at){
  check(d?.event_id===eventId&&d.choice==='help'&&d.arrived_at_s===null&&
    second(d.decided_at_s)&&second(at)&&at>=d.decided_at_s,'Прибытие невозможно')
  return {...d,arrived_at_s:at}
}
function verifyResponse(m,d,result,learned){
  verify(m)
  check(m.delivered_at_s!==null&&d?.event_id===m.event_id&&result?.event_id===m.event_id,'Разные события')
  check(choices.includes(d.choice)&&second(d.decided_at_s)&&d.decided_at_s>=m.delivered_at_s,'Ответ до доставки')
  if(d.arrived_at_s!==null)check(d.choice==='help'&&second(d.arrived_at_s)&&d.arrived_at_s>=d.decided_at_s,'Ошибка прибытия')
  check(second(result.resolved_at_s)&&result.resolved_at_s>=m.observed_at_s&&typeof result.outcome==='string'&&result.outcome.trim(),'Неверный исход')
  check(learned===null||second(learned)&&learned>=result.resolved_at_s&&learned>=d.decided_at_s,'Знание из будущего')
  if(result.outcome==='together') check(d.choice==='help'&&d.arrived_at_s!==null&&d.arrived_at_s<=result.resolved_at_s,'Нельзя приписать себе спасение')
}
// Эта проекция передаётся читателю. Полные записи нужны только для сверки.
function known(m,d,result,learned,at,place){
  check(second(at),'Нет времени наблюдателя')
  if(!m)return null
  verify(m)
  if(m.delivered_at_s===null||at<m.delivered_at_s)return null
  if(!d||at<d.decided_at_s){
    const report=hear(m,at,place)
    return report?{report}:null
  }
  check(d.event_id===m.event_id&&choices.includes(d.choice)&&second(d.decided_at_s)&&d.decided_at_s>=m.delivered_at_s,'Чужой ответ')
  const seen={report:{...m},decision:{...d,arrived_at_s:d.arrived_at_s!==null&&d.arrived_at_s<=at?d.arrived_at_s:null}}
  if(!result)return seen
  verifyResponse(m,d,result,learned)
  if(learned!==null&&at>=learned){
    seen.news={learned_at_s:learned,outcome:result.outcome}
    if(seen.decision.arrived_at_s!==null)
      seen.news.late=d.arrived_at_s>result.resolved_at_s
  }
  return seen
}
module.exports={hear,decide,arrival,verifyResponse,known}

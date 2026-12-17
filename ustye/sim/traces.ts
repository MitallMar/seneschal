import type { Danger, Echo, Journey, State, Trace, Trial } from './types'
import { folk } from './data'
import { shortDate, team } from './core'

// The visible chronology in the book is the source of truth. No tick or hidden draw.
// A trace is picked up on departure. A concurrent arrival cannot change the trip.
export function leaveTrace(j:Journey,o:Trial):Trace|undefined{
  if(j.route<2||o.kind==='lost')return
  const mark=(code:Trace['code'],duration:number):Trace=>({code,team:j.team,route:j.route,turn:j.due,expires:j.due+duration})
  if(j.order==='press')return mark('noise',2)
  if(o.kind==='loss'||o.kind==='wound')return mark('pack',1)
  if(o.kind==='empty')return
  if(j.order==='seek')return mark('marks',2)
  if(j.supply.includes('rope'))return mark('rope',1)
}
export function traceAt(s:State,route:number){
  const events=s.tales.filter(x=>x.route===route&&x.turn<s.t)
  const n=events.at(-1)?.turn
  // If several returns happened together, loud extraction wins over useful markings.
  const rank={noise:4,marks:3,rope:2,pack:1}
  return events.flatMap(x=>x.turn===n&&x.left&&x.left.expires>=s.t?[x.left]:[])
    .sort((a,b)=>rank[b.code]-rank[a.code]||a.team-b.team)[0] as Trace|undefined
}
export function traceFor(s:State,route:number,via:number){
  return [route,via].flatMap(id=>{
    if(id<2)return []
    const x=traceAt(s,id)
    return x&&(x.code!=='pack'||id===route)?[x]:[]
  })
}
export const traceLabel={marks:'Насечки разведчиков',rope:'Вбитые крючья',noise:'Разбуженные гнёзда',pack:'Брошенные тюки'}
export function traceRule(a:Pick<Trace,'code'>){
  switch(a.code){
    case 'marks':return 'При потере пути +2 другой группе, +1 своим.'
    case 'rope':return 'Если встреча осложняет вынос, крючья дают +1.'
    case 'noise':return 'При угрозе защите ещё −1. С печатью без штрафа.'
    case 'pack':return 'Заход налегке вернёт товар на 100 при успехе на этом же участке.'
  }
}
export function trailNotes(s:State,x:Trace){
  return traceLabel[x.code]+' · отряд «'+team(s,x.team).name+'» · до '+shortDate(Math.min(x.expires,8))+' включительно. '+traceRule(x)
}
export function trailBenefit(j:Journey,x:Trace,d:Danger){
  if(x.code==='marks'&&d.mod[0]<0)return {axis:0,n:x.team===j.team?1:2}
  if(x.code==='rope'&&d.mod[2]<0)return {axis:2,n:1}
  if(x.code==='noise'&&d.mod[1]<0&&!j.supply.includes('seal'))return {axis:1,n:-1}
}
export const recovered=(j:Journey)=>j.order==='light'&&j.trails.some(x=>x.code==='pack'&&j.route===x.route)?100:0
export function echoOf(s:State,route:number,lead:number,via:number):Echo|undefined{
  if(route!==7)return
  const last=s.tales.filter(x=>x.route===7&&x.turn<s.t&&x.result.kind!=='lost').at(-1)
  if(!last)return
  const different=last.via!==via
  const move=different?'cross':lead===last.lead?'repeat':'answer'
  const card:Danger=move==='repeat'?
    {code:'echo',name:'Двойник старшего',text:'От воды отозвался голос старшего. Ещё два таких оклика, и связка разойдётся по разным ходам.',mod:[-3,-2,-1],loot:-50,clue:'Повторили и подход, и старшего.'}:
    move==='answer'?
    {code:'reply',name:'Чужой оклик',text:'От воды шла прежняя команда. Новый старший дал другой знак. Под камнем коротко звякнуло.',mod:[0,-1,0],loot:50,clue:'На знакомом подходе сменили старшего.'}:
    {code:'cross',name:'Голос на том берегу',text:'В отражении виден старый вход. По нему угадали, куда вода убрала наружный косяк.',mod:[1,0,1],loot:100,clue:'Зашли с другой стороны.'}
  return {turn:last.turn,team:last.team,lead:last.lead,move,card}
}
export function echoRule(x:Echo){
  const prior='У воды остался голос старшего. '+folk(x.lead).n+' · '+shortDate(x.turn)+'. '
  return prior+x.card.clue+' Две встречи из десяти — «'+x.card.name+'».'
}

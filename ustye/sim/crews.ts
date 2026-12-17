import type { Journey, Maneuver, State, Tactic, Team } from './types'
import { levels } from './data'
import { activeFolk, book, requireThat, idle, teamLink } from './core'

interface Training {
  name:string
  leader:string
  steps:[string,string,string]
}
export const methods:Record<Tactic,Training>={
  relay:{name:'Перехват',leader:'Не бросаем своих.',
    steps:['При нехватке от 2 добавляют 1 к слабейшему навыку.',
      'Помогают и при нехватке 1.',
      'В большой беде, когда не хватает 3 и более, добавляют 2.']},
  pack:{name:'Вторая ходка',leader:'Нести есть кому.',
    steps:['Ещё 50 товара при полной удаче на промысле или до отказа, если нет соперников.',
      'Могут принести лишние 50 и с занятой жилы.',
      'До 100 дополнительного товара.']},
  mentor:{name:'Старший рядом',leader:'Вниз спускаются вместе, наверх учатся вести по одному.',
    steps:['Младший по уровню получает ещё 3 опыта, если отряд вернулся вовремя.',
      'После такого возвращения ещё +1 к сыгранности каждой пары.',
      'По 2 опыта остальным участникам выхода в придачу к награде младшему.']}
}
export const methodIds=Object.keys(methods) as Tactic[]
export const grades=[0,6,14,24]
export const crewRank=(g:Team)=>grades.filter(n=>g.fame>=n).length
export const eligible=(g:Team)=>!g.gone&&g.type==='house'&&!g.tactic&&crewRank(g)>1
export const practiced=(g:Team,ids:number[])=>ids.filter(id=>g.joint[id]>=2)
export function method(g:Team,ids:number[]):Maneuver|undefined{
  if(!g.tactic||practiced(g,ids).length<2)return
  return {type:g.tactic,rank:crewRank(g)}
}
export function specializeCrew(s:State,g:Team,type:Tactic){
  requireThat(eligible(g),'Свой отряд выбирает один приём начиная со II ступени.')
  requireThat(idle(g),'Старший ещё не вернулся в стан.')
  requireThat(Object.hasOwn(methods,type),'Неизвестный приём отряда.')
  g.tactic=type
  const working=method(g,activeFolk(s,g).map(p=>p.id))
  book(s,'people','up','«'+g.name+'» · '+methods[type].name,working?methods[type].steps[0]:
    'Приём требует двух искателей, знающих общее дело. Помогут совместные упражнения.',teamLink(g))
}
export function improveCrew(s:State,g:Team,ids:number[],xp:number,training=false){
  if(ids.length<2)return
  const old=crewRank(g)
  g.fame+=xp
  for(const id of ids)g.joint[id]=(g.joint[id]||0)+(training?2:1)
  const next=crewRank(g)
  if(next>old){
    if(g.type!=='house'&&!g.tactic)g.tactic=g.members.includes(16)?'relay':'pack'
    const line=g.tactic?methods[g.tactic].name+'. '+methods[g.tactic].steps[next-2]:'Можно выбрать приём для всего отряда.'
    book(s,'people','up','«'+g.name+'» · ступень '+levels[next],line,teamLink(g))
  }
}
export function protect(art:Maneuver|undefined,gap:number){
  if(art?.type!=='relay'||gap>=(art.rank>=3?0:-1))return 0
  return art.rank===4&&gap<=-3?2:1
}
export function addLoad(j:Journey){
  const a=j.art
  return a?.type==='pack'&&(j.order==='work'||j.order==='press')&&(!j.caution||a.rank>=3)?a.rank===4?100:50:0
}
export function lesson(j:Journey,id:number,trainee:number){
  return j.art?.type==='mentor'?id===trainee?3:j.art.rank>=4?2:0:0
}

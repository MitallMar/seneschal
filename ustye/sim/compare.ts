import type { State, Team, Cmd, Preview, Good } from './types'
import { folk, levels } from './data'
import { activeFolk, bench, did, freeCash, gear, idle, meetLeft, person, team, workers } from './core'
import { freeDay } from './master'
import { applyPlan } from './game'
import { preview, quality } from './forecast'
import { fresh } from './maze'
import { supply } from './town'
import { sell, wares } from './shops'

export type ChangeGroup='shelf'|'order'|'crew'|'aid'
export interface PlanOption {
  title:string
  details:string
  commands:Cmd[]
  group:ChangeGroup
  view:Preview
  fee:number
  visit:number
  item?:Good
}
export function readyAs(g:Team,choice:Team):Team {
  return {...g,route:choice.route,order:choice.order,via:choice.via,backup:choice.backup}
}
// Counterfactuals use exactly the same published projection as dispatch planning.
// There is deliberately no access to the actual card draw.
export function compare(s:State,choice:Team,takeOff=-1){
  const before=preview(s,choice)
  const list:PlanOption[]=[]
  const id=choice.id
  function test(group:ChangeGroup,title:string,details:string,commands:Cmd[],item?:Good){
    let temp
    try{temp=applyPlan(s,commands)}
    catch{return}
    const g=team(temp,id)
    if(!g||g.gone)return
    const view=preview(temp,readyAs(g,choice))
    if(view.hold)return
    const fee=freeCash(s)-freeCash(temp)
    const visit=meetLeft(s)-meetLeft(temp)
    list.push({group,title,details,commands,item,view,fee,visit})
  }
  if(choice.active){
    if(!choice.active.aid){
      const picks=['Уточнить обход','Усилить печать','Второй трос','Послать чистильщиков']
      picks.forEach((name,n)=>test('aid',name,n===3?'Быстрый вынос при потере связи':'Гонец к отряду',['signal.'+id+'.'+n]))
    }
    return {before,list,carried:[]}
  }
  const picked=gear(s,choice)
  if(!idle(choice)||before.hold)return {before,list,carried:picked}
  const own=choice.type!=='free'
  const out=picked.find(x=>x.id===takeOff&&!x.shared)
  const prefix=out?['equip.'+out.id+'.store']:[]
  const swap=out?'Вернуть «'+wares[out.good].n+'» и ':''
  if(own&&(!out||out.owner===id)&&picked.length-prefix.length<3){
    for(const x of s.kit.filter(a=>a.owner==null)){
      test('shelf',wares[x.good].n+' '+levels[x.quality],swap+'взять из кладовой · '+x.left+' вых.',
        [...prefix,'equip.'+x.id+'.'+id],x.good)
    }
    for(const good of sell){
      const offer=supply(s,good)
      test('order',wares[good].n+' '+levels[offer.quality],swap+(offer.home?'заказать в стане':'привезти')+' · '+offer.max+' вых.',
        [...prefix,'buy.'+good+'.'+id],good)
    }
  }
  const path=s.routes[choice.route]
  if(freeDay(s)){
    const per='Личный день месяца · '
    test('crew','Дежурство у карты',per+'закрепить целевой участок',['day.ink.'+choice.route])
    test('crew','Вечер за одним столом',per+'отдых и сыгранность',['day.word.'+id])
    for(const x of picked)test('crew','Подгонка · '+wares[x.good].n,per+'качество и срок службы',['day.craft.'+x.id],x.good)
  }
  if(!fresh(s,path))test('crew','Сверить лист','Записать свежие сведения.',['survey.'+choice.route])
  if(choice.type==='house'){
    for(const p of bench(s))if(!p.injured)test('crew','Позвать · '+s.names[p.id],'Присоединится к отряду из резерва.',['move.'+p.id+'.'+id])
    if(choice.members.length<8)for(const p of s.folks.filter(p=>p.status==='loose')){
      test('crew','Нанять · '+s.names[p.id],folk(p.id).job+'. Подписать и ввести в состав.',['hire.'+p.id,'move.'+p.id+'.'+id])
    }
    for(const p of activeFolk(s,choice))if(p.id!==choice.lead){
      const length=list.length
      test('crew','Сменить старшего · '+s.names[p.id],'Примет руководство.',['lead.'+id+'.'+p.id])
      if(list.length===length)continue
      const x=list.at(-1)!
      if(x.view.stop===before.stop&&x.view.job.forecast.every((n,i)=>n===before.job.forecast[i]))list.pop()
    }
  }
  for(const p of workers(s,choice)){
    const name=s.names[p.id]
    if(p.pull||p.fatigue||p.injured)test('crew','Лекарь · '+name,'Снимет усталость и часть тяги.',['healer.'+p.id])
    if(!own||p.injured)continue
    if(quality(p)<p.craft)test('crew','Починить · '+name,'Личный комплект до полной прочности.',['armor.'+p.id+'.repair'])
    if(!did(s,'teach'+p.id)&&person(s,p.id).level<8)test('crew','Урок · '+name,'Индивидуально с наставником.',['tutor.'+p.id+'.'+p.focus])
  }
  return {before,list,carried:picked}
}

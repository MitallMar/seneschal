// The same commands as the clicked control, on a private copy. No end-of-turn
// resolution: only immediate changes and the public distribution are shown.
import type { State, Reputation } from '../sim/types'
import { freeCash, meetLeft, person, plus, sum } from '../sim/core'
import { repNames } from '../sim/data'
import { applyPlan } from '../sim/game'
import { ledger, lineUp } from '../sim/travel'
import { upkeep } from '../sim/town'
import { mail } from '../sim/stories'
import { requests } from '../sim/contracts'
import { actionName } from './action'
import { B, aside, chip, modal, note, split, sub } from './common'
import { evaluation } from './compare'
import { rosterChoice } from './fitting'
import { makeOrders } from './route'
import { s, ui, figures, routes, selected, run, top, openDialog, fetchOption, storeOption } from './state'

let pending=''
let sheet=''
export function checking(){
  const setting=fetchOption('explain')
  if(setting)return setting==='yes'
  return !!run.school&&!run.school.off&&!run.school.folded&&s.t<3
}
export function toggleChecking(){storeOption('explain',checking()?'no':'yes')}
function commands(key:string){
  const [op,v]=key.split(':')
  if(op==='do')return [v]
  if(op==='form')return ['form.'+ui.reserve.join('.')]
  if(op==='assign'&&selected())return makeOrders(selected()!)
  if(op==='roster')return rosterChoice(v)?.commands
  if(op==='fit'){
    const [id,drop,index]=v.split('.').map(Number)
    return evaluation(id,drop).list[index]?.commands
  }
}
function changes(before:State,after:State){
  const out:string[]=[]
  for(const p of before.folks){
    const q=person(after,p.id)
    const fields=(['fatigue','mood','pull','injured'] as const).map((k,i)=>p[k]===q[k]?'':[
      'усталость','настроение','тяга','лечение, декад'
    ][i]+' '+p[k]+' → '+q[k]).filter(Boolean)
    if(fields.length)out.push('<b>'+s.names[p.id]+'</b> · '+fields.join(', '))
  }
  for(const k of Object.keys(repNames) as (keyof Reputation)[]){
    const d=after.trust[k]-before.trust[k]
    if(d)out.push('Доверие · '+repNames[k]+' '+plus(d))
  }
  return out.length?sub('Кого коснётся')+out.map(note).join(''):''
}
function reason(after:State,list:string[]){
  const [op,a,b]=list[0].split('.')
  if(op==='reply')return mail.find(x=>x.id===a)?.list.find(x=>x.id===b)?.impact
  if(op==='agree'){
    const r=requests.find(x=>x.id===a)!
    return r.check+' · нужно '+r.goal+'. В кассу +'+r.price+' при выполнении. Иначе −'+r.penalty+' и −3 доверия гильдии. Взнос считают отдельно.'
  }
  if(op==='day')return after.master.days.at(-1)?.text+' День месяца будет занят. Приказ отряду сохраняется.'
  if(op==='loan')return 'Серебро получите сейчас. До ледостава верните '+(+a+1)+' с платой за аванс. Взнос не изменится.'
  if(op==='hire'&&list.length===1)return 'Новичок будет в резерве. Выберите отряд, чтобы он вышел на промысел.'
  if(op==='equip')return 'Перекладываем свою вещь бесплатно. Срок службы уменьшится только при выходе.'
  if(op==='buy')return 'Оплата сразу. '+(b==='store'?'Из кладовой вещь нужно ещё выдать.':'Вещь сразу получит отряд.')
  return after.records.slice(s.records.length).at(-1)?.text
}
function receipt(list:string[],after:State){
  const before=figures,rows=lineUp(after),now=ledger(after,rows)
  const change=(title:string,left:number,right:number)=>split(title,'<b>'+left+' → '+right+'</b>','fact')
  const delta=after.cash-s.cash
  const cost=upkeep(after)
  const impact=reason(after,list)
  const spare=now.free-cost
  const programs=rows.map(({g,view:v})=>{
    const old=routes.find(a=>a.g.id===g.id)?.view
    const status=(q:typeof v)=>q.stop||q.hold||'успех '+q.clear+'% · срыв '+q.injured+'% · '+q.job.forecast.join(' / ')
    if(old&&status(old)===status(v)&&old.job.route===v.job.route&&old.job.order===v.job.order)return ''
    return sub(g.name,'Путь / Защита / Вынос')+
      (old?note('Было · '+status(old)):'')+note('Станет · '+status(v))
  }).join('')
  const visits=after.master.sessions-s.master.sessions
  const today=after.master.days.length-s.master.days.length
  const xp=sum(after.master.history.map(h=>h.value))-sum(s.master.history.map(h=>h.value))
  return `<div class="order-check">
    <div class="row wraps">${chip('Касса '+plus(delta),delta<0?'amber':'ok')}${chip('Встреч · '+visits)}${today?chip('1 личный день','amber'):''}${xp?chip('Опыт +'+xp,'ok'):''}</div>
    ${impact?note(impact):''}
    ${change('В кассе',s.cash,after.cash)}
    ${s.debt!==after.debt?change('Долг',s.debt,after.debt):''}
    ${freeCash(after)!==after.cash||freeCash(s)!==s.cash?change('Свободно',freeCash(s),freeCash(after)):''}
    ${change('Содержание за декаду',upkeep(s),cost)}
    ${change('Осталось встреч',meetLeft(s),meetLeft(after))}
    ${s.master.points!==after.master.points?change('Очки старшины',s.master.points,after.master.points):''}
    ${now.fees||before.fees?change('Припасы',before.fees,now.fees):''}
    ${now.free<0?aside('На отправку не хватит '+(-now.free)+'. Пересмотрите приказ или откройте «Счета» для аванса.','warn'):
      spare<0?aside('Если не будет выручки, на содержание не хватит '+(-spare)+'.','warn'):note('Останется сверх залога, припасов и содержания · '+spare+'.')}
    ${programs}
    ${sub('По всем подтверждённым маршрутам')}
    ${change('Ожидаемый товар',Math.round(before.likely),Math.round(now.likely))}
    ${change('Доля кассы до расходов ≈',Math.round(before.likely*.06),Math.round(now.likely*.06))}
    ${change('Взнос этой барки ≈',Math.round(before.likely/25),Math.round(now.likely/25))}
    ${changes(s,after)}
    ${note('Учтены только указанные выше изменения. До печати можно отменить приказ. Показ расчёта настраивается в меню игры.')}
  </div>`
}
export function inspectOrder(key:string,practice=false){
  if(ui.page!=='game'||!practice&&!checking())return false
  const list=commands(practice?'do:loan.5':key)
  if(!list?.length)return false
  const after=applyPlan(s,list)
  pending=key
  sheet=modal(practice?'Проба на полях · без записи':'Перед приказом · пока ничего не потрачено',
    list.map(cmd=>actionName(s,cmd)).join(' · '),receipt(list,after),
    practice?B('close','Закрыть без займа','btn primary'):
      B('close','Вернуться','btn soft')+B('commitOrder','Подтвердить приказ','btn primary'),'medium')
  openDialog('intent')
  return true
}
export function confirmOrder(){
  if(top()!=='intent'||!pending)throw Error('Выберите приказ заново.')
  ui.modals.pop()
  const key=pending
  pending=''
  return key
}
export const orderSheet=()=>sheet

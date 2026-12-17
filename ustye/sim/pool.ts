import type { Good, PooledOrder, State, Team } from './types'
import { activeFolk, book, gear, idle, meeting, meetLeft, person, remember,
  requireThat, sum, team } from './core'
import { pocket } from './wallets'
import { levels } from './data'
import { sell, wares } from './shops'
import { makeKit, supply } from './town'

export const poolAt=(s:State,g:Team)=>s.pools.find(x=>x.team===g.id)
export const sharedKit=(s:State,g:Team)=>gear(s,g).find(x=>x.shared)
export const walletFloor=10
export const willing=(s:State,g:Team)=>activeFolk(s,g).filter(p=>
  p.tours>0&&p.mood>=30&&!p.debt&&p.money>walletFloor).sort((a,b)=>b.money-a.money||a.id-b.id)
export function poolOptions(g:Team):Good[]{
  if(g.type==='house')return sell
  const preferences:Good[]=g.members.includes(16)?['seal','iron']:g.members.includes(28)?['case','cloak']:['rope','tea']
  return preferences.slice(0,g.type==='guest'?2:1)
}
// Everyone pays the same, with the richest covering any extra coppers. A new
// recruit cannot be used to drain a signing bonus. Nobody pays while injured.
export function shares(s:State,g:Team,cost:number){
  const payers=willing(s,g).slice(0,cost)
  while(payers.length>=2){
    const charge=Math.floor(cost/payers.length)
    const list=payers.map((p,i)=>{
      const paid=charge+Number(i<cost%payers.length)
      return {id:p.id,paid,left:p.money-paid}
    })
    if(list.every(f=>f.left>=walletFloor))return list
    payers.pop()
  }
  return []
}
export function quotePool(s:State,g:Team,good:Good,repeat=false){
  const a=supply(s,good),fees=shares(s,g,a.price),k=gear(s,g)
  const issue=g.gone?'Отряд распущен.':
    !idle(g)?'Отряда нет на поверхности.':
    !repeat&&poolAt(s,g)?'В этом сезоне уговор уже есть.':
    !g.gross?'Нужна хотя бы одна продажа отряда.':
    !repeat&&!poolOptions(g).includes(good)?'Старший не согласен на этот заказ.':
    !a.home?'Только у местного мастера.':
    k.some(x=>x.good===good)?'Такая вещь уже есть.':
    k.length>=3?'У отряда все три места заняты.':
    !fees.length?'Хотя бы двое должны согласиться и сохранить по '+walletFloor+' мон. после уплаты.':
    a.reason||(!repeat&&meetLeft(s)<=0?'На этой декаде нет свободных встреч.':'')
  return {...a,good,fees,issue}
}
function purchase(s:State,g:Team,p:PooledOrder,bid:ReturnType<typeof quotePool>){
  requireThat(!bid.issue,bid.issue)
  requireThat(sum(bid.fees.map(x=>x.paid))===bid.price,'Взносы не покрывают заказ.')
  const good=p.good,name=wares[good].n
  for(const x of bid.fees){
    const payer=person(s,x.id)
    pocket(s,payer,-x.paid,'pool',g.id)
    remember(s,payer,'Складчина на «'+name+'» · внесено '+x.paid+' мон.')
  }
  const made=makeKit(s,good,g.id,bid,true)
  const {price,quality,fees}=bid
  p.history.push({turn:s.t,serial:made.id,quality,life:made.max,price,fees})
  book(s,'town','up','«'+g.name+'» · '+(p.history.length===1?'общий заказ':'обновили снаряжение'),
    name+' '+levels[quality]+' на '+made.max+' вых. Из личных денег отряда '+price+' мон. Место у мастера занято.','pool.'+g.id)
}
export function joinPool(s:State,g:Team,good:Good){
  requireThat(sell.includes(good),'Такой вещи нет в заказной книге.')
  const bid=quotePool(s,g,good)
  requireThat(!bid.issue,bid.issue)
  meeting(s)
  const contract:PooledOrder={team:g.id,good,start:s.t,paused:false,history:[]}
  purchase(s,g,contract,bid)
  s.pools.push(contract)
}
export function pauseOrder(s:State,g:Team){
  const contract=poolAt(s,g)
  requireThat(contract,'Совместного заказа ещё нет.')
  contract.paused=!contract.paused
  book(s,'town','note','«'+g.name+'» · складчина',contract.paused?'Замены пока не заказывают. Вещь осталась у отряда.':
    'Со следующей декады снова заказывают замену по мере износа.','pool.'+g.id)
}
export function fillOrders(s:State){
  // Signed order determines priority across crews. This is called after the
  // public counters reopen and before free parties form their own plans.
  for(const contract of s.pools){
    const g=team(s,contract.team)
    if(contract.paused||!idle(g)||sharedKit(s,g)||contract.history.at(-1)?.turn===s.t)continue
    const bid=quotePool(s,g,contract.good,true)
    if(bid.issue){
      book(s,'town','down','«'+g.name+'» · остались без замены',
        wares[contract.good].n+'. '+bid.issue+' Попробуют через декаду.','pool.'+g.id)
    }else purchase(s,g,contract,bid)
  }
}

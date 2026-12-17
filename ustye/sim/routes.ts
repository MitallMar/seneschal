import type { Order, State, Team } from './types'
import { crews, freeCash, idle } from './core'
import { atlas, longRoute } from './maze'
import { offerCost } from './people'
import { chance } from './forecast'
import { ledger, lineUp } from './travel'

export const canPlan=(s:State)=>crews(s).filter(g=>idle(g)&&!g.agency)
export const workModes=(g:Team):Order[]=>g.type==='house'?['work','light','seek','press']:['work','light','seek']
export const simpleOrder=(g:Team,order?:Order):Order=>workModes(g).includes(order||g.order)?order||g.order:'work'
export const routeChoice=(g:Team,route:number,order:Order):Team=>({...g,order,route,
  via:g.route===route?g.via:-1,backup:g.route===route&&longRoute(route)&&g.backup&&g.type!=='free'})

// Rebuild the other dispatches as well. A second party may join a rival vein,
// change the buyer's price, or leave the finishing counter for a later group.
export function effectOf(s:State,choice:Team){
  const g=s.teams[choice.id]
  if(!g||g.gone||!idle(g)||g.agency||s.end)return
  const charge=g.type==='free'&&(g.route!==choice.route||g.order!==choice.order)?offerCost(s,g,choice.route):0
  const sim:State={...s,teams:s.teams.map(x=>x.id===choice.id?choice:x)}
  const list=lineUp(sim)
  const row=list.find(r=>r.g.id===choice.id)!
  const f=ledger(sim,list)
  const blocked=f.fees+charge-freeCash(sim)
  const stats=row.view
  const expected=row.due?row.money:stats.stop||stats.hold?0:chance(sim,stats.job)
  return {view:stats,due:row.due,levy:expected/25,total:f.likely/25,ok:f.dist.ok,charge,blocked,fees:f.fees}
}
export function otherRoutes(s:State,g:Team,order?:Order){
  const use=simpleOrder(g,order)
  return atlas.filter(x=>s.routes[x.id].reveal&&!(s.t===8&&longRoute(x.id))).map(x=>{
    const route=x.id,plan=routeChoice(g,route,use)
    return {route,...effectOf(s,plan)!}
  })
}

import type { State } from './types'
import { completed, harmful } from './forecast'
import { sum, team } from './core'

// Read only closed accounts. Delayed expeditions belong to the day of settlement.
// Use the original captain on the field record even after a transfer or a death.
export function riverbook(s:State){
  return s.reports.map((r,t)=>{
    const previous=s.reports[t-1]
    const until=s.tales.filter(x=>x.turn<=t)
    const tales=until.filter(x=>x.turn===t)
    const boats=[...new Set(until.map(x=>x.team))].map(id=>{
      const all=until.filter(x=>x.team===id)
      const route=all.at(-1)!
      const active=route.turn===t
      return {id,name:team(s,id).name,lead:route.lead,index:s.tales.indexOf(route),active,route,
        days:all.length,wins:all.filter(y=>completed(y.result)).length,accidents:all.filter(y=>harmful(y.result)).length,
        total:sum(all.map(y=>y.receipt)),here:active?route.receipt:0}
    }).sort((a,b)=>b.total-a.total||b.here-a.here||a.id-b.id)
    const list=s.trades.filter(x=>x.turn===t)
    const received=sum(list.filter(x=>x.amount>0).map(x=>x.amount))
    const paid=-sum(list.filter(x=>x.amount<0).map(x=>x.amount))
    const loans=sum(list.filter(x=>x.account==='credit').map(x=>x.amount))
    const delivered=r.levy-(previous?.levy||0)
    return {r,t,boats,tales,delivered,received,paid,loans,
      wins:tales.filter(x=>completed(x.result)).length,
      falls:tales.filter(x=>harmful(x.result)).length,
      hurt:r.wounded-(previous?.wounded||0),dead:r.deaths-(previous?.deaths||0),
      gains:sum(tales.map(x=>x.extra)),leaks:sum(tales.map(x=>x.missed))}
  })
}
export type RiverDay=ReturnType<typeof riverbook>[number]

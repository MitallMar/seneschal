import type { State } from './types'
import type { Dispatch } from './travel'
import { has, mark, peak, sum } from './core'
import { completed, leakRisk } from './forecast'

export type Scale=State['policy']
interface Slice {
  volume:number
  probability:number
}
export function batchFees(s:State,policy=s.policy){
  const lease=has(s,'stall')==='franchise'?2:0
  const master=s.master.talent==='trade'?3:0
  const cart=peak(s,'market',2)?2:0
  const changer=policy==='now'?1:0
  return {lease,master,cart,changer,total:lease+master+cart-changer}
}
export const weighing=(policy:Scale)=>policy==='audit'?3:0

// What can be weighed at THIS barge only. Each arrival has independent named
// draws for the road and for the receipt. Weather is already known when due.
// A warehouse compensates the first shortage of the period before the split.
// Encode the available insurance bit in the low bit of each subtotal.
// Complexity is proportional to the range of sums, not 10^numberOfGroups.
export function receipt(s:State,arrivals:Dispatch[],policy=s.policy){
  const insured=peak(s,'market')
  const office=batchFees(s,policy)
  let bins=new Map<number,number>([[Number(insured),1]])
  let refining=0,hire=0,service=0,commission=0,missed=0
  const byGroup=new Map<number,number>()
  const forecast={...s,policy}
  for(const row of arrivals){
    if(!row.due)continue
    const trials=row.view.trials
    const chance=leakRisk(forecast,row.view.job)/100
    const extra=row.offer?.value||0
    const price=row.offer?.cost||0
    const next=new Map<number,number>()
    let value=0
    const credit=(n:number,p:number,gross:number)=>{
      if(p<=0)return
      next.set(n,(next.get(n)||0)+p)
      value+=p*gross
    }
    for(const trial of trials){
      const convert=completed(trial)&&trial.harvest>0
      const each=1/trials.length
      if(convert)refining+=price*each
      if(trial.harvest){
        service+=(office.total+office.changer)*each
        commission+=office.changer*each
      }
      if(trial.kind==='lost')hire+=(4+(s.t===8?18:0))*each
      const gross=trial.harvest+(convert?extra:0)
      const poor=trial.harvest>50?chance:0
      for(const [spent,p] of bins){
        const full=spent+gross
        const safe=spent%2
        credit(full,each*p*(1-poor),gross)
        credit(full-(safe?1:50),each*p*poor,gross-(safe?0:50))
        if(!safe)missed+=50*each*p*poor
      }
    }
    byGroup.set(row.g.id,value)
    bins=next
  }
  const combined=new Map<number,number>()
  for(const [v,p] of bins){
    const value=v-v%2
    combined.set(value,(combined.get(value)||0)+p)
  }
  const curve:Slice[]=[...combined].map(([volume,probability])=>({volume,probability})).sort((a,b)=>a.volume-b.volume)
  const low=curve[0].volume,high=curve.at(-1)!.volume
  const amount=sum(curve.map(q=>q.volume*q.probability))
  const target=Math.max(0,mark(s)-s.collected)*25
  const ok=low>=target?1:high<target?0:Math.min(1,sum(curve.filter(x=>x.volume>=target).map(x=>x.probability)))
  return {curve,low,high,amount,ok,target,byGroup,refining,hire,service,commission,missed,policy}
}

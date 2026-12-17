import type { Run, State } from './types'
import { person, sum, team } from './core'
import { applyPlan, finish, play } from './game'
import { through } from './revisit'
import { sites, xpWork } from './shops'
import { nextRank } from './people'
import { ledger } from './travel'

export function growth(a:State,b:State){
  const people=b.folks.flatMap(p=>{
    const past=person(a,p.id)
    const span=Array.from({length:p.level-past.level},(_,i)=>past.level+i)
    const xp=p.xp-past.xp+sum(span.map(level=>nextRank({...p,level})))
    const up=p.level-past.level
    const skills=p.skill.map((n,k)=>n-past.skill[k])
    const gear=p.craft-past.craft
    const health=p.injured-past.injured
    const power=p.power-past.power
    return xp||up||gear||health||power||skills.some(x=>x)?[{p,past,xp,up,skills,gear,power,health}]:[]
  }).sort((x,y)=>y.up-x.up||y.xp-x.xp||x.p.id-y.p.id)
  const shops=sites.flatMap(k=>{
    const last=a.street[k],w=b.street[k]
    const before=Math.max(1,last.level)
    const xp=w.xp-last.xp+sum(xpWork.slice(before,w.level))
    const up=w.level-last.level,jobs=w.jobs-last.jobs
    const branch=w.path!==last.path||w.path2!==last.path2
    return xp||up||jobs||branch?[{k,w,last,up,xp,jobs,branch}]:[]
  }).sort((x,y)=>y.up-x.up||y.xp-x.xp)
  const crews=b.teams.flatMap(g=>{
    const past=team(a,g.id)
    const xp=g.fame-(past?.fame||0)
    return xp||g.tactic!==(past?.tactic||'')?[{g,xp}]:[]
  })
  const gained=b.master.history.filter(x=>x.turn===a.t)
  const master=sum(gained.map(x=>x.value)),rank=b.master.level-a.master.level
  const opened=b.routes.filter(x=>x.reveal&&!a.routes[x.id].reveal)
  const marks=b.routes.filter(x=>x.permanent&&!a.routes[x.id].permanent)
  return {people,shops,crews,master,gained,rank,opened,marks}
}
export type Growth=ReturnType<typeof growth>
// Reconstruct only closed days. Current drafts and future instructions are
// deliberately excluded, including for automatic payments and letter deadlines.
export function settlement(run:Run,t:number){
  const morning=play(through(run,t))
  const orders=run.turns[t]
  const atGate=applyPlan(morning,orders)
  const result=finish(atGate)
  const shortage=Math.max(0,-ledger(morning).free)
  const untouched=!orders.length?result:shortage?undefined:finish(morning)
  const history=orders.length
  const changes=growth(morning,result)
  const fresh=result.records.slice(morning.records.length).filter(x=>x.turn===t)
  const forecast=ledger(atGate)
  return {morning,result,changes,untouched,history,shortage,fresh,forecast,t}
}
export type Settlement=ReturnType<typeof settlement>

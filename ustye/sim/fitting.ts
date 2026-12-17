import type { Order, State, Team } from './types'
import { activeFolk, crews, freeCash, harmony, idle, meetLeft, party, person, team } from './core'
import { byPost, hireCost } from './people'
import { applyPlan } from './game'
import { preview } from './forecast'
import { atlas } from './maze'

export const houses=(s:State)=>crews(s).filter(x=>x.type==='house'&&idle(x))
export function eligibleRoster(s:State,id:number){
  const p=person(s,id),g=party(s,id)
  if(s.end||g&&(g.type!=='house'||!idle(g)))return false
  return houses(s).length>0&&(['hired','loose','camp'].includes(p.status)||p.status==='away'&&byPost.includes(id))
}
// Recruit, move and reserve decisions are priced together, and no variation here
// advances a day. Hypothetical previews for a distant applicant use today's facts.
export function fitting(s:State,id:number,target:number,drop=-1,mode?:Order){
  const p=person(s,id),g=team(s,target)
  if(!eligibleRoster(s,id)||!g||!idle(g)||g.type!=='house'||drop>=0&&!g.members.includes(drop))return
  const source=party(s,id)
  const removing=g.members.includes(id)
  const commands:string[]=[]
  if(removing){
    if(g.members.length===1)return
    commands.push('move.'+id+'.-1')
  }else{
    if(g.members.length>=8&&drop<0)return
    if(p.status==='loose'||p.status==='away')commands.push('hire.'+id)
    if(drop>=0)commands.push('move.'+drop+'.-1')
    commands.push('move.'+id+'.'+target)
  }
  let temp:State
  let reason=''
  try{
    temp=applyPlan(s,commands)
  }catch(e){
    reason=p.status==='away'?'Только оценка. Специалист ещё не приехал.':(e as Error).message
    if(p.status!=='away'&&p.status!=='loose')return
    const copy=structuredClone(s)
    person(copy,id).status='camp'
    temp=applyPlan(copy,commands.slice(1))
  }
  const next=team(temp,target)
  const fee=reason?hireCost(s,id):freeCash(s)-freeCash(temp)
  const visits=meetLeft(s)-meetLeft(temp)
  const order=mode||(['train','rest'].includes(g.order)?'work':g.order)
  const change=(x:Team,n:number)=>({...x,route:n,via:n===g.route?x.via:-1,backup:n===g.route&&x.backup,order})
  const table=atlas.filter(a=>s.routes[a.id].reveal&&!(s.t===8&&a.tier>=5)).map(a=>{
    const route=a.id
    return {route,before:preview(s,change(g,route)),after:preview(temp,change(next,route))}
  })
  const cohort=(w:State,x:Team)=>harmony(w,activeFolk(w,x).map(z=>z.id))
  const old=cohort(s,g),fresh=cohort(temp,next)
  const left=source?team(temp,source.id):null
  const thin=left&&!removing&&(left.gone||activeFolk(temp,left).length<2)?source?.name:''
  return {commands,g,source,removing,reason,next,fee,visits,thin,old,fresh,order,table}
}

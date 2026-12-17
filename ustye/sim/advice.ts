import type { State, Team } from './types'
import { freeCash, gear, has, mark, meetLeft, onBooks, party, person,
  shortDate, signed } from './core'
import { currentRequest } from './contracts'
import { pending } from './stories'
import { lineUp, ledger, rescuePower } from './travel'
import { canPlan, effectOf, otherRoutes, routeChoice, simpleOrder } from './routes'
import { openWord } from './vows'
import { options } from './people'
import { roomCount, soon, upkeep } from './town'
import { atlas } from './maze'
import { sites } from './shops'

// Advice reads information displayed in the books. It never simulates the next
// actual encounter. Each comparison includes reactions at the other weighings.
export function atTable(s:State,rows=lineUp(s)){
  const figures=ledger(s,rows)
  const lost=rows.find(x=>x.g.missing)?.g
  const returning=rows.find(x=>x.g.active&&!x.g.active.aid&&
    (x.g.active.find||x.g.active.savedWeather!==s.routes[x.g.route].weather))?.g
  const refuse=rows.find(x=>x.view.stop)
  const overlap=rows.find(x=>x.view.rivals.length&&!x.view.stop&&!x.view.hold&&x.g.type!=='free')
  const bold=rows.filter(x=>!x.view.stop&&!x.view.hold&&x.view.injured>=20).sort((a,b)=>b.view.injured-a.view.injured)[0]
  const answers=pending(s).sort((a,b)=>a.due-b.due)
  const people=onBooks(s)
  const unhappy=people.map(p=>({p,asks:options(s,p)}))
    .filter(x=>x.asks.asks.length&&x.p.wait>0&&!x.asks.grace&&!x.p.injured&&!x.p.debt&&
      !party(s,x.p.id)?.active&&!party(s,x.p.id)?.missing).sort((a,b)=>a.asks.left-b.asks.left)
  const canEquip=s.kit.some(x=>x.owner==null)&&canPlan(s).find(g=>g.type!=='free'&&gear(s,g).length<3)
  const vow=openWord(s)
  const rival=s.bid&&!s.bid.result?s.bid:undefined
  const remainder=Math.max(0,mark(s)-s.collected)
  const threshold=Math.max(0,s.quota-s.collected)
  const regular=upkeep(s)+figures.fees+Number(s.policy==='audit')*3
  const close=shortDate(s.t+(2-s.t%3))
  const concern=unhappy[0]
  const supply=figures.free<0
  const atRisk=s.t===8&&(threshold>figures.high/25||s.debt||!signed(s).length)
  const request=!currentRequest(s)&&s.t%3<2
  const land=!s.deed&&s.t>=3&&s.t<=5&&meetLeft(s)>0
  const settle=s.deed&&s.deed.paid<0&&s.t<=6
  const graduate=sites.find(id=>soon(s.street[id]))
  const due=answers.find(k=>k.due===s.t)
  const worrisome=lost?'rescue':supply?'supplies':returning?'message':
    !signed(s).length?'signature':atRisk?'winter':settle&&s.t===6?'land':vow?.due===s.t?'word':
    rival?.due===s.t?'competition':due?'mail':refuse?'refused':
    concern&&concern.asks.left<=1?'leave':overlap?'shared':bold?'danger':
    s.t===0&&canEquip&&!gear(s,canEquip).length?'shelf':
    s.t===0?'lesson':s.overdue||regular>freeCash(s)?'cash':
    land||settle?'land':s.master.points?'rank':graduate?'graduate':vow?'word':rival?'competition':
    request?'contract':answers.length?'mail':concern?'leave':'pace'
  return {lost,search:lost?rescuePower(s,lost):undefined,returning,refuse,overlap,bold,mail:due||answers[0],vow,
    concern,regular,canEquip,remainder,threshold,close,rival,request,graduate,figures,worrisome,
    free:freeCash(s),meetings:meetLeft(s),rooms:roomCount(s)-people.length,opening:has(s,'milen'),
    lead:signed(s).length,patient:person(s,2),people:people.length}
}
export type Counsel=ReturnType<typeof atTable>

export function exampleTrips(s:State,g:Team){
  if(!canPlan(s).includes(g))return []
  const current=simpleOrder(g)
  const list=otherRoutes(s,g,current).map(x=>({...x,order:current}))
  const local=list.find(x=>x.route===g.route)
  const ranked=list.filter(x=>x.route!==g.route&&x.blocked<=0&&!x.view.stop)
  const dangerous=(x:typeof list[number])=>x.view.injured*10-x.view.clear
  const high=ranked.slice().sort((x,y)=>y.total-x.total||dangerous(x)-dangerous(y))[0]
  const newPath=ranked.filter(x=>!s.routes[x.route].permanent&&atlas[x.route].tier>=3)
    .sort((x,y)=>dangerous(x)-dangerous(y)||y.view.worst-x.view.worst)[0]
  const scouting=newPath||local||high
  const alternate=current==='seek'?'light':'seek'
  const other=scouting?effectOf(s,routeChoice(g,scouting.route,alternate)):undefined
  const chosen=(local?[local]:[]).concat(high?[high]:[])
  if(other&&scouting&&other.blocked<=0&&!other.view.stop)chosen.push({...other,route:scouting.route,order:alternate})
  else{
    const safer=ranked.filter(x=>x!==high).sort((x,y)=>dangerous(x)-dangerous(y))[0]
    if(safer)chosen.push(safer)
  }
  return chosen
}

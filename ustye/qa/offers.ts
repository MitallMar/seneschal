import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { newRun, newSeason } from '../sim/new'
import { party, person, team } from '../sim/core'
import { scout, termMet, weighBid } from '../sim/rival'
import { eligibleRoster, fitting } from '../sim/fitting'
import { invitationLimit, patience } from '../sim/people'
import { preview } from '../sim/forecast'
import { rescuePower } from '../sim/travel'

function table(){
  const s=newSeason()
  assert.ok(!eligibleRoster(s,10))
  assert.ok(eligibleRoster(s,12))
  assert.ok(fitting(s,25,0)?.reason)
  const hold=structuredClone(s)
  const x=fitting(s,12,0,1)!
  assert.ok(!x.reason)
  assert.deepEqual(s,hold)
  assert.equal(x.visits,1)
  assert.ok(x.old>x.fresh)
  assert.ok(x.table.some(r=>r.after.clear<r.before.clear))
  const fit=applyPlan(s,x.commands)
  assert.equal(person(fit,1).status,'camp')
  for(const row of x.table){
    assert.deepEqual(row.after,preview(fit,{...fit.teams[0],route:row.route}))
  }
  const expanded=applyPlan(s,['hire.12','hire.14','form.12.14'])
  const transfer=fitting(expanded,14,0)!
  assert.equal(transfer.thin,'Ветры')
  assert.deepEqual(fitting(s,3,0)!.commands,['move.3.-1'])
  assert.throws(()=>act(act(s,'reply.milen.school'),'healer.2'))
  assert.throws(()=>act(act(s,'reply.milen.home'),'healer.2'))
  const check=finish(act(s,'reply.milen.school'))
  assert.equal(person(check,2).injured,0)
  assert.equal(patience(s,person(s,0)).limit,4)
}

function fourAnswers(){
  const run=newRun()
  run.turns=[[],[],[],[]]
  const s=play(run)
  const b=s.bid!
  assert.equal(b.id,0)
  assert.equal(b.result,'')
  assert.ok(!termMet(s,b))
  const x=act(s,'reference')
  assert.equal(person(x,b.id).status,'left')
  assert.equal(x.teams[0].lead,1)
  assert.equal(x.cash,s.cash+12)
  assert.equal(invitationLimit(x),invitationLimit(s)+1)
  assert.throws(()=>act(x,'counter'))
  const deal=act(s,'counter')
  assert.equal(deal.cash,s.cash-25)
  assert.equal(person(deal,0).money,person(s,0).money+25)
  assert.throws(()=>act(deal,'reference'))
  const idle=finish(finish(s))
  assert.equal(idle.bid?.result,'left')
  assert.equal(person(idle,0).status,'left')
  const body=[['build.yard','fund.yard','order.0.1.train'],['fund.yard','order.0.1.train']]
  const solution={...run,turns:[...run.turns,...body]}
  const improved=play(parseRun(JSON.stringify(solution)))
  assert.equal(improved.bid?.result,'stay')
  assert.equal(improved.street.yard.level,3)
  assert.equal(person(improved,0).status,'hired')
  const absent=structuredClone(s)
  absent.t=b.due
  person(absent,b.id).injured=1
  weighBid(absent)
  assert.equal(absent.bid?.due,b.due+1)
  assert.equal(absent.bid?.result,'')
  const competing=structuredClone(s)
  delete competing.bid
  for(const p of competing.folks)p.level=p.id===5?4:1
  scout(competing)
  const named=competing.bid as typeof b | undefined
  assert.ok(named&&named.id===5&&named.people.length===2)
  const out=act(competing,'reference')
  assert.ok(team(out,1).gone)
  assert.equal(person(out,10).status,'left')
  assert.ok(!party(out,5))
}
function snapshot(){
  // A second crew may depend on Milen. A deep expedition of the first crew must
  // not change the strength already promised to the second one at dispatch.
  const s=applyPlan(newSeason(),['hire.12','hire.14','form.12.14'])
  const m=person(s,2)
  m.stake={turn:0,site:'clinic',amount:12};m.injured=0
  for(const p of s.routes){p.reveal=true;p.permanent=true;p.seen=0}
  const a=s.teams[0],b=s.teams[2]
  a.route=5
  for(const id of a.members)person(s,id).skill=[10,10,10]
  b.missing={turn:-1,route:4,patient:12,trouble:'Осыпь',extra:4}
  const power=rescuePower(s,b)
  assert.ok(power.deficit<=0)
  const out=finish(s)
  assert.ok(out.teams[0].active)
  assert.equal(person(out,12).injured,1)
}
table()
fourAnswers()
snapshot()
console.log('OK · compositional previews, 4 paths for an offer, delayed and joint bids, rescue snapshot')

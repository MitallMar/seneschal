import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { bellFree, costLeft, landRank, plotIds, plots, savings } from '../sim/plots'
import { defaults, newRun, newSeason } from '../sim/new'
import { onBooks, person, pressure, sum } from '../sim/core'
import { allTrials, makeJob, outsideDemand } from '../sim/forecast'
import { drawWeather } from '../sim/maze'
import { invitationLimit, postTest, sent } from '../sim/people'
import { roomCount, upkeep, work } from '../sim/town'
import { wishes } from '../sim/settlers'
import { roster } from '../sim/data'

const start={...defaults,mode:'home' as const}
const advance=(t:number)=>{
  let s=newSeason(start)
  for(let i=0;i<t;i++)s=finish(s)
  return s
}
function guests(){
  const s=newSeason()
  assert.equal(roster.length,22)
  assert.ok(roster.every(p=>!!wishes[p.id]))
  assert.throws(()=>act(s,'invite.26'))
  assert.throws(()=>act(s,'invite.30'))
  const visit=applyPlan(s,['build.lab','invite.26'])
  assert.deepEqual(sent(visit),[26])
  assert.equal(person(visit,26).status,'away')
  assert.equal(person(visit,26).available,1)
  assert.throws(()=>act(visit,'invite.26'))
  const arrives=finish(visit)
  assert.equal(person(arrives,26).status,'loose')
  const hired=act(arrives,'hire.26')
  assert.equal(person(hired,26).status,'camp')
  assert.equal(invitationLimit(hired),1)
  assert.ok(postTest(hired,27))
  work(hired,'office',40)
  hired.trust.free=64
  assert.ok(!postTest(hired,27))
  assert.equal(invitationLimit(hired),2)
  assert.deepEqual(sent(act(hired,'invite.27')),[26,27])
  const empty=advance(6)
  assert.ok(empty.folks.filter(p=>p.id>=24).every(p=>p.status==='away'))
}
function works(){
  assert.throws(()=>act(advance(0),'plot.street'))
  assert.throws(()=>act(advance(3),'plot.extra'))
  assert.throws(()=>act(advance(6),'plot.tower'))
  const begin=advance(3)
  for(const id of plotIds){
    const planned=act(begin,'plot.'+id)
    assert.throws(()=>act(planned,'plot.'+id))
    assert.ok(planned.deed&&planned.deed.opening<0)
    const funded=act(planned,'deed')
    assert.throws(()=>act(funded,'deed'))
    assert.ok(funded.deed&&funded.deed.cost===plots[id].price-funded.deed.unlocked*savings)
    assert.ok(!landRank(funded,id))
    const r=newRun(start)
    r.turns=[[],[],[],['plot.'+id,'deed'],[],[]]
    const open=play(parseRun(JSON.stringify(r)))
    assert.equal(open.t,6)
    assert.equal(landRank(open,id),1)
    const late=newRun(start)
    late.turns=[[],[],[],['plot.'+id],[],[]]
    const wait=play(late)
    assert.ok(costLeft(wait,id)<=plots[id].price-20)
    const current=act(wait,'deed')
    assert.equal(landRank(current,id),1)
    assert.equal(upkeep(current),upkeep(wait)+3)
    assert.equal(current.cash+current.deed!.cost,wait.cash+20)
    assert.equal(current.cash,pressure(current).cash+sum(current.trades.map(x=>x.amount)))
    const failed=finish(wait)
    assert.equal(landRank(failed,id),0)
    assert.throws(()=>act(failed,'deed'))
    assert.ok(failed.records.some(x=>x.title==='Землемер забрал колья'))
    if(id==='street'){
      assert.equal(roomCount(current),roomCount(wait)+6)
      assert.equal(onBooks(current).length,onBooks(wait).length+3)
      assert.equal(current.teams.at(-1)?.name,'Речные')
      assert.equal(current.teams.at(-1)?.type,'free')
    }
    if(id==='pier')assert.equal(outsideDemand(current)-outsideDemand(wait),1800)
    if(id==='tower'){
      const g=current.teams[0]
      for(const path of current.routes)path.reveal=true
      g.route=7;g.backup=true
      const j=makeJob(current,g)
      assert.deepEqual(j.signs,[drawWeather(current,current.routes[7],current.t+1)])
      assert.equal(allTrials(current,j).length,10)
      assert.equal(j.fee,8)
      current.deed!.xp=4
      assert.equal(makeJob(current,g).fee,5)
      current.deed!.xp=8
      assert.ok(makeJob(current,g).bonus.some(x=>x.why.includes('дозорных')))
      g.active={...j,due:current.t}
      assert.ok(bellFree(current))
      const helper=act(current,'signal.0.2')
      assert.equal(helper.cash,current.cash)
      assert.equal(helper.master.sessions,current.master.sessions)
      assert.equal(bellFree(helper),false)
    }
  }
}
guests()
works()
console.log('OK · directed invitations, 22 aims, 3 early/late/expired parcels, tower predictions, arrivals, demand')

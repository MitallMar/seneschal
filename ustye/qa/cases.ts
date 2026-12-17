import assert from 'node:assert/strict'
import { compare, readyAs } from '../sim/compare'
import { freeCash, gear, meetLeft, person } from '../sim/core'
import { makeJob, preview, trial } from '../sim/forecast'
import { act, applyPlan, finish, parseRun } from '../sim/game'
import { cards } from '../sim/maze'
import { newRun, newSeason } from '../sim/new'
import { morale } from '../sim/people'
import { explain } from '../sim/reasons'
import { give } from '../sim/town'
import type { State, Team } from '../sim/types'

function fitting(){
  const priceCheck=(s:State,g:Team,remove=-1)=>{
    const original=structuredClone(s)
    const v=compare(s,g,remove)
    assert.deepEqual(original,s)
    for(const x of v.list){
      const changed=applyPlan(s,x.commands)
      const route=readyAs(changed.teams[g.id],g)
      assert.deepEqual(x.view,preview(changed,route))
      assert.equal(x.fee,freeCash(s)-freeCash(changed))
      assert.equal(x.visit,meetLeft(s)-meetLeft(changed))
    }
    return v
  }
  const s=newSeason(),f=priceCheck(s,{...s.teams[0],route:3})
  assert.ok(f.before.stop)
  assert.ok(!f.list.find(x=>x.commands[0]==='equip.3.0')!.view.stop)
  const full=applyPlan(s,['equip.1.0','equip.2.0','equip.3.0'])
  assert.ok(!priceCheck(full,full.teams[0]).list.some(x=>x.item))
  const swap=priceCheck(full,full.teams[0],1).list.find(x=>x.item==='iron')!
  assert.equal(swap.commands.length,2)
  const ready=applyPlan(full,swap.commands)
  assert.deepEqual(gear(ready,ready.teams[0]).map(x=>x.good),['seal','cloak','iron'])
  const r={...newRun(),draft:swap.commands,draftSlices:[2]}
  // The two commands are a single UI gesture on a full load.
  r.draft=['equip.1.0','equip.2.0','equip.3.0',...r.draft]
  r.draftSlices=[1,1,1,2]
  assert.deepEqual(parseRun(JSON.stringify(r)),r)
  assert.throws(()=>parseRun(JSON.stringify({...r,draftSlices:[1,1,1,1]})))
  assert.throws(()=>parseRun(JSON.stringify({...r,draftSlices:[0,5]})))
}
function grade(){
  const s=newSeason()
  const x=give(s,'rope',3,4,0,'Кузня')
  const easy=makeJob(s,s.teams[0])
  assert.ok(!explain(s,easy,trial(s,easy,cards.rope,s.routes[easy.route].weather)).some(a=>a.factor.includes('Крючья')))
  s.teams[0].route=2
  const j=makeJob(s,s.teams[0]),climate=s.routes[j.route].weather
  const p=trial(s,j,cards.rope,climate)
  assert.deepEqual(p.boosts[0].add,[0,0,1])
  assert.equal(trial(s,j,cards.hunt,climate).boosts.length,0)
  x.quality=5
  const advanced=makeJob(s,s.teams[0])
  assert.deepEqual(trial(s,advanced,cards.rope,climate).boosts[0].add,[0,0,2])
  assert.deepEqual(trial(s,j,cards.rope,climate),p)
  x.owner=null
  const alt=trial(s,makeJob(s,s.teams[0]),cards.rope,climate)
  const omit=explain(s,j,p).find(a=>a.factor.includes('Крючья'))!
  assert.ok(omit)
  assert.equal(omit.kind,alt.kind)
  assert.equal(omit.amount,alt.harvest)
  assert.deepEqual(omit.add,[0,0,3])
}
function terms(){
  const s=newSeason()
  const a=act(s,'sign.1')
  s.teams[1].pay=1
  const b=applyPlan(s,['offer.1.0.seek','sign.1'])
  assert.equal(a.cash,b.cash)
  assert.equal(a.master.sessions,b.master.sessions)
  assert.equal(b.teams[1].pay,1)
  assert.ok(finish(applyPlan(s,['order.0.0.rest','order.0.1.seek'])).teams[0].order==='seek')
  const high=structuredClone(s),usual=structuredClone(s)
  high.street.bath.level=usual.street.bath.level=4
  high.street.bath.path2='two'
  usual.street.bath.path2='one'
  const p=person(high,0)
  p.pull=9
  assert.ok(!preview(high,high.teams[0]).stop)
  p.pull=10
  assert.match(preview(high,high.teams[0]).stop,/Тяга/)
  p.pull=0
  morale(high);morale(usual)
  assert.equal(person(usual,0).mood,person(high,0).mood+2)
}
fitting()
grade()
terms()
console.log('OK · compared preparations, linked commands, masterwork, local comparison, contracts, retention')

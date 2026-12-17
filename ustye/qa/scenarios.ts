import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { person } from '../sim/core'
import { beginning, identify, objective, openStory, scenarios } from '../sim/scenarios'
import { rescuePower } from '../sim/travel'
import { simulate } from './play'

for(const [n,c] of scenarios.entries()){
  const run=openStory(n)
  assert.deepEqual(parseRun(JSON.stringify(run)),run)
  assert.equal(identify(run),n)
  const control=simulate(c.seed,n?'risky':'town','charter','ink',false,n?{}:{plot:'street'})
  assert.deepEqual(control.run.turns.slice(0,beginning(n)),run.turns)
  const start=play(run)
  assert.ok(!start.end)
  assert.ok(!objective(start,n))
  const full=structuredClone(run)
  full.turns=control.run.turns
  const won=play(full)
  assert.equal(won.end,'won')
  assert.ok(objective(won,n))
  if(n===0){
    assert.equal(start.t,3)
    assert.equal(start.reports.at(-1)!.city.owners,5)
    assert.equal(won.reports.at(-1)!.city.papers,true)
  }else if(n===1){
    assert.ok(won.tales.filter(x=>x.route===7).some(x=>x.swap))
  }else if(n===2){
    assert.equal(rescuePower(start,start.teams[0]).deficit,3)
    assert.equal(person(finish(start),0).status,'dead')
    const timely=finish(act(start,'rescue.0.1'))
    assert.equal(person(timely,0).status,'hired')
    assert.ok(objective(timely,n))
  }else{
    assert.equal(start.quota-start.collected,42)
    assert.equal(finish(start).end,'lost')
    assert.equal(finish(applyPlan(start,['study.ink','build.loom','order.2.4.light','survey.4'])).end,'won')
  }
  console.log(c.title,'· декада',start.t+1,'· достижимая победа',won.collected)
}

import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { meetLeft, person } from '../sim/core'
import { currentRequest, deliver } from '../sim/contracts'
import { ledger, lineUp } from '../sim/travel'
import { upkeep } from '../sim/town'
import { alternative, retryTest, schoolResult, schoolRun } from '../sim/school'

const r=schoolRun()
const normal={...r,school:undefined}
const start=play(r)
assert.equal(start.cash-upkeep(start),58)
const clinic=applyPlan(start,['build.clinic','reply.milen.ward'])
assert.equal(clinic.cash-upkeep(clinic),39)
assert.equal(meetLeft(clinic),1)
assert.throws(()=>act(act(clinic,'agree.moss'),'hire.12'))
assert.equal(meetLeft(act(act(clinic,'hire.14'),'hire.12')),0)
const first=['build.clinic','reply.milen.ward','hire.12','move.12.0','equip.1.0','equip.3.0','order.0.3.work']
const second=['order.0.2.work','agree.moss','study.word','reply.stall.joint','buy.case.0','order.0.2.press']
const a=applyPlan(start,first)
assert.equal(a.cash,45)
const b=finish(a)
assert.equal(b.reports[0].posted,400)
const moved=alternative(b,{...b.teams[0],route:2})
assert.ok(moved.likely>ledger(b).likely)
assert.equal(moved.likely,ledger(act(b,second[0])).likely)
const c=applyPlan(b,second)
for(const turn of [a,c]){
  const list=lineUp(turn)
  assert.equal(list.length,2)
  for(const entry of list){
    assert.ok(entry.due)
    assert.equal(entry.view.clear,100)
    assert.equal(entry.view.injured,0)
  }
}
assert.equal(deliver(c,currentRequest(c)!),1)
const d=finish(c)
assert.equal(deliver(d,currentRequest(d)!),2)
assert.equal(person(d,0).fatigue,3)
assert.equal(d.reports[1].posted,450)
assert.equal(d.cash,57)
assert.deepEqual(d,play({...normal,turns:[first,second]}))
for(const [cmd,ok] of [['order.0.3.work',true],['order.0.2.rest',false],['order.0.3.press',false],['loan.5',false]] as const){
  const closed={...r,turns:[first,second,[cmd]]}
  const parsed=parseRun(JSON.stringify(closed))
  const end=play(parsed)
  assert.equal(schoolResult(d,end).passed,ok,cmd)
  const retry=retryTest(parsed)
  assert.deepEqual(play(retry),d)
  assert.deepEqual(play({...retry,turns:[...retry.turns,[cmd]]}),end)
  assert.throws(()=>retryTest({...parsed,draft:['loan.5']}))
  assert.throws(()=>retryTest(retry))
}
const legacy=JSON.stringify({...normal,version:2,turns:[first]})
assert.throws(()=>parseRun(legacy))
assert.deepEqual(play(parseRun(legacy,true)),b)
assert.equal(parseRun(JSON.stringify({...r,school:{marks:['<bad>']}})).school,undefined)
console.log('OK · charter rules, first four trips, signing, budget, pace, fatigue, replay, import')

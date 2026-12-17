import assert from 'node:assert/strict'
import { riverbook } from '../sim/river'
import { act, applyPlan, finish, play } from '../sim/game'
import { newSeason } from '../sim/new'
import { openStory } from '../sim/scenarios'
import { sum } from '../sim/core'
import { simulate, styles } from './play'

const base=play(openStory(1))
assert.deepEqual(riverbook(base),riverbook(act(base,'engrave.1.lab.7')))
let days=0
for(const style of styles)for(const mode of ['home','iron','charter'] as const){
  const {s,run}=simulate('Холодная',style,mode)
  const book=riverbook(s)
  assert.equal(book.length,s.t)
  let a=newSeason(run.start)
  for(const [t,list] of run.turns.entries()){
    const x=book[t],before=a
    a=finish(applyPlan(a,list))
    assert.deepEqual(x,riverbook(a).at(-1))
    assert.equal(x.r.cash,before.cash+x.received-x.paid)
    assert.equal(x.r.debt,a.debt)
    assert.equal(x.r.levy,sum(x.boats.map(q=>q.total)))
    assert.equal(x.delivered,sum(x.boats.map(q=>q.here)))
    assert.equal(x.r.posted,sum(x.tales.map(z=>z.result.harvest))+x.gains-x.leaks)
    assert.equal(x.hurt,a.wounded-before.wounded)
    assert.equal(x.dead,a.deaths-before.deaths)
    assert.equal(x.wins+x.falls+x.tales.filter(z=>['empty','loss'].includes(z.result.kind)).length,x.tales.length)
    for(const boat of x.boats){
      assert.deepEqual(boat.route,a.tales[boat.index])
      assert.ok(boat.route.turn<=t)
      assert.equal(boat.lead,boat.route.lead)
    }
    days++
  }
}
console.log('Барки · '+days+' дат · вклад по отрядам, потери у весов, касса, травмы, долг и прежние старшие. В будущие распоряжения не заглядываем.')

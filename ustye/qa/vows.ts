import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { newRun, newSeason } from '../sim/new'
import { bond, person, team } from '../sim/core'
import { preview } from '../sim/forecast'
import { pivots } from '../sim/revisit'
import { roster } from '../sim/data'
import { openWord, offerWord, requestsByKind, requestsForWord, rewarded,
  voices, vowBarrier, vowTask, wordStop } from '../sim/vows'

const first=newSeason()
assert.equal(Object.keys(voices).length,roster.length)
assert.deepEqual(new Set(roster.map(x=>voices[x.id][0])),new Set(Object.keys(requestsByKind)))
assert.ok(roster.every(x=>voices[x.id][1].length>20&&voices[x.id][2].length>20))
assert.deepEqual(requestsForWord(first),[])
assert.throws(()=>act(first,'vow.0'))
const s=finish(first)
const initial=requestsForWord(s)
assert.deepEqual(initial.map(v=>v.who),[0,1,3,5,10])
assert.deepEqual(s.vows,[])
assert.match(vowTask(s,initial[0]),/Кирра/)
assert.throws(()=>act(s,'vow.33'))
const promise=act(s,'vow.0'),v=openWord(promise)!
assert.equal(promise.master.sessions,1)
assert.ok(wordStop(promise))
assert.throws(()=>act(promise,'vow.1'))
assert.equal(v.other,1)
assert.equal(v.origin,0)
assert.equal(v.due,2)
assert.ok(vowBarrier(promise,v,preview(promise,promise.teams[0]).job))
const correct=act(promise,'lead.0.1')
assert.equal(vowBarrier(correct,v,preview(correct,correct.teams[0]).job),'')
const satisfied=finish(correct)
assert.equal(satisfied.vows[0].result,'kept')
assert.equal(satisfied.vows[0].proof,2)
assert.match(satisfied.vows[0].answer!,/верёвку/)
assert.deepEqual(rewarded(satisfied,[0,1]),[{who:0,axis:2}])
assert.deepEqual(rewarded(satisfied,[1]),[])
assert.ok(preview(satisfied,satisfied.teams[0]).job.bonus.some(x=>x.why.includes('держит слово')))
assert.ok(bond(satisfied,0,1)>bond(finish(promise),0,1))
assert.throws(()=>act(satisfied,'vow.1'))
assert.equal(offerWord(finish(satisfied),0),undefined)
const wait=finish(promise)
assert.ok(openWord(wait))
const later=finish(act(wait,'lead.0.1'))
assert.equal(later.vows[0].result,'kept')
const broken=finish(wait)
assert.equal(broken.vows[0].result,'broken')
const angry=act(broken,'order.0.1.press')
assert.match(preview(angry,team(angry,0)).stop,/помнит нарушенное слово/)
assert.ok(person(broken,0).mood<person(later,0).mood)
assert.equal(broken.trust.free+8,later.trust.free)
const fired=finish(applyPlan(promise,['move.0.-1','fire.0']))
assert.equal(fired.vows[0].result,'broken')
const bereaved=structuredClone(promise)
person(bereaved,0).status='dead'
assert.equal(finish(bereaved).vows[0].result,'void')
for(const commands of [['vow.5','weight.now'],['vow.1','order.0.2.seek'],['vow.3','equip.1.0','order.0.2.light']]){
  const trial=finish(applyPlan(s,commands))
  assert.equal(trial.vows[0].result,'kept')
  const history={...newRun(),turns:[[],commands]}
  assert.deepEqual(play(parseRun(JSON.stringify(history))),trial)
  assert.ok(pivots(history,1)[0].choices.includes('vow.0'))
}
assert.ok(!finish(applyPlan(s,['vow.3','order.0.2.light'])).vows[0].result)
const collision=structuredClone(satisfied)
collision.vows.push({...initial[2],result:'kept'})
assert.equal(rewarded(collision,[0,1,3]).length,1)
let late=s
while(late.t<8&&!late.end)late=finish(late)
assert.equal(requestsForWord(late).length,0)
console.log('Слово старшины · 22 собеседника и 10 просьб. Ведущий, срок, расчёт, снаряжение, разведка, отказ, увольнение, смерть, повтор партии.')

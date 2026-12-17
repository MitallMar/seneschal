import assert from 'node:assert/strict'
import { openStory } from '../sim/scenarios'
import { act, finish, parseRun, play } from '../sim/game'
import { preview } from '../sim/forecast'
import { pivots, retell } from '../sim/revisit'
import { carried, owned, potency, sources } from '../sim/keepsake'
import { meetLeft } from '../sim/core'

const r=openStory(1),s=play(r)
const commands=['','engrave.1.lab.7','engrave.1.lab.4','engrave.1.forge.7']
const cases=commands.map(command=>{
  const q=command?act(s,command):s
  const p=preview(q,q.teams[0])
  const h=finish(q)
  const j=h.teams[0].active!
  if(command){
    assert.equal(j.emblems.length,1)
    assert.equal(owned(h,1)!.uses,0)
    assert.equal(meetLeft(q),meetLeft(s)-1)
    assert.throws(()=>act(q,command),/уже есть/)
    assert.throws(()=>act(h,'engrave.3.forge.7'),/возвращения/)
  }
  const b=finish(h)
  const t=b.tales.find(x=>x.route===7&&x.turn===7)!
  assert.equal(t.result.danger.name,'Вторая дверь')
  assert.deepEqual(t.emblems,j.emblems)
  assert.ok(p.trials.some(x=>x.kind===t.result.kind&&x.harvest===t.result.harvest))
  const run={...r,turns:[...r.turns,command?[command]:[],[]]}
  assert.deepEqual(play(parseRun(JSON.stringify(run))),b)
  return {run,q,b,t,p}
})
assert.deepEqual(cases.map(({p})=>[p.clear,p.injured,p.risk]),[[70,18,12],[86,4,0],[80,12,4],[70,18,12]])
assert.deepEqual(cases.map(({t})=>t.result.kind),['loss','safe','touch','loss'])
const [base,withLens]=cases
assert.deepEqual([base.t.gross,withLens.t.gross],[250,650])
assert.equal(s.cash-withLens.q.cash,16)
assert.equal(withLens.q.street.lab.xp-s.street.lab.xp,5)
assert.equal(withLens.t.emblems[0].uses,0)
assert.equal(owned(withLens.b,1)!.uses,1)
assert.equal(owned(withLens.b,1)!.helped,1)
assert.equal(withLens.t.reasons.find(x=>x.factor.includes('Линза'))!.amount,250)
assert.equal(withLens.b.cash-base.b.cash,8)
assert.equal(withLens.b.collected-base.b.collected,16)
const pivot=pivots(withLens.run,s.t).find(x=>x.command===commands[1])!
for(const [i,cmd] of commands.entries()){
  if(i===1)continue
  const alt=retell(withLens.run,pivot,cmd)
  assert.equal(alt.stop,undefined)
  assert.deepEqual(alt.rows.at(-1)!.altered,cases[i].b)
}
const m=play(openStory(0))
assert.deepEqual(sources(m,0),[{route:4,report:2},{route:2,report:0}])
assert.throws(()=>act(m,'engrave.5.forge.4'),/вольных/)
assert.throws(()=>act(m,'engrave.12.forge.4'),/успешный выход/)
assert.throws(()=>act(m,'engrave.0.forge.7'),/успешный выход/)
assert.throws(()=>act(m,'engrave.0.inn.4'),/мастер/)
assert.throws(()=>act(play(openStory(2)),'engrave.0.forge.4'),/возвращения/)
const pair=act(act(m,'engrave.0.forge.4'),'engrave.1.forge.2')
assert.deepEqual(pair.emblems.map(x=>x.maker),[15,32])
const effects=preview(pair,pair.teams[0]).trials.flatMap(t=>t.boosts.filter(b=>b.owner!==undefined))
assert.ok(effects.length&&effects.every(x=>x.owner===0))
const returned=finish(finish(pair))
assert.equal(potency(owned(pair,0)!,4),2)
assert.equal(potency(owned(returned,0)!,4),3)
assert.equal(potency(owned(returned,0)!,2),2)
assert.equal(potency({...owned(pair,0)!,quality:5},4),3)
assert.deepEqual(carried(pair,[1,3]).map(x=>x.owner),[1])
assert.equal(s.emblems.length,0)
assert.equal(m.emblems.length,0)
console.log('Именные вещи · четыре решения перед одной встречей, разные метки, две смены, опыт, личная привязка, сравнение прежнего приказа и восстановление.')

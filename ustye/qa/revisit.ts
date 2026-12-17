import assert from 'node:assert/strict'
import { parseRun, play } from '../sim/game'
import { pivots, preferred, retell, retryAt, through } from '../sim/revisit'
import { simulate } from './play'
import { localRights, roadClaims } from '../sim/city'
import { legacy } from '../sim/epilogue'

import { sampleWin } from './sample-wins'

const run=sampleWin(3),s=play(run)
assert.equal(s.end,'won')
const p=pivots(run,8).find(x=>x.command==='order.2.4.light')!
assert.ok(p)
const fail=retell(run,p,'').rows[0]
assert.equal(fail.original.collected,212)
assert.equal(fail.altered.collected,208)
assert.equal(fail.altered.end,'lost')
assert.deepEqual(fail.original,s)
const garden=retell(run,p,'order.2.2.light')
assert.equal(garden.rows[0].altered.collected,214)
const noOrders=simulate('Холодная','pass')
const all=pivots(noOrders.run,0),work=all[preferred(all)]
assert.ok(work.implicit)
assert.equal(work.command,'order.0.1.work')
const alt=retell(noOrders.run,work,'order.0.1.seek')
assert.equal(alt.rows.length,9)
assert.equal(alt.rows.at(-1)!.altered.collected,118)
const real=simulate('Холодная','risky')
const bytecopy=JSON.stringify(real.run)
const choice=pivots(real.run,0).find(a=>a.command==='reply.milen.ward')!
const changed=retell(real.run,choice,'reply.milen.school')
assert.equal(changed.stop?.command,'build.lab')
assert.equal(changed.rows.length,0)
const removed=retell(real.run,choice,'')
assert.equal(removed.rows.length,1)
assert.equal(removed.stop?.command,'path.clinic.one')
const retry=retryAt(real.run,5)
assert.equal(play(retry).t,5)
assert.equal(play(retry).end,'')
assert.throws(()=>retryAt(retry,2))
assert.throws(()=>through(retry,5))
assert.equal(retell(retry,pivots(retry,0).find(a=>a.command==='weight.now')!,'weight.audit').rows.length<=5,true)
assert.equal(JSON.stringify(real.run),bytecopy)

let tested=0,stops=0
for(const result of [real,noOrders]){
  for(let t=0;t<result.run.turns.length;t++){
    const choices=pivots(result.run,t)
    for(const x of choices){
      const orders=x.choices
      const newOrder=orders[(t+x.index)%orders.length]
      const alternate=retell(result.run,x,newOrder)
      if(alternate.stop)stops++
      if(!alternate.rows.length)continue
      const last=alternate.rows.at(-1)!
      const orig=structuredClone(result.run)
      orig.turns.length=last.t+1
      assert.deepEqual(last.original,play(orig))
      orig.turns[t].splice(x.index,x.implicit?0:1,...(newOrder?[newOrder]:[]))
      assert.deepEqual(last.altered,play(parseRun(JSON.stringify(orig))))
      tested++
    }
  }
}
const q=structuredClone(real.s)
const roads=roadClaims(q)
assert.equal(roads.keys,2)
assert.equal(localRights(q).papers,false)
assert.equal(legacy(q).keys,q.reports.at(-1)!.city.keys)
q.tales=roads.proof.map(a=>a.x)
q.tales[0].people.push(q.tales[1].people[0])
assert.equal(roadClaims(q).keys,1)
q.tales[0].people.pop()
roads.proof[1].g.members=roads.proof[1].g.members.slice(0,1)
assert.equal(roadClaims(q).keys,1)
console.log('Другая осень · полные повторы',tested,'· зависимые решения',stops,'· последняя развилка 208 / 212 / 214 · составы и права проверены')

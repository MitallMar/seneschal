import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { newRun, newSeason } from '../sim/new'
import { fillOrders, poolOptions, quotePool, sharedKit, shares, walletFloor } from '../sim/pool'
import { person, sum, team } from '../sim/core'
import { quitTeam } from '../sim/people'
import { funds } from '../sim/wallets'
import { vacancy } from '../sim/town'
import { folk } from '../sim/data'
import { simulate, styles } from './play'
import type { State } from '../sim/types'

function audit(s:State){
  const f=funds(s)
  assert.equal(f.held+f.issued,f.share+f.premium)
  assert.equal(f.first+f.earned-f.spent,f.purses)
  assert.equal(f.here+f.away,f.purses)
  assert.equal(f.share,sum(s.trades.map(x=>x.gross))*7/10)
  assert.equal(f.goods+f.pooled+f.invest+f.board,f.spent)
  assert.equal(f.invest-f.housing,sum(s.folks.map(p=>p.stake?.amount||0)))
  assert.equal(f.pooled,sum(s.pools.flatMap(p=>p.history.map(a=>a.price))))
  for(const x of f.rows){
    const id=x.p.id
    assert.equal(x.initial,id>=28?15:id>=16&&id<=19?14:folk(id).rank*3)
    let cash=x.initial
    for(const a of x.list){
      cash+=a.amount
      assert.ok(cash>=0&&Number.isSafeInteger(a.amount))
      if(a.use==='pool')assert.ok(cash>=walletFloor)
      if(a.use==='loot')assert.ok(s.tales[a.ref!].people.includes(id))
    }
    assert.equal(cash,x.p.money)
  }
}
const first=newSeason()
assert.throws(()=>act(first,'pool.0.rope'))
const start=finish(first),s=act(start,'pool.1.rope')
assert.deepEqual(poolOptions(start.teams[1]),['rope'])
assert.throws(()=>act(start,'pool.1.iron'))
assert.throws(()=>act(start,'pool.0.seal'))
assert.throws(()=>act(start,'pool.0.xxx'))
assert.throws(()=>act(start,'pause.1'))
assert.deepEqual(poolOptions(act(start,'sign.1').teams[1]),['rope','tea'])
assert.equal(s.cash,start.cash)
assert.equal(s.master.sessions,1)
assert.equal(start.transfers.length+2,s.transfers.length)
assert.equal(vacancy(s,'forge'),0)
const x=sharedKit(s,s.teams[1])!
assert.equal(x.quality,1)
assert.deepEqual(s.pools[0].history[0].fees.map(a=>a.paid),[4,3])
assert.throws(()=>act(s,'buy.iron.0'))
assert.throws(()=>act(s,'equip.'+x.id+'.0'))
assert.throws(()=>act(s,'equip.'+x.id+'.store'))
assert.throws(()=>act(s,'pool.1.rope'))
assert.throws(()=>act(s,'pool.0.rope'))
const [a,b]=[s,act(s,'pause.1')].map(v=>finish(finish(finish(v))))
assert.deepEqual(a.pools[0].history.map(y=>y.quality),[1,2])
assert.ok(sharedKit(a,a.teams[1])?.shared)
assert.equal(b.pools[0].history.length,1)
assert.equal(vacancy(a,'forge')+1,vacancy(b,'forge'))
assert.equal(a.master.sessions,0)
assert.equal(a.cash,b.cash)
assert.deepEqual(play(parseRun(JSON.stringify({...newRun(),turns:[[],['pool.1.rope'],[],[]]}))),a)
const again=finish(act(b,'pause.1'))
assert.equal(again.pools[0].history.length,2)
const restored=act(s,'sign.1')
assert.ok(sharedKit(restored,restored.teams[1]))
quitTeam(restored,restored.teams[1],'Конец договора.')
assert.ok(!restored.kit.some(k=>k.id===x.id))
const band=applyPlan(start,['pool.0.iron','equip.1.0'])
const last=applyPlan(band,[0,1,2,3].map(id=>'move.'+id+'.-1'))
assert.ok(!last.kit.some(k=>k.shared))
assert.equal(last.kit.find(k=>k.id===1)?.owner,null)
const wait=structuredClone(b)
wait.pools[0].paused=false
wait.street.forge.used++
fillOrders(wait)
assert.match(wait.records.at(-1)!.title,/остались без замены/)
assert.equal(wait.pools[0].history.length,1)
assert.ok(quotePool(wait,team(wait,1),'rope',true).issue)
const poor=structuredClone(start)
person(poor,10).money=12
assert.deepEqual(shares(poor,team(poor,1),7),[])
const tired=structuredClone(start)
person(tired,10).mood=29
assert.deepEqual(shares(tired,team(tired,1),7),[])
const premium=finish(act(first,'offer.1.0.light'))
assert.ok(funds(premium).premium)
for(const v of [first,start,s,a,b,restored,again,band,last,premium])audit(v)
for(const style of styles)for(let i=0;i<3;i++)audit(simulate('Казна '+i,style).s)
console.log('Складчина · 28 балансов с кошельками, премии, 2 очереди, износ и заказ II ступени, пауза, отъезд и роспуск.')

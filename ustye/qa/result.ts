import assert from 'node:assert/strict'
import { newRun, newSeason } from '../sim/new'
import { settlement } from '../sim/result'
import { openStory } from '../sim/scenarios'
import { simulate, styles } from './play'
import { modes } from '../sim/data'
import { atlas } from '../sim/maze'
import { quote } from '../sim/forecast'
import { person, sum, xpNeed } from '../sim/core'
import { play } from '../sim/game'

const base=newSeason()
let checked=0
for(const [i,a] of atlas.entries())for(const seats of [2,3,6,8])for(const competing of [0,1,2,4])
for(const richness of [0,1,2,3])for(const demand of [0,4000])for(const order of ['work','press','seek','light'] as const){
  base.routes[i].richness=richness
  base.grain=demand
  const p=quote(base,i,order,Array.from({length:seats},(_,i)=>i),competing)
  const amount=(r:number,n:number,d:number)=>{
    const stretch=[.4,.6,.8,1][r],crowd=1/(1+n*.44)
    const size=seats>=6?1.12:seats<=2&&a.tier>3?.8:1
    const raw=a.price*stretch*crowd*size*modes[order].loot/100*(a.tier<=3&&d>=3200?.5:1)
    return Math.max(50,Math.round(raw/50)*50)
  }
  assert.equal(p.claim,amount(richness,competing,demand))
  assert.equal(p.full,amount(3,competing,demand))
  assert.equal(p.alone,amount(richness,0,demand))
  assert.equal(p.unsold,amount(richness,competing,0))
  checked++
}
const r=newRun()
assert.throws(()=>settlement(r,0))
r.turns.push(['build.clinic','reply.milen.ward','equip.1.0','equip.2.0','order.0.2.light'])
const day=settlement(r,0)
assert.equal(day.untouched!.collected,16)
assert.equal(day.result.collected,12)
assert.equal(day.changes.master,16)
assert.equal(person(day.result,2).injured,0)
assert.deepEqual(day.result.tales.map(x=>x.reasons.find(z=>z.factor==='Спор за жилу')?.amount),[200,250])
r.draft=['invalid']
assert.deepEqual(settlement(r,0),day,'draft cannot enter history')
const rescue=openStory(2)
rescue.turns.push(['rescue.0.1'])
const saved=settlement(rescue,7)
assert.equal(person(saved.result,0).status,'hired')
assert.equal(person(saved.untouched!,0).status,'dead')
const barge=openStory(3)
barge.turns.push(['order.2.4.light'])
const final=settlement(barge,8)
assert.deepEqual([final.result.end,final.result.collected,final.untouched!.end,final.untouched!.collected],['won',212,'lost',208])
let days=0,tales=0
for(const policy of styles){
  const r=simulate('Холодная',policy).run
  const saved=structuredClone(r)
  for(const [t,commands] of r.turns.entries()){
    const x=settlement(r,t)
    const a=x.morning,b=x.result,report=b.reports[t]
    const score=(m:typeof b.master)=>m.xp+sum(Array.from({length:m.level-1},(_,i)=>xpNeed(i+1)))
    assert.equal(x.changes.master,score(b.master)-score(a.master))
    assert.ok(x.forecast.low<=report.posted&&report.posted<=x.forecast.high)
    assert.equal(commands.length,x.history)
    assert.ok(x.changes.people.every(p=>p.xp>=0&&p.up>=0))
    assert.ok(x.changes.shops.every(w=>w.xp>=0&&w.up>=0))
    assert.deepEqual(b,play({...r,turns:r.turns.slice(0,t+1),draft:[]}))
    if(!commands.length)assert.deepEqual(b,x.untouched)
    if(!x.untouched)assert.ok(x.shortage>0)
    for(const z of b.tales.slice(a.tales.length)){
      const p=z.quote
      assert.equal(p.claim,Math.max(50,p.basic+p.mooring+p.scout+p.bonus+p.ore))
      assert.equal(z.gross,z.result.harvest-z.missed+z.extra)
      assert.equal(z.receipt*25,z.gross)
      const active=a.teams.find(g=>g.id===z.team)?.active
      if(active)assert.deepEqual(p,active.quote)
      tales++
    }
    days++
  }
  assert.deepEqual(saved,r)
}
console.log('Груз · '+checked+' цен, '+days+' декады, '+tales+' отчётов. Спор за жилу, спасение и смена финала 208 → 212 проверены.')

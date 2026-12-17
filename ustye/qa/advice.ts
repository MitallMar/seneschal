import assert from 'node:assert/strict'
import { atTable, exampleTrips } from '../sim/advice'
import { canPlan, effectOf, routeChoice } from '../sim/routes'
import { act, applyPlan, finish, play } from '../sim/game'
import { newSeason } from '../sim/new'
import { openStory } from '../sim/scenarios'
import { ledger } from '../sim/travel'
import { mark } from '../sim/core'
import { styles, simulate } from './play'

const a=newSeason()
assert.equal(atTable(a).worrisome,'mail')
const b=act(a,'reply.milen.home')
assert.equal(atTable(b).worrisome,'shelf')
const c=act(b,'equip.1.0')
assert.equal(atTable(c).worrisome,'lesson')
const d=act(c,'order.0.2.light')
assert.equal(atTable(d).worrisome,'shared')
const q=play(openStory(2))
assert.equal(atTable(q).worrisome,'rescue')
assert.equal(atTable(q).search?.deficit,3)
assert.equal(atTable(act(q,'rescue.0.1')).search?.deficit,-1)
assert.equal(atTable(play(openStory(0))).worrisome,'land')
let paths=0,days=0
const present=new Set<string>()
for(const kind of styles){
  const run=simulate('Холодная',kind).run
  let s=newSeason(run.start)
  for(const plan of run.turns){
    const evening=applyPlan(s,plan)
    for(const v of [s,evening]){
      const memory=structuredClone(v)
      const advice=atTable(v)
      assert.deepEqual(advice.figures,ledger(v))
      assert.equal(advice.remainder,Math.max(0,mark(v)-v.collected))
      present.add(advice.worrisome)
      for(const g of canPlan(v)){
        const sample=exampleTrips(v,g)
        assert.ok(sample.length<=3)
        for(const y of sample){
          const expected=effectOf(v,routeChoice(g,y.route,y.order))!
          assert.equal(y.total,expected.total)
          assert.deepEqual(y.view,expected.view)
          assert.ok(v.routes[y.route].reveal)
          paths++
        }
      }
      assert.deepEqual(memory,v,'advice changed a command')
      days++
    }
    s=finish(evening)
  }
}
assert.ok(present.size>=10)
console.log('Совет Эрлы · '+days+' сравнений и '+paths+' маршрутов. Темы · '+[...present].join(', '))

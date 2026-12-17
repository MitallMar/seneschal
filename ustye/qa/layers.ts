import assert from 'node:assert/strict'
import { byClimate, chartDifferences, charts } from '../sim/atlasbook'
import { openStory } from '../sim/scenarios'
import { act, applyPlan, finish, play } from '../sim/game'
import { preview } from '../sim/forecast'
import { canPlan, workModes } from '../sim/routes'
import { newSeason } from '../sim/new'
import { simulate, styles } from './play'
import { atlas } from '../sim/maze'

const r=openStory(1),s=play(r)
const timeline=charts(r,s)
assert.equal(timeline.length,7)
assert.equal(timeline[3].rows[7],undefined)
assert.equal(timeline[4].rows[7]?.weather,'night')
assert.equal(timeline[6].rows[7]?.weather,'rise')
const d=chartDifferences(timeline[4],timeline[6])
assert.ok(d.closed.some(x=>x.id===5))
const vi=preview(s,s.teams[0])
const ranges=byClimate(s,vi.job)
assert.deepEqual(ranges.valid.map(x=>x.clear),[60,60,70,80,80])
assert.equal(vi.clear,70)
assert.equal(ranges.clear,vi.clear)
assert.equal(ranges.valid.length,5)
assert.equal(ranges.variants.length,6)
assert.equal(ranges.variants.find(x=>x.current)!.allowed,false)
const memory=structuredClone(r)
const alternate=act(s,'order.0.4.work')
const withOrder=charts({...r,draft:['order.0.4.work']},alternate)
assert.deepEqual(withOrder.slice(0,6),timeline.slice(0,6))
assert.deepEqual(memory,r)
let forecasts=0,visible=0,shifts=0
for(const style of styles){
  const run=simulate('Холодная',style).run
  const days=charts(run,play(run))
  let a=newSeason(run.start)
  for(const [t,list] of run.turns.entries()){
    const b=applyPlan(a,list),day=days[t]
    for(const z of b.routes){
      const onPage=day.rows[z.id]
      if(!z.reveal){assert.equal(onPage,undefined);continue}
      visible++
      assert.equal(onPage?.weather,z.weather)
      assert.equal(onPage?.richness,z.richness)
      if(z.since===t&&z.since>0)shifts++
      for(const g of canPlan(b))for(const order of workModes(g)){
        const v=preview(b,{...g,route:z.id,order})
        const check=byClimate(b,v.job)
        assert.equal(check.clear,v.clear)
        assert.equal(check.injury,v.injured)
        assert.equal(check.missing,v.risk)
        assert.equal(check.valid.length*10,v.trials.length)
        assert.equal(check.variants.length,atlas[z.id].weather.length)
        forecasts++
      }
    }
    a=finish(b)
  }
}
console.log('Листы · '+forecasts+' прогнозов, '+visible+' видимых участков, '+shifts+' сдвигов. Горн закрыт, на VI проверены 5 вариантов возвращения.')

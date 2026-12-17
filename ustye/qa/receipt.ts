import assert from 'node:assert/strict'
import type { State } from '../sim/types'
import { mark, sum } from '../sim/core'
import { act, applyPlan, finish } from '../sim/game'
import { newSeason } from '../sim/new'
import { ledger, lineUp } from '../sim/travel'
import { capacity, outsideDemand } from '../sim/forecast'
import { canPlan, effectOf, otherRoutes, workModes } from '../sim/routes'
import { receipt } from '../sim/receipt'
import { payroll, staff, work } from '../sim/town'
import { simulate } from './play'

const near=(x:number,y:number)=>assert.ok(Math.abs(x-y)<1e-8,'Mismatch '+x+' vs '+y)
function exhaustive(s:State){
  const list=lineUp(s)
  assert.equal(list.filter(x=>x.due).length,2)
  const [a,b]=list
  const p=ledger(s,list)
  const test=new Map<number,number>()
  let missed=0,counts=0,ok=0
  const qty=(r:typeof a,i:number)=>{
    const x=r.view.trials[i]
    return x.harvest+(['safe','touch'].includes(x.kind)&&x.harvest>0&&r.offer?r.offer.value:0)
  }
  for(let i=0;i<10;i++)for(let j=0;j<10;j++){
    const total=qty(a,i)+qty(b,j)
    for(let w=0;w<100;w++)for(let u=0;u<100;u++){
      const n=Number(w<a.leak&&a.view.trials[i].harvest>50)+Number(u<b.leak&&b.view.trials[j].harvest>50)
      const short=Math.max(0,n-Number(s.street.market.path2==='one'))*50
      const x=total-short
      if(s.collected+x/25>=mark(s))ok++
      missed+=short
      counts++
      test.set(x,(test.get(x)||0)+1)
    }
  }
  assert.equal(counts,1000000)
  const d=p.dist
  assert.equal(test.size,d.curve.length)
  for(const x of d.curve)near(x.probability,(test.get(x.volume)||0)/counts)
  near(sum(d.curve.map(x=>x.probability)),1)
  near(d.missed,missed/counts)
  near(d.ok,ok/counts)
  near(d.amount,sum(list.map(x=>x.money)))
  const out=finish(s)
  assert.ok(test.has(out.reports.at(-1)!.posted))
  return counts
}
function across(){
  const s=finish(finish(newSeason()))
  const snapshot=structuredClone(s)
  let count=0
  for(const g of canPlan(s))for(const mode of workModes(g)){
    for(const row of otherRoutes(s,g,mode)){
      const command=(g.type==='free'?'offer':'order')+'.'+g.id+'.'+row.route+'.'+mode
      const changed=act(s,command)
      const r=ledger(changed)
      near(r.dist.ok,row.ok)
      near(r.likely/25,row.total)
      if(g.type!=='free'||g.order!==mode||g.route!==row.route)near(s.cash-changed.cash,row.charge)
      if(!row.view.stop)count++
    }
  }
  assert.ok(count>=12)
  assert.ok(effectOf(s,s.teams[0]))
  assert.deepEqual(s,snapshot)
}
across()
const s=finish(finish(newSeason()))
const sw=act(s,'order.0.3.work')
let total=0
for(const k of ['normal','now','audit'] as const){
  const x=act(sw,'weight.'+k)
  total+=exhaustive(x)
  assert.deepEqual(receipt(sw,lineUp(sw),k),ledger(x).dist)
}
const insured=structuredClone(sw)
work(insured,'market',50)
work(insured,'forge',20)
const b=applyPlan(insured,['path.market.two','path.market.one','refine.forge'])
b.effects.push({id:'broker',amount:14,until:7})
assert.ok(ledger(b).dist.missed>0)
assert.ok(ledger(b).dist.refining>0)
total+=exhaustive(b)
assert.equal(ledger(s).dist.ok,0)
assert.ok(ledger(sw).dist.ok>0)
assert.ok(ledger(act(sw,'weight.now')).dist.ok>=ledger(sw).dist.ok)
assert.equal(payroll(newSeason()).total,18)
const w=newSeason()
work(w,'forge',15)
assert.equal(staff(w,'forge').cost,2)
w.folks[0].stake={site:'forge',turn:0,amount:12}
assert.equal(staff(w,'forge').cost,1)
w.folks[0].status='left'
assert.equal(staff(w,'forge').cost,2)
const pier=simulate('Холодная','town','home','ink',false,{plot:'pier'}).s
assert.equal(capacity(pier),5000)
assert.equal(outsideDemand(pier),Math.max(0,5000-pier.grain))
console.log('OK · independently verified',total,'outcomes, 3 policies, shared insurance, refining, staff and pier')

import assert from 'node:assert/strict'
import type { Good, Site, State } from '../sim/types'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { person } from '../sim/core'
import { ferryman, technique } from '../sim/finds'
import { preview } from '../sim/forecast'
import { newSeason } from '../sim/new'
import { supply } from '../sim/town'
import { simulate } from './play'
import { ledger } from '../sim/travel'

function pursue(route:number,steady=true){
  const s=newSeason()
  for(const path of s.routes){path.reveal=true;path.permanent=true;path.seen=0}
  if(steady)s.routes[route].anchor=1
  for(const who of s.teams[0].members)person(s,who).skill=[18,18,18]
  const z=finish(act(s,'order.0.'+route+'.work'))
  assert.ok(z.teams[0].active?.find)
  return z
}
function found(s:State){return s.tales.find(x=>x.team===0)!.found!}
function materials(){
  for(const [route,id,maker,good] of [[5,'steel','forge','rope'],[6,'silver','loom','case'],[7,'lamp','lab','tea']] as [number,string,Site,Good][]){
    const v=pursue(route)
    assert.equal(v.teams[0].active!.find,id)
    const given=structuredClone(v.kit)
    const k=act(v,'signal.0.4')
    assert.throws(()=>act(k,'signal.0.0'))
    assert.throws(()=>act(k,'signal.0.5'))
    assert.throws(()=>act(v,'signal.0.6'))
    assert.equal(k.cash,v.cash-6)
    const sold=finish(k)
    assert.ok(found(sold).success&&sold.tales.find(x=>x.team===0)?.result.recovery)
    assert.ok(!technique(sold,maker))
    const declined=finish(v)
    assert.ok(!found(declined))
    const prepared=act(v,'signal.0.5')
    assert.equal(prepared.cash,v.cash-8)
    const learned=finish(prepared)
    assert.equal(found(learned).find,id)
    assert.ok(found(learned).success)
    assert.ok(technique(learned,maker))
    const open=learned.street[maker].level?learned:act(learned,'build.'+maker)
    const lesson=supply(open,good)
    assert.ok(lesson.lesson)
    assert.ok(open.street[maker].level>=2)
    const absent=structuredClone(open)
    absent.tales=[]
    assert.ok(supply(absent,good).quality<lesson.quality)
    assert.ok(supply(absent,good).max<lesson.max)
    const order=act(open,'buy.'+good+'.store')
    assert.equal(order.kit.at(-1)?.quality,lesson.quality)
    assert.ok(order.kit.at(-1)?.source.includes(lesson.lesson))
    assert.deepEqual(order.kit.slice(0,given.length),given)
    const insured=structuredClone(v)
    insured.deed={plot:'tower',paid:0,ordered:0,opening:0,unlocked:0,cost:0,xp:3,jobs:3}
    const free=act(insured,'signal.0.4')
    assert.equal(free.cash,v.cash)
    assert.equal(free.master.sessions,0)
    const extra=finish(free)
    assert.equal(extra.tales.find(x=>x.team===0)?.result.wagons,150)
    assert.ok(ledger(free).dist.curve.some(q=>q.volume===extra.reports.at(-1)?.posted))
  }
}
function lake(){
  assert.equal(pursue(7,false).teams[0].active!.find,'islet')
  const v=pursue(7)
  const again=finish(finish(v))
  assert.equal(again.teams[0].active!.find,'islet')
  const call=finish(act(again,'signal.0.4'))
  assert.equal(ferryman(call),0)
  const help=finish(act(again,'signal.0.5'))
  assert.equal(ferryman(help),3)
  assert.ok(help.tales.find(x=>x.found?.find==='islet')?.found?.success)
}
function history(){
  const {run}=simulate('Холодная','risky')
  const path={...run,turns:run.turns.slice(0,5),draft:[]}
  const out=play(path)
  assert.equal(out.teams[0].active?.find,'lamp')
  const short=applyPlan(out,['signal.0.5'])
  const save=parseRun(JSON.stringify({...path,draft:['signal.0.5']}))
  assert.deepEqual(play(save),short)
  const end=finish(short)
  assert.ok(technique(end,'lab'))
  const island=play({...run,turns:run.turns.slice(0,7)})
  assert.equal(island.teams[0].active?.find,'islet')
  assert.ok(island.teams[0].active?.echo)
  const easy=act(island,'signal.0.4')
  assert.ok(preview(easy,easy.teams[0]).clear>=preview(island,island.teams[0]).clear)
  const hard=act(island,'signal.0.5')
  assert.equal(ferryman(finish(hard)),0)
  assert.ok(preview(hard,hard.teams[0]).clear<preview(easy,easy.teams[0]).clear)
}
materials()
lake()
history()
console.log('OK · finds, exclusive messages, clock, deep recipes, wagon receipts, rescue, saved and failed responses')

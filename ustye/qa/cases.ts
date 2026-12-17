import assert from 'node:assert/strict'
import { addLoad, crewRank, lesson, method, protect } from '../sim/crews'
import { aim, capital, settleIn } from '../sim/settlers'
import { compare, readyAs } from '../sim/compare'
import { freeCash, gear, meetLeft, person } from '../sim/core'
import { deck, makeJob, preview, trial } from '../sim/forecast'
import { act, applyPlan, finish, parseRun } from '../sim/game'
import { cards } from '../sim/maze'
import { newRun, newSeason } from '../sim/new'
import { echoOf, leaveTrace, traceAt, traceFor } from '../sim/traces'
import { morale } from '../sim/people'
import { explain } from '../sim/reasons'
import { give } from '../sim/town'
import type { State, Team } from '../sim/types'

function fitting(){
  const priceCheck=(s:State,g:Team,remove=-1)=>{
    const original=structuredClone(s)
    const v=compare(s,g,remove)
    assert.deepEqual(original,s)
    for(const x of v.list){
      const changed=applyPlan(s,x.commands)
      const route=readyAs(changed.teams[g.id],g)
      assert.deepEqual(x.view,preview(changed,route))
      assert.equal(x.fee,freeCash(s)-freeCash(changed))
      assert.equal(x.visit,meetLeft(s)-meetLeft(changed))
    }
    return v
  }
  const s=newSeason(),f=priceCheck(s,{...s.teams[0],route:3})
  assert.ok(f.before.stop)
  assert.ok(!f.list.find(x=>x.commands[0]==='equip.3.0')!.view.stop)
  const full=applyPlan(s,['equip.1.0','equip.2.0','equip.3.0'])
  assert.ok(!priceCheck(full,full.teams[0]).list.some(x=>x.item))
  const swap=priceCheck(full,full.teams[0],1).list.find(x=>x.item==='iron')!
  assert.equal(swap.commands.length,2)
  const ready=applyPlan(full,swap.commands)
  assert.deepEqual(gear(ready,ready.teams[0]).map(x=>x.good),['seal','cloak','iron'])
  const r={...newRun(),draft:swap.commands,draftSlices:[2]}
  // The two commands are a single UI gesture on a full load.
  r.draft=['equip.1.0','equip.2.0','equip.3.0',...r.draft]
  r.draftSlices=[1,1,1,2]
  assert.deepEqual(parseRun(JSON.stringify(r)),r)
  assert.throws(()=>parseRun(JSON.stringify({...r,draftSlices:[1,1,1,1]})))
  assert.throws(()=>parseRun(JSON.stringify({...r,draftSlices:[0,5]})))
}
function grade(){
  const s=newSeason()
  const x=give(s,'rope',3,4,0,'Кузня')
  const easy=makeJob(s,s.teams[0])
  assert.ok(!explain(s,easy,trial(s,easy,cards.rope,s.routes[easy.route].weather)).some(a=>a.factor.includes('Крючья')))
  s.teams[0].route=2
  const j=makeJob(s,s.teams[0]),climate=s.routes[j.route].weather
  const p=trial(s,j,cards.rope,climate)
  assert.deepEqual(p.boosts[0].add,[0,0,1])
  assert.equal(trial(s,j,cards.hunt,climate).boosts.length,0)
  x.quality=5
  const advanced=makeJob(s,s.teams[0])
  assert.deepEqual(trial(s,advanced,cards.rope,climate).boosts[0].add,[0,0,2])
  assert.deepEqual(trial(s,j,cards.rope,climate),p)
  x.owner=null
  const alt=trial(s,makeJob(s,s.teams[0]),cards.rope,climate)
  const omit=explain(s,j,p).find(a=>a.factor.includes('Крючья'))!
  assert.ok(omit)
  assert.equal(omit.kind,alt.kind)
  assert.equal(omit.amount,alt.harvest)
  assert.deepEqual(omit.add,[0,0,3])
}
function terms(){
  const s=newSeason()
  const a=act(s,'sign.1')
  s.teams[1].pay=1
  const b=applyPlan(s,['offer.1.0.seek','sign.1'])
  assert.equal(a.cash,b.cash)
  assert.equal(a.master.sessions,b.master.sessions)
  assert.equal(b.teams[1].pay,1)
  assert.ok(finish(applyPlan(s,['order.0.0.rest','order.0.1.seek'])).teams[0].order==='seek')
  const high=structuredClone(s),usual=structuredClone(s)
  high.street.bath.level=usual.street.bath.level=4
  high.street.bath.path2='two'
  usual.street.bath.path2='one'
  const p=person(high,0)
  p.pull=9
  assert.ok(!preview(high,high.teams[0]).stop)
  p.pull=10
  assert.match(preview(high,high.teams[0]).stop,/Тяга/)
  p.pull=0
  morale(high);morale(usual)
  assert.equal(person(usual,0).mood,person(high,0).mood+2)
}
function marks(){
  const s=newSeason(),g=s.teams[0]
  g.route=2
  g.order='seek'
  const first=finish(s)
  const x=first.tales.find(t=>t.team===g.id)!
  assert.equal(x.left?.code,'marks')
  assert.equal(traceAt(first,2)?.team,g.id)
  assert.equal(traceFor(first,4,2)[0].code,'marks')
  const j=makeJob(first,g)
  const alt={...j,team:1}
  const climate='calm'
  assert.deepEqual(trial(first,j,cards.fold,climate).boosts[0].add,[1,0,0])
  assert.deepEqual(trial(first,alt,cards.fold,climate).boosts[0].add,[2,0,0])
  const o=trial(first,alt,cards.quiet,climate)
  const hurt=leaveTrace(j,{...o,kind:'wound'})!
  assert.equal(hurt.code,'pack')
  const grab={...alt,order:'light' as const,trails:[hurt]}
  assert.equal(trial(first,grab,cards.quiet,climate).salvage,100)
  assert.equal(trial(first,{...grab,order:'work'},cards.quiet,climate).salvage,0)
  const noise=leaveTrace({...j,order:'press'},o)!
  assert.equal(noise.code,'noise')
  const alarm={...j,trails:[noise]}
  assert.deepEqual(trial(first,alarm,cards.wet,climate).boosts[0].add,[0,-1,0])
  assert.equal(trial(first,{...alarm,supply:['seal']},cards.wet,climate).boosts.length,0)
  first.t+=2
  assert.ok(!traceAt(first,2))
  assert.equal(trial(first,alt,cards.fold,climate).boosts[0].add[0],2,'snapshot')
  first.tales.push({...x,route:7,turn:2,via:5,lead:0})
  assert.equal(echoOf(first,7,0,5)?.move,'repeat')
  assert.equal(echoOf(first,7,1,5)?.move,'answer')
  assert.equal(echoOf(first,7,0,6)?.move,'cross')
  for(const [lead,via] of [[0,5],[1,5],[0,6]]){
    const echo=echoOf(first,7,lead,via)!
    assert.equal(deck(first,{...j,echo,route:7},'mist').filter(c=>c===echo.card).length,2)
  }
}
function roles(){
  const initial=newSeason()
  assert.throws(()=>act(initial,'method.0.relay'))
  const pair=applyPlan(initial,['hire.12','hire.14','form.12.14'])
  const weak=makeJob(pair,pair.teams[2]).bonus.find(x=>x.why.includes('Кому держать щит'))!
  assert.deepEqual(weak.add,[0,-1,0])
  const ready=finish(act(pair,'order.2.0.train'))
  const bond=makeJob(ready,ready.teams[2]).bonus.find(x=>x.why.includes('Кому держать щит'))!
  assert.deepEqual(bond.add,[0,1,0])
  assert.equal(ready.teams[2].joint[14],2)
  assert.ok(person(ready,14).memory.some(x=>x.text.includes('Ормак заслоняет')))
  let s=initial
  for(let i=0;i<3;i++)s=finish(s)
  assert.equal(crewRank(s.teams[0]),2)
  assert.ok(s.teams[1].tactic)
  assert.throws(()=>act(s,'method.1.pack'))
  for(const k of ['pack','mentor','relay']){
    const t=act(s,'method.0.'+k),g=t.teams[0]
    assert.throws(()=>act(t,'method.0.pack'))
    assert.ok(method(g,[0,1]))
    assert.ok(!method(g,[0,12]))
    const a=makeJob(t,g)
    switch(k){
    case 'pack':assert.equal(addLoad(a),50);assert.equal(addLoad({...a,caution:1}),0);break
    case 'mentor':assert.equal(lesson(a,2,2),3);assert.equal(lesson(a,0,2),0);break
    case 'relay':{
      assert.equal(protect(a.art,-1),0)
      assert.equal(protect(a.art,-2),1)
      g.fame=24
      assert.equal(protect(method(g,[0,1]),-4),2)
      break
    }
    }
  }
  const p=person(initial,5)
  p.money=100
  assert.ok(aim(initial,p).ready)
  const cash=initial.cash
  settleIn(initial)
  assert.equal(p.money,100-capital)
  assert.equal(p.stake?.site,'homes')
  assert.equal(initial.street.homes.xp,4)
  assert.equal(initial.cash,cash)
  const same=structuredClone(initial)
  settleIn(initial)
  assert.deepEqual(initial,same)
}
roles()
marks()
fitting()
grade()
terms()
console.log('OK · compared preparations, linked commands, masterwork, local comparison, contracts, retention, trail, echoes, group growth, bonds, settlers')

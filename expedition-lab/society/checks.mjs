import test from 'node:test'
import assert from 'node:assert/strict'
import {society,run} from './society.mjs'
import {balance,Ledger} from './audit.mjs'
import {options,mobility,reserve,marchDose} from './navigation.mjs'
import {record,outlook} from './knowledge.mjs'
import {local,account} from './scale.mjs'
import {History} from './session.mjs'
import {DAY,YEAR,cap,places} from './common.mjs'
import {request,incident,timeline,playerView,reality,choose,H} from './dara.mjs'

test('repeated emptiness lowers estimate, revival changes it, stale or future evidence is rejected',()=>{
  const b={}
  for(let n=0;n<6;n++)record(b,0,{t:48*n,stock:0,nest:0},20,{visit:n})
  const m=b[0]
  assert.ok(m.rate<.01)
  assert.equal(outlook(m,250,20).units,0)
  assert.ok(outlook(m,10000,20).probe)
  record(b,0,{t:300,stock:5,nest:0},20,{source:'witness',received:302})
  assert.ok(b[0].rate>m.rate&&b[0].changed===1)
  assert.equal(record(b,0,{t:299,stock:0},20,{source:'second',received:303}),false)
  assert.throws(()=>record(b,0,{t:330,stock:4},20,{received:320}))
  assert.equal(b[0].stock,5)
})
test('self extraction is not negative growth and duplicate rumours do not count twice',()=>{
  const b={}
  record(b,1,{t:1,stock:1},10,{visit:2})
  record(b,1,{t:2,stock:0},10,{visit:2})
  assert.equal(b[1].samples+b[1].blanks,0)
  const copy={t:30,stock:1}
  record(b,1,copy,10,{source:'world.person.8',received:40})
  assert.equal(record(b,1,copy,10,{source:'world.person.8',received:41}),false)
  assert.equal(b[1].samples,1)
})
test('no view into unseen stock, incidents, closures or a hidden change of regime',()=>{
  for(let seed=1;seed<=64;seed++){
    const a=society(seed,{n:1}),b=society(seed,{n:1,growth:0,renew:DAY})
    for(const s of b.sites){s.stock=0;s.nest=4;s.blocked=100;s.store=5}
    b.events.push({n:888,key:'secret'})
    const start=a.groups[0].at
    run(a,start);run(b,start)
    assert.deepEqual(account(a,0),account(b,0))
    const h=a.groups[0].at-a.t
    run(a,h-1);run(b,h-1)
    assert.deepEqual(account(a,0),account(b,0))
    run(a,1);run(b,1)
    assert.notDeepEqual(account(a,0),account(b,0))
    const snapshot=account(a,0)
    snapshot.log.length=0
    assert.ok(account(a,0).log.length)
  }
})
test('reactivation is not announced to the captains',()=>{
  const cold=society(1847,{growth:0}),thaw=society(1847,{growth:0,renew:10*YEAR+DAY})
  for(const w of [cold,thaw])run(w,10*YEAR+DAY)
  assert.notDeepEqual(cold.sites,thaw.sites)
  assert.ok(!thaw.times.firstTake)
  assert.deepEqual(thaw.people,cold.people)
  assert.deepEqual(thaw.groups,cold.groups)
  run(thaw,YEAR)
  assert.ok(thaw.times.discovery>=thaw.c.renew&&thaw.times.firstTake>=thaw.times.discovery)
  assert.ok(thaw.totals.resume)
})
test('public information alone changes target under different ambitions and risk',()=>{
  const w=society(),a=w.groups[0],p=cap(w,a)
  const choose=(risk,aim)=>options({...p,risk,aim},a,0,{ward:20,rope:true,guard:2,scout:true}).list[0].i
  // A lead or a familiar valuable crystal. Keep risk and the two public options fixed.
  p.known=places.map((_,i)=>i===1?1:i===2?2:0)
  a.focus='nut'
  p.book[2]={stock:1,rate:0,t:0,nest:0,source:'self',blanks:0}
  assert.equal(choose(1,0),2)
  assert.equal(choose(1,1),2) // a specialist values this find even as a guide
  a.focus='ore'
  assert.equal(choose(1,0),2)
  assert.equal(choose(1,1),1)
  // Two ore sites. The short approach has a strong nest, the long one is clear.
  p.known=places.map((_,i)=>i===0||i===3?2:0)
  a.focus='ore'
  for(const i of [0,3])p.book[i]={stock:1,rate:0,t:0,nest:i===0?4:0,source:'self',blanks:0}
  assert.equal(choose(1,0),3)
  assert.equal(choose(5,0),0)
})
test('unseen district grants neither resource title nor actual contents until visited',()=>{
  const w=society(7051)
  run(w,YEAR,-1,(v,n)=>v.events.some(e=>e.n>n&&e.key==='hint'))
  const id=w.events.findLast(e=>e.key==='hint').teams[0]
  const lead=account(w,id).known.find(x=>x.clue)
  assert.ok(lead)
  assert.equal(lead.kind,null)
  assert.equal(lead.record,null)
  run(w,90*DAY)
  assert.ok(w.totals.explore&&w.totals.multiple&&w.totals.camp&&w.totals.detour)
})
test('loaded detour, time and dose veto even with outward road available',()=>{
  assert.equal(reserve(9,marchDose(0,4,34,'out'),34,3,1).ok,false)
  assert.equal(reserve(9,marchDose(0,4,34,'out',20),34,3,1,20).ok,true)
  assert.equal(reserve(9,0,44).ok,false)
  const w=society(),a=w.groups[0],p=cap(w,a)
  p.known=places.map((_,i)=>i===2?2:0)
  const crew=mobility(w,a)
  assert.equal(options(p,a,0,{...crew,rope:false}).list.length,0)
  assert.ok(options(p,a,0,{...crew,rope:true}).list.length)
})
test('one independent year of receipt, member, kit and issued medical packet accounting',()=>{
  const w=society(1847),ledger=new Ledger()
  ledger.check(w)
  for(let t=0;t<YEAR;t++){
    run(w,1,t%2?'all':-1)
    ledger.check(w)
    balance(w,t%DAY===0)
  }
  assert.deepEqual(w,run(society(1847),YEAR))
})
test('members at a joint stop have distinct positions and changing scale cannot duplicate contact',()=>{
  const w=society(7051)
  run(w,YEAR,-1,(v,n)=>v.events.some(e=>e.n>n&&e.key==='meet'))
  const i=w.events.findLast(e=>e.key==='meet').i
  const before=structuredClone(w)
  const group=local(w,i)
  assert.ok(group.actors.length>=10)
  assert.equal(new Set(group.actors.map(x=>x.x+'/'+x.y)).size,group.actors.length)
  group.truth.stock=999
  group.actors.length=0
  assert.deepEqual(w,before)
  run(w,400,i);run(before,400)
  assert.deepEqual(w,before)
})
test('replay and cancellation at work are exact, stale commands cannot apply twice',()=>{
  const h=new History(1847)
  h.advance(100,-1,v=>v.active.some(id=>v.groups[id].phase==='site'))
  const a=h.w.groups.find(x=>x.phase==='site'),t=h.w.t,raw=h.save()
  const draft=h.preview(a.id,'back')
  assert.equal(draft.groups[a.id].phase,'back')
  h.cancel()
  assert.equal(h.save(),raw)
  h.preview(a.id,'back');h.commit()
  assert.throws(()=>h.commit())
  h.advance(1300,'all')
  assert.deepEqual(History.open(h.save()).w,h.w)
  h.rewind(t)
  assert.equal(h.save(),raw)
  assert.throws(()=>h.preview(0,'prefer',9))
  h.advance(1000)
  assert.deepEqual(h.w,run(society(1847),t+1000))
})
test('careers, negotiated help and opt-in losses are distinct',()=>{
  const w=run(society(1847),20*YEAR)
  balance(w,true)
  assert.ok(w.people.some(p=>p.beginner&&p.commanded>0&&p.ends>p.commanded&&p.led>0))
  assert.ok(w.totals.clash&&w.totals.ally&&w.totals.cover&&w.totals.report&&w.totals.rescue&&w.totals.storeUse)
  assert.equal(w.totals.lost,undefined)
  const danger=run(society(1847,{fatal:true}),10*YEAR,'all')
  balance(danger,true)
  assert.ok(danger.totals.lost>0)
  assert.equal(danger.people.filter(p=>p.state==='lost').length,danger.totals.lost)
})
test('dry years leave abandoned sites and mergers, with a unique destination for every member',()=>{
  const w=run(society(7051,{growth:0}),50*YEAR)
  balance(w,true)
  assert.ok(w.totals.disband&&w.totals.merge)
  assert.ok(w.sites.some(s=>s.peak>=3&&s.stage===0))
  assert.ok(w.groups.some(a=>a.absorbed!=null))
})
test('Dara: input matches exactly, no leaked report or outcome, missed rescue is not an obituary',()=>{
  const late=timeline(request,incident,choose(request,'help',31*H,48*H))
  assert.deepEqual(playerView(late,108000-1).mail,[])
  assert.deepEqual(playerView(late,108000).mail,[request])
  assert.equal(reality(late,43*H).outcome.outcome,'withdrawal_with_injury')
  assert.equal(playerView(late,48*H-1).decision.arrived_at_s,null)
  assert.equal(playerView(late,48*H).decision.arrived_at_s,48*H)
  assert.equal(playerView(late,48*H).witnessed.length,1)
  assert.equal(playerView(late,61*H-1).mail.length,1)
  assert.equal(playerView(late,61*H).mail[1].resolved_at_s,43*H)
  for(const h of [25,29,30,35,43,59]){
    const actors=reality(late,h*H).people
    assert.equal(new Set(actors.map(x=>x.uid)).size,4)
  }
  assert.throws(()=>choose(request,'help',29*H,38*H))
  assert.throws(()=>choose(request,'decline',31*H,38*H))
  assert.throws(()=>timeline(request,{...incident,relay:false},late.decision))
})
test('Dara: no intervention, delayed aid, exact deadline and competing rescue',()=>{
  const answer=choose(request,'help',31*H,43*H)
  assert.equal(timeline(request,incident,answer).result.outcome,'player_rescue')
  assert.equal(timeline(request,{...incident,patrol:true},answer).result.outcome,'patrol_rescue')
  const baseline=timeline().result
  assert.deepEqual(timeline(request,incident,{...answer,arrived_at_s:43*H+1}).result,baseline)
  assert.deepEqual(timeline(request,incident,choose(request,'ignore',31*H)).result,baseline)
  assert.equal(timeline(request,{...incident,blocked:false}).messages.length,1)
  assert.equal(timeline(request,{...incident,relay:false}).messages.length,1)
})

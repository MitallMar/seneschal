import test from 'node:test'
import assert from 'node:assert/strict'
import {create,duel,step,advance,plan,scene,people,load,Session,ports,routes} from './world.mjs'

test('two arrivals, one final parcel, all switch boundaries and load',()=>{
  const ref=advance(duel(),10)
  assert.equal(ref.counts.meet,1)
  assert.equal(ref.counts.take,1)
  assert.deepEqual(ref.teams.map(a=>a.delivered),[0,5000])
  for(let t=0;t<=10;t++) {
    const s=new Session(duel())
    s.run(t)
    const before=structuredClone(s.w)
    const view=scene(s.w,0)
    if(t===4){
      assert.equal(view.actors.length,6)
      assert.equal(new Set(view.actors.map(x=>x.x+','+x.y)).size,6)
      assert.equal(view.incidents.filter(x=>x.kind==='meet').length,1)
    }
    view.site.stock=999
    assert.deepEqual(s.w,before)
    const reloaded=Session.open(s.save())
    for(let i=t;i<10;i++)reloaded.run(1,i%2?0:-1)
    assert.deepEqual(reloaded.w,ref)
  }
})
test('cancel, commit exactly once, replay and discard future',()=>{
  const s=new Session(duel())
  s.run(4)
  const before=s.save()
  const fork=s.preview(1)
  assert.equal(fork.teams[0].bag.length,1)
  s.cancel()
  assert.equal(s.save(),before)
  assert.throws(()=>s.commit())
  s.preview(1);s.commit()
  assert.throws(()=>s.commit())
  assert.throws(()=>s.preview(0))
  s.run(6)
  assert.deepEqual(s.w.teams.map(a=>a.delivered),[5000,0])
  const q=Session.open(s.save())
  q.rewind(5);q.run(6)
  assert.deepEqual(q.w,s.w)
  q.rewind(4)
  assert.equal(q.save(),before)
  q.run(7)
  assert.deepEqual(q.w,advance(duel(),11))
})
test('unseen stock, nest, receipts and traces never enter a decision or personal log',()=>{
  for(let seed=0;seed<100;seed++){
    const a=create(seed,1),b=structuredClone(a)
    for(const s of b.sites){s.stock=0;s.nest=4;s.trace={t:0,owner:22}}
    b.events.push({ids:[22],kind:'hurt'})
    step(a);step(b)
    const elapsed=a.c.routes[a.teams[0].route].out-1
    advance(a,elapsed);advance(b,elapsed)
    assert.deepEqual(a.teams,b.teams)
    assert.deepEqual(a.events,b.events.filter(e=>e.ids.includes(0)))
    step(a);step(b)
    assert.notDeepEqual(a.teams[0].memory,b.teams[0].memory)
  }
})
test('no feasible route, no automatic descent after rest',()=>{
  const w=create(7,1,{blocked:routes.map((_,i)=>i)})
  advance(w,96)
  assert.equal(w.teams[0].trip,0)
  assert.ok(w.counts.wait>0)
  const v=duel()
  v.c.blocked=[0]
  assert.equal(plan(v.c,v.teams[0],0).i,-1)
})
test('forecast reserves the loaded return, including before a delay',()=>{
  ports['world.test']=({dose,phase,seconds})=>{
    const d=phase==='rest'?0:dose+seconds/3600
    return {safe:d<=9,ready:true,dose:d}
  }
  const w=duel()
  w.c.depth='world.test'
  w.c.routes[0].back=5
  assert.equal(plan(w.c,w.teams[0],0).i,-1)
  w.c.routes[0].back=4
  w.sites[0].nest=1
  w.teams.pop()
  advance(w,12)
  assert.equal(w.teams[0].last,'Запас на подъём')
  assert.equal(w.sites[0].taken,0)
})
test('stale memory, real tracks and healing across absence',()=>{
  const w=advance(create(1847,10,{absentUntil:720}),720)
  assert.equal(w.teams[0].trip,0)
  assert.deepEqual(w.teams[0].memory,{})
  assert.ok(w.counts.take&&w.counts.grow&&w.counts.nest&&w.counts.hurt)
  assert.ok(w.events.some(e=>e.msg.includes('свежие следы')))
  step(w)
  assert.equal(w.teams[0].trip,1)
  const m=advance(duel(),5)
  advance(m,48)
  assert.equal(m.teams[1].memory[0].stock,0)
})
test('one-year independent receipt ledger, every member, injury, dose and tier',()=>{
  const w=create(),open=new Map(),seen=new Set(),sold=new Set()
  let grams=0,seq=0
  for(let t=1;t<=8760;t++){
    step(w,t%3?'all':-1)
    for(let j=w.events.length-(w.seq-seq);j<w.events.length;j++){
      const e=w.events[j]
      assert.equal(e.id,++seq)
      if(e.kind==='take'){
        assert.ok(!seen.has(e.receipt));seen.add(e.receipt)
        open.set(e.receipt,[e.ids[0],e.grams,e.carrier])
      }
      if(e.kind==='return'){
        let batch=0
        for(const id of e.receipts){
          const [owner,g]=open.get(id)
          assert.equal(owner,e.ids[0]);batch+=g
          sold.add(id);open.delete(id)
        }
        assert.equal(batch,e.grams);grams+=batch
      }
    }
    const ids=new Set(),gear=new Set()
    let held=0
    for(const a of w.teams){
      const bag=load(w.c,a)
      assert.ok(bag.grams<=bag.capG&&bag.ml<=bag.capMl&&a.dose<=440&&a.elapsed<=96)
      for(const p of people(w,a)){
        ids.add(p.id);gear.add(p.item.id)
        assert.equal(p.hurt,a.injured===p.slot)
        for(const lot of p.cargo){
          assert.equal(open.get(lot.id)[2],p.id);held++
        }
      }
    }
    assert.equal(ids.size,60);assert.equal(gear.size,60);assert.equal(open.size,held)
    for(const s of w.sites)assert.equal(s.initial+s.grown,s.stock+s.taken)
  }
  assert.equal(sold.size+open.size,w.counts.take)
  assert.equal(grams,w.teams.reduce((s,a)=>s+a.delivered,0))
  assert.deepEqual(w,advance(create(),8760))
})
test('exactly one meeting even across multiple hours, injury and return are persistent',()=>{
  const w=create(1847)
  let injury=false,shared=false
  for(let t=0;t<2000;t++){
    const old=w.seq,prior=w.pairs
    step(w,'all')
    for(const k in w.pairs)if(prior[k]){
      shared=true
      const [i,a,b]=k.split('-').map(Number)
      assert.ok(!w.events.some(e=>e.id>old&&e.kind==='meet'&&e.route===i&&e.ids.includes(a)&&e.ids.includes(b)))
    }
    if(!injury&&w.counts.hurt){
      const a=w.teams.find(x=>x.injured>=0)
      const copy=structuredClone(w)
      assert.equal(people(copy,a)[2].activity,'Ранен')
      advance(copy,a.injury-w.t-1)
      assert.equal(copy.teams[a.id].phase,'rest')
      assert.equal(copy.teams[a.id].injured,2)
      step(copy)
      assert.equal(copy.teams[a.id].injured,-1)
      injury=true
    }
  }
  assert.ok(shared&&injury)
})
test('altered cargo in saved state is rejected',()=>{
  const s=new Session(duel())
  s.run(5)
  s.w.teams[1].bag.push({...s.w.teams[1].bag[0]})
  assert.throws(()=>Session.open(s.save()),/Replay/)
})

import {notebook} from './world.mjs'
test('private notebook cannot be evicted by distant events, returned data is detached',()=>{
  const a=create(1847,10,{absentUntil:720}),b=create(1847,1,{absentUntil:720})
  advance(a,723);advance(b,723)
  assert.ok(a.seq>512)
  assert.deepEqual(notebook(a,0),notebook(b,0))
  step(a);step(b)
  const obs=notebook(a,0)
  assert.equal(obs.records[0].units,0)
  assert.equal(obs.records[0].traceSeconds,720*3600)
  assert.equal(notebook(b,0).records[0].units,12)
  obs.events.splice(0);obs.records[0].units=55
  assert.ok(notebook(a,0).events.length)
  assert.equal(notebook(a,0).records[0].units,0)
})
test('paired absence and nest intervention at hour 778 isolate the cause of the second return',()=>{
  for(const n of [10,1]){
    const w=advance(create(1847,n,{absentUntil:720}),778)
    if(n===10){
      assert.ok(w.events.some(e=>e.t===775&&e.ids.includes(3)&&e.route===8&&e.kind==='clear'))
      assert.ok(w.events.some(e=>e.t===776&&e.ids.includes(3)&&e.route===8&&e.kind==='hurt'))
    }
    assert.equal(w.teams[0].delivered,n===10?0:5000)
    assert.equal(w.sites[8].stock,32)
    assert.equal(w.sites[8].nest,n===10?3:4)
    for(const nest of [3,4]){
      const copy=structuredClone(w)
      copy.sites[8].nest=nest
      advance(copy,38,8)
      const a=copy.teams[0]
      assert.equal(a.hurt,nest===4?1:0)
      assert.equal(a.delivered-w.teams[0].delivered,nest===4?0:10000)
      assert.equal(a.meetingCount,0)
    }
  }
})
test('ignoring the other team changes ownership only when a visible claim matters',()=>{
  const w=duel()
  w.teams[1].risk=1;w.teams[0].risk=5
  const b=structuredClone(w);b.c.meetings=false
  advance(w,10,0);advance(b,10,0)
  assert.equal(w.teams[1].last,'Уступили более смелым')
  assert.equal(b.teams[1].delivered,5000)
  assert.equal(w.teams[0].delivered,5000)
  assert.equal(w.counts.meet,b.counts.meet)
})
test('depletion and replenishment do not change a remote captain’s old report',()=>{
  const w=duel()
  w.c.growth=100
  advance(w,24)
  assert.equal(w.sites[0].stock,1)
  assert.equal(w.teams[1].memory[0].stock,0)
  assert.equal(w.teams[1].memory[0].t,5)
  advance(w,9)
  assert.equal(w.teams[1].phase,'rest')
  assert.ok(w.counts.wait)
})
test('separate mass, volume, rope and supply vetoes',()=>{
  for(const capacity of [[[4900,3000]],[[5000,2999]]]){
    const w=duel();w.c.capacity=capacity
    assert.equal(plan(w.c,w.teams[0],0).i,-1)
  }
  const w=duel();w.c.routes[0].rope=true
  assert.equal(plan(w.c,w.teams[1],0).i,-1)
  w.c.hours=8
  assert.equal(plan(w.c,w.teams[0],0).i,-1)
})

import assert from 'node:assert/strict'
import {lab as L} from './lib.mjs'
const {publicView:v,command:doIt,newLab:create,serialize,reopen}=L
const run=(s,...steps)=>steps.reduce((a,x)=>doIt(a,...x),s)
const clone=s=>reopen(serialize(s))
const eq=(a,b)=>assert.equal(JSON.stringify(a)===JSON.stringify(b),true,'projection changed')
const test=(name,f)=>{f();console.log('OK '+name)}
test('real passages, six hands, ward, duties and light',()=>{
  const s=create()
  assert.equal(v(s).people.length,6)
  assert.equal(v(s,{lens:'personal',writer:2}).records.some(n=>n.kind==='road'),false)
  const rows=L.audition(s)
  assert.equal(rows.find(r=>r.key==='ward').crew[2].count,0)
  assert.ok(rows[0].crew[2].count>0)
  assert.ok(rows[0].crew[0].count>rows.at(-1).crew[0].count)
  assert.equal(rows.length,8)
  for(const name of Object.keys(L.MAPS)){
    const b=create({map:name})
    assert.equal(v(b).sight.place.name,L.terrain(name).places[2].name)
    assert.equal(v(b).records.filter(n=>n.kind==='road').some(n=>!n.line),false)
  }
})
test('independent pairs A/B, local/private channels and fixed reports',()=>{
  for(const job of Object.keys(L.JOBS))for(const pair of [false,true]){
    const [a,b]=['A','B'].map(world=>{
      const s=create({world})
      return run(s,['buy','skipper'],['send',job,'east',pair,false])
    })
    eq(v(a),v(b));eq(v(clone(a)),v(clone(b)))
    assert.notEqual(JSON.stringify(v(a,{lens:'eyes'})),JSON.stringify(v(b,{lens:'eyes'})))
    assert.throws(()=>doIt(a,'team','report'))
    const aa=run(a,['team','radio'],['team','report'])
    const bb=doIt(b,'team','return')
    assert.ok(v(aa).records.length>v(a).records.length)
    assert.notDeepEqual(v(aa).records,v(bb).records)
    assert.equal(v(doIt(aa,'team','return')).records.length,v(aa).records.length)
    assert.equal(v(aa).away.team.length,pair?2:1)
  }
  const [a,c]=['A','C'].map(world=>run(create({world}),['send','turn','east',false,false],['team','return']))
  eq(v(a),v(c))
  assert.ok(!v(a).rows.east.chosen.to)
  assert.equal(v(a).routes.some(p=>p.line.some(r=>r.k==='east')),false)
  for(const phase of ['missing','late']){
    const s=doIt(a,'send','missing','east',true,false,phase)
    assert.throws(()=>doIt(s,'team','return'))
    const next=run(s,['team',phase==='missing'?'search':'wait'],['team','return'])
    assert.ok(v(next).records.some(n=>n.resolved))
  }
})
test('all faults, anchors, dispute and correction',()=>{
  const ideal=create({world:'A'}),eye=L.observe(ideal,'east',ideal.pos)
  for(const mode of Object.keys(L.MISTAKES)){
    let s=run(ideal,['fault',mode],['walk','east'])
    const group=v(s).rows.east
    const n=group?.list.find(n=>n.source==='Тихон')
    if(mode==='miss'){assert.equal(n,undefined);continue}
    assert.ok(n)
    if(mode==='bearing')assert.ok(Math.abs(n.angle-eye.angle)>=40)
    if(mode==='length')assert.ok(n.metres>1.5*eye.metres)
    if(['position','lost'].includes(mode)){
      assert.ok(v(s).lost)
      assert.equal(v(s).routes.length,0)
      s=doIt(s,'locate','match')
      assert.equal(v(s).lost,false)
    }
    if(['merge','duplicate','position','loop','lost'].includes(mode)){
      assert.ok(group.disputed)
      s=doIt(s,'decide','east','correct',n.id)
      assert.equal(v(s).rows.east.chosen.to,eye.to)
    }
    if(mode==='bearing'||mode==='length'){
      assert.ok(group.disputed)
      s=doIt(s,'decide','east','expert',n.id)
      assert.equal(v(s).rows.east.chosen.source,'Картограф')
      s=doIt(s,'decide','east','doubt')
      assert.ok(v(s).rows.east.disputed)
    }
  }
})
test('historical snapshots and damaged ink',()=>{
  const s=create({scenario:'campaign'})
  const before=JSON.stringify(v(s,{version:0}).records)
  const travel=run(s,['walk','inner'],['walk','neck'],['walk','west'])
  const after=clone(travel)
  after.hidden.variant='B'
  assert.equal(before,JSON.stringify(v(after,{version:0}).records))
  assert.ok(v(travel).rows.west.reasons.some(r=>r.includes('перемена')))
  const restored=doIt(after,'restore',0)
  assert.equal(v(restored).rows.west.chosen.state,'open')
  assert.equal(v(restored).records.length,v(after).records.length)
  const faded=doIt(s,'depart',30,'coal')
  const fixed=doIt(s,'depart',30,'spell')
  assert.ok(v(faded).faded>v(fixed).faded)
  for(const tier of Object.keys(L.TIERS)){
    const aged=create({scenario:'old',tier})
    assert.equal(v(aged).rows.west.age.fresh,tier==='top')
    assert.ok(v(aged).records.some(n=>n.kind==='pattern'))
  }
})
test('departure, retained and lost sheets',()=>{
  const s=run(create(),['send','mark','east',false,false],['team','silent'])
  assert.ok(!v(s).rows.east)
  for(const how of ['share','leave','death']){
    const n=doIt(s,'guide',how)
    assert.equal(!!v(n).rows.east,how==='share')
    assert.equal(v(n,{lens:'personal',writer:0}).records.length,0)
    assert.ok(v(n).rows.inner)
  }
})
test('market, counterfeit test, related rumours, sale and withheld vein',()=>{
  const s=create({scenario:'trade'})
  assert.equal(v(s).rows.east.independent,1)
  assert.equal(v(s).rows.east.repeated,1)
  const fake=v(s).rows.west.chosen
  const checked=doIt(s,'verify',fake.id)
  assert.ok(v(checked).checks[0].fake)
  assert.throws(()=>doIt(checked,'sell',fake.id,'Обоз'))
  for(const o of v(create()).offers){
    const t=doIt(create(),'buy',o.id,'east')
    assert.ok(v(t).records.some(n=>n.source===o.name))
    assert.throws(()=>doIt(t,'buy',o.id,'east'))
  }
  const rich=doIt(create(),'walk','east')
  const q=v(rich).quotes.find(q=>q.n.k==='east')
  const sale=doIt(rich,'sell',q.n.id,'Обоз')
  assert.ok(v(sale).coins>v(rich).coins&&v(sale).secrecy.secret)
  assert.throws(()=>doIt(sale,'sell',q.n.id,'Обоз'))
  const again=doIt(sale,'sell',q.n.id,'Артель')
  assert.ok(v(again).sales[1].price<v(again).sales[0].price)
  const lode=doIt(sale,'sell',v(sale).records.find(n=>n.kind==='ore').id,'Гильдия')
  assert.ok(!v(lode).secrecy.secret)
})
test('accelerated, policies, cargo, interruptions and no double debit',()=>{
  let t=doIt(create({scenario:'blank'}),'buy','skipper')
  assert.ok(v(t).routes.every(r=>r.reason))
  t=doIt(t,'policy','market')
  const q=v(t).routes.find(r=>r.id==='inner.neck.west')
  assert.ok(q&&!q.reason)
  const a=doIt(t,'start',q.id)
  assert.equal(v(a).run.paused,'blocked')
  assert.equal(v(a).receipts.length,3)
  const mid=doIt(clone(a),'resume','manual')
  assert.equal(v(mid).coins,v(a).coins)
  assert.equal(v(mid).t,v(a).t)
  assert.throws(()=>doIt(mid,'resume','manual'))
  let back=run(create(),['guide','share'],['policy','own'])
  assert.ok(v(back).routes.every(r=>r.reason))
  back=run(back,['policy','crew'],['load',32000,true],['start','neck.inner'])
  assert.equal(v(back).run.paused,'carry')
  const helped=doIt(clone(back),'resume','assist')
  assert.equal(v(helped).coins,v(back).coins-3)
  assert.equal(v(helped).receipts.length,3)
})
test('Dara: agreed absolute times, open and late windows, choices',()=>{
  const boot=(world,window)=>run(create({scenario:'dara',world,window}),['dara','help'])
  const [a,b]=['A','B'].map(w=>doIt(boot(w,25200),'dara','scout','short'))
  eq(v(a),v(b))
  assert.notDeepEqual(v(a,{lens:'eyes'}).dara.away,v(b,{lens:'eyes'}).dara.away)
  const rescue=run(clone(a),['dara','receive'],['dara','travel','relay'],['dara','travel','relay'])
  assert.equal(rescue.dara.resolution.outcome,'evacuated')
  assert.equal(rescue.dara.choice.arrived_at_s,108000+3600+9900)
  const late=run(boot('A',14400),['dara','travel','oral'],['dara','travel','oral'])
  assert.equal(late.dara.resolution.outcome,'late_evacuation')
  for(const choice of ['ignore','decline']){
    const r=doIt(create({scenario:'dara'}),'dara',choice)
    assert.equal(r.dara.choice.arrived_at_s,null)
    assert.equal(r.dara.resolution.event_id,L.REQUEST.event_id)
  }
})
test('years: common seeds, turnover, options',()=>{
  const paid=L.years({policy:'paid',span:20}),heirs=L.years({policy:'heirs',span:20})
  eq(paid,L.years({policy:'paid',span:20}))
  assert.equal(paid.metrics.departures,heirs.metrics.departures)
  assert.ok(paid.metrics.trades&&heirs.metrics.inherited)
  assert.equal(paid.metrics.payments,paid.metrics.revenue)
  assert.ok(paid.story.length>3)
})

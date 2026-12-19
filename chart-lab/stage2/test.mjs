import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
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
  const raw=run(create({scenario:'blank'}),['walk','inner'],['walk','inner'])
  const faded=doIt(raw,'depart',30,'coal')
  const fixed=doIt(raw,'depart',30,'spell')
  const later=doIt(fixed,'depart',365,'coal')
  assert.equal(v(later,{version:0}).records.length,v(fixed,{version:0}).records.length)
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
  assert.equal(v(helped).coins,v(back).coins-5)
  assert.equal(v(back).receipts.length,1)
  assert.equal(v(helped).receipts[1].coins,3)
  assert.throws(()=>doIt(clone(helped),'resume','assist'))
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

test('receipt supersedes an old instruction exactly once',()=>{
  let s=create({scenario:'default'})
  const old=v(s).rows.west.chosen.id
  s=run(s,['decide','west','trust',old],['send','turn','west',true,false])
  const open=q=>v(q).routes.some(p=>p.id==='west'&&!p.reason)
  assert.ok(open(s))
  s=doIt(clone(s),'team','return')
  assert.equal(v(s).rows.west.chosen.state,'blocked')
  assert.equal(v(s).decisions.filter(n=>n.mode==='stop').length,1)
  assert.ok(!open(s))
  assert.ok(!open(doIt(s,'decide','west','trust',old)))
  assert.ok(!open(doIt(s,'restore',0)))
})
test('real quotes vs signed scouts and a complete non-mining round trip',()=>{
  const {examples,withoutOre:o}=L.tradeTrials()
  assert.equal(o.minerals,0);assert.equal(o.net,29);assert.equal(o.again,0)
  assert.ok(examples[1].seconds<examples[0].seconds&&examples[1].coins>examples[0].coins)
  assert.ok(examples[5].groupRisk&&!examples[4].groupRisk)
  const rows=L.inkTrials()
  assert.ok(rows.every(t=>t.media[0].saved<=t.media[1].saved&&t.media[1].saved<=t.media[2].saved))
  assert.equal(rows[3].dated[2].roads,0)
  assert.ok(rows[3].dated[2].patterns)
})

test('silent return, departure, damage and an unrelated observation reveal no counts',()=>{
  const journey=world=>run(create({world}),['send','evacuation','east',true,false],['team','silent'])
  let [a,b]=['A','B'].map(journey)
  assert.notEqual(a.sheets.Тихон.length,b.sheets.Тихон.length)
  eq(v(a),v(b))
  eq(v(doIt(a,'guide','death')),v(doIt(b,'guide','death')))
  for(const step of [['walk','neck'],['walk','inner'],['depart',365,'coal']]){
    a=doIt(clone(a),...step);b=doIt(clone(b),...step);eq(v(a),v(b))
  }
})
test('unpublished originals, buyer turnover and repeated sale of the same secret',()=>{
  const paper={id:31,owner:3}
  const offers={mine:paper}
  L.withdrawOffer(offers,'mine',12,paper)
  assert.deepEqual(offers.mine,paper)
  L.withdrawOffer(offers,'mine',3,paper)
  assert.equal(offers.mine,undefined)
  let a=doIt(create(),'walk','east')
  const quote=(state,kind)=>v(state).quotes.filter(q=>q.n.kind===kind&&['ore','east'].includes(q.n.k)).at(-1)
  a=doIt(a,'sell',quote(a,'ore').n.id,'Обоз')
  a=doIt(a,'sell',quote(a,'road').n.id,'Обоз')
  a=run(a,['walk','east'],['walk','east'])
  for(const kind of ['ore','road']){
    assert.ok(quote(a,kind).duplicate)
    assert.throws(()=>doIt(a,'sell',quote(a,kind).n.id,'Обоз'))
  }
})
test('fixed expedition snapshot and separately observed landing',()=>{
  const s=create({scenario:'exercise',world:'A',fault:'miss'})
  assert.equal(L.observe(s,'west',s.pos).state,'open')
  for(const tier of Object.keys(L.TIERS)){
    const a=create({scenario:'campaign',tier})
    const first=v(a,{version:0}).records.find(n=>n.gate)
    const next=v(a).records.find(n=>n.gate&&n.trip===2)
    assert.equal(first.gate.number,next.gate.number)
    assert.equal(first.gate.offset,0)
    if(tier==='top')assert.equal(next.gate.offset,0)
    else assert.ok(next.gate.offset>=5&&next.gate.offset<=15)
  }
})

test('false dead end, partial disproof, automatic gate and explicit resolution',()=>{
  let s=clone(create({world:'B',scenario:'dead'}))
  const old=v(s).rows.west.chosen
  assert.ok(old.claim==='deadend'&&old.metres===29&&!old.to&&!old.mark)
  assert.equal(v(s).routes.some(r=>r.id==='west'),false)
  s=run(s,['send','turn','west',false,false],['team','return'])
  let row=v(s).rows.west
  assert.equal(row.chosen.state,'bend')
  assert.ok(row.reasons.some(r=>r.includes('тупик')))
  assert.equal(v(s).routes.some(r=>r.id==='west'),false)
  s=run(clone(s),['send','mark','west',false,false],['team','return'])
  row=v(s).rows.west
  assert.equal(row.chosen.state,'open')
  assert.equal(v(s).routes.find(r=>r.id==='west').reason,'Нужно решение по спору')
  s=doIt(s,'decide','west','trust',row.chosen.id)
  assert.ok(v(s).routes.some(r=>r.id==='west'&&!r.reason))
  assert.deepEqual(v(s).records.find(n=>n.id===old.id),old)
})
test('selected alternate entrance and the receipt for a single item in barter',()=>{
  let s=create()
  assert.throws(()=>doIt(s,'send','bypass','west',true,false,'normal','inner'))
  assert.throws(()=>doIt(s,'send','bypass','west',true,false,'normal','west'))
  s=run(s,['send','bypass','west',true,false,'normal','east'],['team','return'])
  assert.ok(v(s).rows.east&&v(s).secrecy.secret)
  const sheet=v(s).rows.east.chosen
  const sold=doIt(s,'sell',sheet.id,'Гильдия',true)
  const q=v(sold)
  assert.ok(q.secrecy.secret&&!q.sales[0].sent.secret)
  assert.equal(q.sales.length,1);assert.equal(q.sales[0].sent.k,'east')
  assert.ok(q.bought.some(b=>b.id==='scribe'&&b.paid===0))
  assert.equal(q.coins,v(s).coins)
})

test('value of information on a stable upper road and disclosure to multiple clients',()=>{
  const {upper:[scout,buy],options}=L.tradeTrials()
  assert.ok(buy.arrived&&scout.arrived&&buy.coins<scout.coins&&buy.seconds<scout.seconds)
  assert.ok(options[0].saleOption<options[0].privateOption)
  assert.ok(options.at(-1).saleOption>options.at(-1).privateOption)
  assert.equal(options.at(-1).price,options.reduce((sum,n)=>sum+n.received,0))
})
test('unshared and subsequently issued originals survive packing and historic delivery',()=>{
  let x=run(create(),['send','mark','east',false,false],['team','silent'],['walk','neck'],['walk','inner'],['depart',30,'spell'])
  const old=v(x,{version:0}).records
  eq(x,clone(x))
  x=doIt(clone(x),'guide','share')
  eq(old,v(clone(x),{version:0}).records)
  const copy=v(x).records.find(n=>n.kind==='road'&&n.k==='east')
  assert.ok(copy.trip===1&&copy.edition===2&&copy.at<copy.received)
  const bad=JSON.parse(serialize(x))
  bad.sheets.Рута[0]=1e7
  assert.throws(()=>reopen(JSON.stringify(bad)))
})

test('three marked sections on Cavern14 floor, no navigation graph',()=>{
  const base=JSON.parse(readFileSync(new URL('../../dolya-3d/confluence.json',import.meta.url)))
  assert.equal(base.config.Seed,3417)
  assert.equal(base.step_m,2.5)
  assert.equal(base.order,'east,south')
  const floor=[]
  for(let i=0;i<base.tiles.length;i+=2)
    for(let n=0;n<base.tiles[i];n++)floor.push(base.tiles[i+1])
  assert.equal(floor.length,base.width*base.height)
  let edges=0,samples=0
  for(const name of Object.keys(L.MAPS)){
    const nodes=[base.plan.air[name==='azure'?1:3].slice(0,2)]
    for(const edge of Object.values(L.terrain(name).edges)){
      edges++
      const line=edge.line.map(p=>p.map((m,i)=>nodes[edge.a][i]+m/base.step_m))
      if(nodes[edge.b])assert.deepEqual(nodes[edge.b],line.at(-1))
      nodes[edge.b]=line.at(-1)
      for(let i=1;i<line.length;i++)for(let j=0;j<=100;j++){
        const [x,y]=line[i].map((x,k)=>Math.round(line[i-1][k]+(x-line[i-1][k])*j/100))
        assert.equal(floor[y*base.width+x],1,name+' '+edge.k+' '+x+','+y)
        samples++
      }
    }
    assert.equal(nodes.length,5)
  }
  assert.equal(edges,17)
  console.log('Cavern14 dry-floor samples',samples)
})

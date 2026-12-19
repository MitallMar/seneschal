// Run the model extracted from the same standalone HTML that the player opens.
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {createRequire} from 'node:module'
import assert from 'node:assert/strict'
const raw=readFileSync(resolve(process.argv[2]||'../out','Atlas.html'),'utf8')
const source=raw.slice(raw.indexOf('const fixture='),raw.indexOf('function drawChart('))
const {fixture,referee,campaign,advice,reopen}=Function(source+';return {fixture,referee,campaign,advice,reopen}')()
const make=(seed,...tape)=>campaign(fixture,seed,tape)
const clone=g=>reopen(fixture,g.save())
const run=(g,...actions)=>actions.forEach(a=>g.act(a))
const find=(g,state)=>g.view().records.find(n=>n.state===state)
const lenses=['book','guide','mage','outside','eyes','rear']
const all=g=>[1,2,3].flatMap(v=>lenses.map(k=>g.view(v,k)))
const plan=g=>advice(g.view())
const same=(a,b)=>{assert.deepEqual(a.view(),b.view());assert.deepEqual(plan(a),plan(b))}
const here=make(0).view(3,'eyes').vision
assert.equal(Object.keys(here.cells).length,158)
assert.equal(Object.values(here.cells).includes(5),false)
assert.deepEqual(here.p,[158,132])
assert.deepEqual(fixture.traces.neck[0],[163,106])
assert.deepEqual(fixture.traces.home[0],[154,71])
assert.deepEqual(fixture.traces.east.at(-1),fixture.traces.west.at(-1))
const tile=(x,y)=>+fixture.rows[y-51][x-122]
for(const id in here.cells) {
  const x=id%200,y=Math.floor(id/200)
  assert.equal(tile(x,y),here.cells[id])
  assert.ok(Math.hypot(x-158,y-132)*fixture.step<=60)
}
assert.equal(tile(180,124),1)
assert.ok(!here.cells[124*200+180]) // around rock, within 60 m
console.log('Crop & sight OK. Visible cells at the notch:',Object.keys(here.cells).length)
for(let seed=0;seed<3;seed++){
  const g=make(seed), past=[g.view(1),g.view(2)]
  assert.ok(!advice(past[0]).east.rows.length)
  assert.equal(advice(past[1]).east.pick.state,'dead')
  assert.ok(g.view(3,'mage').records.every(n=>n.k==='camp'&&!n.line))
  assert.equal(g.view(3,'mage').records.length,2)
  assert.ok(g.view(3,'guide').records.some(n=>n.line))
  assert.equal(plan(g).home,189)
  assert.equal(plan(g).west.seconds,621)
  assert.equal(plan(g).east.seconds,null)
  assert.throws(()=>g.act('order/west'))
  assert.throws(()=>g.act('deep/east'))
  run(g,'buy','meet')
  assert.equal(g.view(3,'outside').records.length,3)
  assert.deepEqual(g.view().shared,[{to:'Мирон',k:'neck',metres:73,line:fixture.traces.neck,observed:19,day:19,trip:3,t:31200}])
  assert.equal(clone(make(seed)).view().picks.east,make(seed).view().picks.east)
  assert.equal(find(g,'sketch').day,17)
  assert.equal(find(g,'sketch').received.day,19)
  assert.ok(plan(g).east.conflict&&plan(g).west.conflict)
  assert.equal(plan(g).west.seconds,621)
  assert.throws(()=>g.act('buy'))
  assert.throws(()=>g.act('meet'))
  run(g,'choose/east/'+find(g,'sketch').id)
  assert.equal(plan(g).east.seconds,729)
  assert.throws(()=>g.act('order/east'))
  run(g,'choose/east/none','replace')
  assert.equal(plan(g).east.seconds,null)
  assert.equal(g.view(3,'guide').records.length,1)
  assert.equal(g.view(3,'guide').who,'Яра')
  assert.equal(plan(g).near,120)
  assert.equal(plan(g).far,360)
  assert.ok(g.view().records.some(n=>n.k==='west'&&n.author==='Тихон'))
  assert.deepEqual(past,[g.view(1),g.view(2)])
  assert.deepEqual(all(g),all(clone(g)))
  assert.deepEqual(all(g),all(make(0,...JSON.parse(g.save()).tape)))
  const paper=g.view()
  paper.records[0].reason='tampered'
  assert.notEqual(g.view().records[0].reason,'tampered')
}
console.log('Versions, copies, outsider receipts, choices, refusal and replacement OK')
for(const k of ['west','east']){
  const a=make(0,'buy','send/'+k,'link'),b=make(1,'buy','send/'+k,'link')
  same(a,b)
  assert.deepEqual(a.view(3,'mage'),b.view(3,'mage'))
  assert.deepEqual(a.view(3,'rear'),b.view(3,'rear'))
  assert.deepEqual(a.view(3,'rear').vision,here)
  assert.deepEqual(a.view(3,'outside'),b.view(3,'outside'))
  assert.notDeepEqual(a.view(3,'eyes'),b.view(3,'eyes'))
  assert.notDeepEqual(a.view(3,'guide'),b.view(3,'guide'))
  assert.throws(()=>a.act('signal'))
  assert.throws(()=>a.act('replace'))
  assert.throws(()=>a.act('order/home'))
  same(clone(a),clone(b))
  const before=a.view().records.length
  run(a,'link','signal')
  assert.throws(()=>a.act('signal'))
  assert.equal(a.view().records.length,before+1)
  run(a,'back');run(b,'back')
  assert.equal(a.view().records.length,before+1)
  assert.notDeepEqual(plan(a),plan(b))
  const blocked=k==='west'?a:b,open=k==='west'?b:a
  assert.ok(plan(blocked)[k].blocked)
  assert.throws(()=>blocked.act('deep/'+k))
  assert.throws(()=>blocked.act('order/'+k))
  assert.ok(plan(open)[k].bend)
  assert.ok(!plan(open)[k].ready)
  const n=plan(open)[k].seen
  assert.ok(!n.metres&&!n.cells[146*200+151])
  assert.equal(n.line.length,4)
  assert.throws(()=>open.act('order/'+k))
  assert.deepEqual(all(clone(open)),all(open))
  run(open,'deep/'+k,'back')
  const result=plan(open)[k]
  assert.equal(result.ready,true)
  assert.equal(result.margin,k==='east'?33:159)
  assert.equal(result.seconds,k==='east'?747:621)
  assert.equal(plan(open).reserve,780)
  run(open,'order/'+k)
  assert.ok(open.view().intent)
  assert.deepEqual(open.view(),clone(open).view())
  console.log(k,'blocked and open; window',result.seconds,'s, margin',result.margin,'s')
}
const tape=['buy','send/east','back']
const early=make(0,...tape),late=make(2,...tape)
assert.deepEqual(all(early),all(late))
assert.equal(plan(late).east.pick.state,'bend')
assert.deepEqual(plan(late),plan(clone(late)))
run(early,'deep/east');run(late,'deep/east')
same(early,late)
run(early,'back');run(late,'back')
assert.ok(plan(early).east.ready)
assert.ok(plan(late).east.blocked)
assert.equal(plan(late).east.seconds,null)
const slow=make(0,'replace',...tape,'deep/east','back')
assert.equal(plan(slow).east.margin,-47)
assert.throws(()=>slow.act('order/east'))
run(slow,'order/home')
assert.equal(slow.view().intent.seconds,189)
const low=make(1,...Array(8).fill('wait'))
assert.throws(()=>low.act('wait'))
assert.throws(()=>low.act('send/east'))
run(low,'order/home')
assert.equal(low.view().intent.margin,31)
assert.throws(()=>reopen(fixture,'{"format":"charts/0"}'))
assert.throws(()=>make(0,'link'))
assert.throws(()=>make(0,'choose/west/charts-1'))
console.log('Hidden second obstacle, partial disproof, reserve limits, safe return OK')
if(process.argv[3]){
  const fc=createRequire(resolve(process.argv[3],'package.json'))('fast-check')
  // Only pre-report actions, same orders to worlds A and B. Model of allowed events
  // is deliberately independent of the app buttons.
  const choice=fc.constantFrom('buy','meet','replace','wait','choose/east/none','send/west','send/east','link')
  fc.assert(fc.property(fc.array(choice,{minLength:1,maxLength:18}),actions=>{
    const a=make(0),b=make(1),used=new Set()
    let separated=false,elapsed=0
    for(const cmd of actions){
      if(['buy','meet','replace'].includes(cmd)&&used.has(cmd))continue
      if(['replace','wait'].includes(cmd)&&separated)continue
      if(cmd==='link'&&!separated)continue
      if(cmd==='wait'&&elapsed+120>991)continue
      if(cmd.startsWith('send')){
        if(separated||elapsed+(used.has('replace')?120:80)>991)continue
        separated=true
      }
      if(cmd==='wait')elapsed+=120
      used.add(cmd)
      run(a,cmd);run(b,cmd)
    }
    same(a,b)
    same(a,clone(a));same(b,clone(b))
    if(!separated)assert.deepEqual(all(a),all(b))
  }),{seed:3417,numRuns:120,endOnFailure:true})
  console.log('fast-check 120 paired traces, seed 3417 OK')
}

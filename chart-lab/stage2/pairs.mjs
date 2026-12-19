// Paired checks on the full captain projection, including the parts currently
// off screen. Each pair gets the same commands and a different hidden world.
import assert from 'node:assert/strict'
import {lab as L} from './lib.mjs'
import {resolve,join} from 'node:path'
import {mkdirSync,writeFileSync} from 'node:fs'
const out=resolve(process.argv[2]||'../out/stage2')
mkdirSync(out,{recursive:true})
const save=(name,data)=>writeFileSync(join(out,name+'.json'),JSON.stringify(data,null,2))
const {command:act,newLab:start,publicView:view}=L
const after=(s,...commands)=>commands.reduce((a,[action,...params])=>act(a,action,...params),s)
const restored=s=>L.reopen(L.serialize(s))
const same=(x,y)=>JSON.stringify(x)===JSON.stringify(y)
const checks={pairs:0,identical:0,eyesDiffer:0,deliveredDiffer:0,phase:{},jobs:{},byMap:{}}
function compare([a,b],config,phase){
  if(!same(view(a),view(b)))throw Error('Projection differs '+JSON.stringify({config,phase}))
  checks.identical++
}
const pressure=Object.keys(L.PRESSURES)
const seeds=[3417,1847,7049]
for(const map of Object.keys(L.MAPS))for(const seed of seeds)for(const tier of ['middle','deep','limit']){
  for(const k of ['west','east'])for(const job of Object.keys(L.JOBS))for(const pair of [false,true]){
    const config={map,seed,tier,k,job,pair}
    const n=checks.pairs++,level=['risk','normal','missing','late','risk'][n%5]
    checks.jobs[job]=(checks.jobs[job]||0)+1
    checks.byMap[map]=(checks.byMap[map]||0)+1
    let games=['A','B'].map(world=>{
      let s=start({world,map,seed,tier,scenario:['fork','default','dead'][n%3]})
      if(n%4===0)s=act(s,'buy','skipper')
      s=act(s,'pressure',pressure[n%pressure.length])
      return s
    })
    compare(games,config,'order')
    const second=job==='bypass'?(k==='east'?'west':'east'):''
    games=games.map(s=>act(s,'send',job,k,pair,false,level,second))
    compare(games,config,'split')
    games=games.map(restored)
    compare(games,config,'reopen')
    const phase=view(games[0]).away.phase
    checks.phase[phase]=(checks.phase[phase]||0)+1
    if(phase!=='normal'){
      games=games.map(s=>act(s,'team',phase==='late'?'wait':'search'))
      compare(games,config,'wait')
    }
    const [x,y]=games.map(s=>view(s,{lens:'eyes'}).away.eyes)
    if(!same(x,y))checks.eyesDiffer++
    for(const s of games)assert.throws(()=>act(s,'team','report'))
    const reports=games.map(s=>view(act(s,'team','return')).records)
    if(!same(...reports))checks.deliveredDiffer++
    games=games.map(s=>act(s,'team','silent'))
    compare(games,config,'silent')
    games=games.map(s=>act(restored(s),'guide',n%2?'death':'leave'))
    compare(games,config,'replacement')
    games=games.map(s=>after(s,['walk','neck'],['walk','inner'],['depart',30,n%2?'coal':'ink']))
    compare(games,config,'newTrip')
  }
}
assert.equal(checks.pairs,864)
assert.ok(checks.eyesDiffer&&checks.deliveredDiffer&&checks.phase.missing&&checks.phase.late)
save('pairs',checks)
console.log(JSON.stringify(checks))

function rescue(world,hours,...commands){
  const game=after(start({scenario:'dara',world,window:hours*3600}),...commands.map(step=>['dara',...step]))
  const d=view(restored(game)).dara
  return {world,hours,decision:d.choice,resolution:d.resolution,margin_s:d.deadline-d.now,documents:d.records}
}
const examples=[
  rescue('A',7,['help'],['scout','short'],['receive'],['travel','relay'],['travel','relay']),
  rescue('A',6,['help'],['scout','short'],['receive'],['travel','relay'],['travel','relay']),
  rescue('A',6,['help'],['travel','relay'],['travel','relay']),
  rescue('A',4,['help'],['travel','oral'],['travel','oral']),
  rescue('B',4,['help'],['travel','short'],['travel','short']),
  rescue('C',10,['help'],['travel','oral'],['travel','relay'],['travel','relay']),
  rescue('A',7,['decline']),rescue('A',7,['ignore'])
]
assert.deepEqual(examples.map(q=>q.margin_s),[900,-2700,900,-9000,3600,12900,25200,0])
for(const row of examples){
  assert.deepEqual(Object.keys(row.decision),['event_id','choice','decided_at_s','arrived_at_s'])
  assert.deepEqual(Object.keys(row.resolution),['event_id','resolved_at_s','outcome'])
  assert.ok(row.documents.every(d=>d.received>=d.at))
}
save('exchange',{event:L.REQUEST,examples})
const survey=start({scenario:'fork',world:'A'})
const report=after(survey,['send','mark','east',false,false],['team','return'])
const q=view(report).rows.east.chosen
const barter=act(report,'sell',q.id,'Обоз',true)
const sale=view(barter).sales[0]
assert.equal(sale.sent.kind,'road')
assert.ok(view(barter).secrecy.secret)
save('examples',{audition:L.audition(survey),ink:L.inkTrials(),trade:L.tradeTrials(),delivered:q,barter:sale})
console.log('8 rescue timelines, provenance and barter, ink and field trials OK')

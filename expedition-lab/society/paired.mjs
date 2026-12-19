// Match the exact single-destination calendar of phase 1. Only the estimate is substituted.
import {create,step} from '../world.mjs'
import {seeds} from '../../dolya/economy05/design.mjs'
import {record,outlook} from './knowledge.mjs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'

const archived=process.argv[2]?JSON.parse(readFileSync(process.argv[2],'utf8')):null
const digest=w=>createHash('sha256').update(JSON.stringify(w)).digest('hex')
function run(seed,growth,model,thaw=0) {
  const w=create(seed,10,{growth})
  const books=w.teams.map(()=>({}))
  const estimate=(id,i,t,cap)=>{
    const m=books[id][i]
    if(m&&model==='rate')return Math.min(cap,m.stock+(t-m.t)*m.rate/24)
    if(m&&model==='pause')return outlook({...m,rate:cap/20},t,cap).units
    return outlook(m,t,cap,model==='fixed').units
  }
  let before=null,first=null
  for(let h=1;h<=1095*24;h++){
    if(h===thaw+1&&thaw){before=digest(w);w.c.growth=5}
    const from=w.seq
    step(w,-1,null,model==='archive'?null:estimate)
    for(let n=w.events.length-(w.seq-from);n<w.events.length;n++){
      const e=w.events[n]
      if(e.kind==='take'&&thaw&&h>thaw&&first===null)first=h-thaw
      if(e.kind!=='see'&&e.kind!=='take'&&e.kind!=='clear'&&e.kind!=='back')continue
      const a=w.teams[e.ids[0]],i=e.route
      record(books[a.id],i,a.memory[i],w.c.routes[i].prior,{visit:a.trip})
    }
  }
  for(const s of w.sites)assert.equal(s.initial+s.grown,s.stock+s.taken)
  const sum=k=>w.teams.reduce((s,a)=>s+a[k],0)
  return {seed,model,growth,thaw,depart:sum('trip'),returns:sum('returns'),
    empty:sum('empty'),pct:100*sum('empty')/sum('returns'),kg:sum('delivered')/1000,
    waits:sum('wait'),rates:books.flatMap(b=>Object.values(b).map(m=>m.rate)),
    first,before,hash:digest(w)}
}
const pairs=[]
for(const seed of seeds){
  for(const [growth,v] of [[0,'dry'],[5,'base'],[20,'lush']]){
    const a=run(seed,growth,'archive'),b=run(seed,growth,'fixed'),c=run(seed,growth,'learn')
    assert.equal(a.hash,b.hash)
    if(archived)assert.equal(a.hash,archived.runs[v].find(x=>x.seed===seed).hash)
    pairs.push(a,c,run(seed,growth,'rate'),run(seed,growth,'pause'))
  }
  const warm=run(seed,0,'learn',24*730)
  assert.ok(warm.first>0)
  pairs.push(warm)
}
function describe(rows){
  const mean=k=>rows.reduce((s,r)=>s+r[k],0)/rows.length
  return Object.fromEntries(['depart','returns','empty','pct','kg','waits','first'].map(k=>[k,mean(k)]))
}
const summary={}
for(const r of pairs){
  const key=r.model+'-'+r.growth+'-'+r.thaw
  if(!summary[key])summary[key]=describe(pairs.filter(x=>x.model===r.model&&x.growth===r.growth&&x.thaw===r.thaw))
}
console.log(JSON.stringify({summary,pairs},null,2))

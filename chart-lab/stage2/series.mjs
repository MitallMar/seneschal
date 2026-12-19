import {lab as L} from './lib.mjs'
import {writeFileSync,mkdirSync} from 'node:fs'
import {resolve,join} from 'node:path'
import {performance} from 'node:perf_hooks'
import assert from 'node:assert/strict'
const dir=resolve(process.argv[2]||'../out/stage2')
mkdirSync(dir,{recursive:true})
const data=[],timings=[]
const spanList=[20,35,50],maps=Object.keys(L.MAPS),seeds=[3417,1847,7049]
const policies=Object.keys(L.POLICIES_YEARS)
const t0=performance.now()
function run(config){
  const begin=performance.now()
  const r=L.years(config)
  const ms=performance.now()-begin
  const {metrics:m,final:v,distribution:dist,periods,belts}=r
  assert.equal(m.visits,r.span*r.count*4)
  assert.equal(m.payments,m.revenue)
  assert.equal(m.trades*3,m.revenue)
  assert.equal(m.missed+m.lost,m.wrong)
  assert.equal(m.wrong+m.oriented,m.visits)
  assert.equal(m.surveys,v.records)
  assert.equal(m.savedSeconds,m.visits*380-m.surveys*380-m.lost*600)
  assert.equal(periods.reduce((sum,p)=>sum+p.corrections,0),m.corrected)
  assert.ok(m.corrected<=m.knownWrong&&dist.every(t=>t.access<=r.topics&&t.fresh<=t.access&&t.matching<=t.access))
  assert.equal(Math.round(1000*dist.reduce((s,t)=>s+t.access,0)/r.topics/dist.length)/10,v.accessible)
  assert.equal(dist.reduce((sum,t)=>sum+t.profit,0),-m.surveys*4-m.lost*8)
  assert.equal(Object.values(belts).reduce((sum,t)=>sum+t.correct,0),m.oriented)
  assert.ok(periods.every((p,i)=>p.accessible>=p.fresh&&(!i||p.bytes>=periods[i-1].bytes)))
  const metric={...config,access:v.accessible,fresh:v.fresh,matching:v.correct,...m,
    leastAccess:Math.min(...dist.map(t=>t.access))/r.topics*100,mostAccess:Math.max(...dist.map(t=>t.access))/r.topics*100,
    leastFresh:Math.min(...dist.map(t=>t.fresh))/r.topics*100,mostFresh:Math.max(...dist.map(t=>t.fresh))/r.topics*100,
    firstBytes:periods[0].bytes,lastBytes:v.bytes,kept:dist.reduce((s,t)=>s+t.papers,0),
    netSeconds:m.visits*380-m.surveys*380-m.lost*600,
    bestSales:Math.max(...dist.map(t=>t.received)),noSales:dist.filter(t=>!t.received).length,
    repeatPct:m.routine/m.surveys*100,correctPct:m.oriented/m.visits*100,
    reachPct:m.known/m.visits*100,lossPct:m.lost/m.visits*100,belts}
  data.push(metric)
  timings.push({...config,ms,rss:process.memoryUsage().rss,heap:process.memoryUsage().heapUsed})
  if(r.map==='amethyst'&&r.seed===3417&&r.span===35&&r.drift===1&&r.policy==='heirs')
    writeFileSync(join(dir,'story.json'),JSON.stringify(r,null,2))
  return metric
}
for(const map of maps)for(const seed of seeds)for(const span of spanList){
  const matches=policies.map(policy=>run({map,seed,span,policy,count:36,drift:1}))
  for(const key of ['departures','deaths','visits'])assert.equal(new Set(matches.map(m=>m[key])).size,1)
  assert.ok(matches[3].inherited>0)
  const [full,perfect]=['full','flood'].map(policy=>matches.find(q=>q.policy===policy))
  assert.equal(matches[0].trades,0);assert.equal(perfect.lost,0)
  assert.equal(full.surveys,perfect.surveys);assert.ok(full.wrong>perfect.wrong)
  assert.equal(full.fresh,perfect.fresh)
  assert.equal(matches[0].inherited,0)
  if(span===35)for(const drift of [0,2])for(const policy of ['common','heirs','flood'])run({map,seed,span,policy,count:36,drift})
}
const mean=(a,key)=>Number((a.reduce((s,v)=>s+v[key],0)/a.length).toFixed(2))
const keys=['access','fresh','matching','surveys','repeatPct','wrong','lost','trades','revenue','knownWrong','routine','netSeconds','inherited','forgotten','firstBytes','lastBytes','noSales','bestSales','reachPct','lossPct','correctPct','newRoad','corrected','leastAccess','mostAccess','leastFresh','mostFresh']
const groups=[]
for(const span of spanList)for(const policy of policies)for(const drift of [0,1,2]){
  const list=data.filter(v=>v.span===span&&v.policy===policy&&v.drift===drift)
  if(!list.length)continue
  const tier={}
  for(const k of Object.keys(L.TIERS)){
    const a=list.map(q=>q.belts[k])
    tier[k]=Object.fromEntries(Object.keys(a[0]).map(field=>[field,mean(a,field)]))
  }
  groups.push({span,policy,drift,n:list.length,...Object.fromEntries(keys.map(k=>[k,mean(list,k)])),tier})
}
const quantile=(k,f)=>+timings.map(t=>t[k]).sort((a,b)=>a-b)[Math.floor((timings.length-1)*f)].toFixed(2)
const load={node:process.version,elapsed_s:+((performance.now()-t0)/1000).toFixed(3),
  runs:timings.length,msMedian:quantile('ms',.5),ms95:quantile('ms',.95),msMax:quantile('ms',1),
  maxSampledRSS:quantile('rss',1),maxSampledHeap:quantile('heap',1),peakRSSKiB:process.resourceUsage().maxRSS}
writeFileSync(join(dir,'years.json'),JSON.stringify({groups,data},null,2))
writeFileSync(join(dir,'load.json'),JSON.stringify({load,timings},null,2))
console.log(JSON.stringify(load))
for(const row of groups.filter(q=>q.span===35))console.log(row.policy,row.drift,row.access,row.fresh,row.surveys,row.repeatPct,row.knownWrong,row.wrong,row.lost,row.revenue,Math.round(row.netSeconds/3600))

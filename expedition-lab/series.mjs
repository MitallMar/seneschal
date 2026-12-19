import {create,advance,load,scene,duel} from './world.mjs'
import {seeds} from '../dolya/economy05/design.mjs'
import assert from 'node:assert/strict'
import {performance} from 'node:perf_hooks'
import {createHash} from 'node:crypto'

function check(w){
  let mass=0
  for(const [i,s] of w.sites.entries()){
    assert.equal(s.stock+s.taken,s.initial+s.grown)
    assert.ok(s.stock>=0 && s.stock<=s.cap)
    mass+=s.taken*w.c.goods[w.c.routes[i].kind].g
  }
  for(const a of w.teams){
    const bag=load(w.c,a)
    assert.ok(bag.grams<=bag.capG&&bag.ml<=bag.capMl)
    mass-=a.delivered+bag.grams
  }
  assert.equal(mass,0)
}
const sum=(w,k)=>w.teams.reduce((s,a)=>s+a[k],0)
const hash=w=>createHash('sha256').update(JSON.stringify(w)).digest('hex')
const years=3, hours=365*24*years
function run(seed,options,near=-1) {
  const w=create(seed,10,options)
  for(let d=0;d<years*365;d++){advance(w,24,near);check(w)}
  return {seed,kg:sum(w,'delivered')/1000/years,quote:sum(w,'value')/years,
    trips:sum(w,'returns')/years,empty:100*sum(w,'empty')/sum(w,'returns'),
    hits:sum(w,'hurt')/years,meet:(w.counts.meet||0)/years,
    repeat:100*sum(w,'repeat')/w.counts.see,findH:sum(w,'findHours')/sum(w,'finds'),
    waits:sum(w,'wait')/years,levels:[1,2,3,4].map(t=>w.teams.reduce((s,a)=>s+(a.levels[t]||0),0)),
    site:w.sites.map(s=>s.taken),hash:hash(w)}
}
const variants={base:{},noLearn:{learn:false},dryRepeat:{growth:0,learn:false},dry:{growth:0},lush:{growth:20},noNest:{nests:false},ignoreTracks:{traces:false},
  ignoreRivals:{meetings:false},zeroDose:{depth:'world.zero'},fraction:{whole:false},
  absence:{absentUntil:720},close:{}}
const runs={}
for(const [v,c] of Object.entries(variants)){
  runs[v]=seeds.map(seed=>run(seed,c,v==='close'?'all':-1))
}
assert.deepEqual(runs.base,runs.close)
const mean=arr=>arr.reduce((s,x)=>s+x,0)/arr.length
function summarize(rows) {
  const out={}
  for(const k of ['kg','quote','trips','empty','hits','meet','repeat','findH','waits']){
    const delta=rows.map((r,i)=>r[k]-runs.base[i][k])
    out[k]=[mean(rows.map(r=>r[k])),mean(delta),Math.min(...delta),Math.max(...delta),delta.filter(x=>x>0).length]
      .map(x=>+x.toFixed(2))
  }
  out.levels=[0,1,2,3].map(i=>rows.reduce((s,r)=>s+r.levels[i],0))
  return out
}
const summary=Object.fromEntries(Object.entries(runs).map(([v,r])=>[v,summarize(r)]))
const timings=[]
function sample(n,h,mode){
  const w=create(1847,n)
  const start=performance.now()
  advance(w,h,mode)
  const ms=performance.now()-start
  check(w)
  return {ms,hash:hash(w),events:w.seq}
}
function quantile(a,p){return +a.slice().sort((x,y)=>x-y)[Math.ceil(p*a.length)-1].toFixed(3)}
for(const [n,h,count] of [[10,hours/3,21],[100,24*90,11]]){
  const stats={far:[],all:[]}
  for(let j=-2;j<count;j++){
    const modes=j%2?['all','far']:['far','all']
    const results=modes.map(mode=>sample(n,h,mode==='all'?'all':-1))
    assert.equal(results[0].hash,results[1].hash)
    if(j>=0)modes.forEach((mode,i)=>stats[mode].push(results[i].ms))
  }
  for(const [mode,series] of Object.entries(stats)){
    timings.push({n,h,mode,median:quantile(series,.5),p95:quantile(series,.95),series})
  }
}
const w=advance(duel(),4)
let seen=0,start=performance.now()
for(let i=0;i<10000;i++)seen+=scene(w,0).actors.length
assert.equal(seen,60000)
const sceneUs=(performance.now()-start)/10
console.log(JSON.stringify({version:process.version,years,summary,runs,timings,sceneUs},null,2))

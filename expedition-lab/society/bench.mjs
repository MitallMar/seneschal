import {performance} from 'node:perf_hooks'
import {createHash} from 'node:crypto'
import {society,run} from './society.mjs'
import {balance} from './audit.mjs'
import {local} from './scale.mjs'
import {DAY,YEAR} from './common.mjs'
import assert from 'node:assert/strict'
import {setTimeout as rest} from 'node:timers/promises'

const timings=[]
function quantile(series,p){
  return series.slice().sort((x,y)=>x-y)[Math.ceil(series.length*p)-1]
}
for(const [n,h,repeats] of [[10,YEAR,21],[50,90*DAY,11],[100,90*DAY,11]]){
  const stats={far:[],all:[],switch:[]}
  for(let j=-2;j<repeats;j++){
    const order=['all','far','switch']
    if(j%2)order.reverse()
    let expected=null
    for(const mode of order){
      const w=society(1847,{n})
      const start=performance.now()
      if(mode==='switch'){
        let k=0
        while(w.t<h)run(w,Math.min(h-w.t,17),[0,'all',-1,2][k++%4])
      }else run(w,h,mode==='all'?'all':-1)
      const ms=performance.now()-start
      balance(w,true)
      const hash=createHash('sha256').update(JSON.stringify(w)).digest('hex')
      expected??=hash
      assert.equal(hash,expected)
      if(j>=0)stats[mode].push(ms)
    }
    await rest(25)
  }
  for(const [mode,series] of Object.entries(stats)){
    timings.push({n,h,mode,median:quantile(series,.5),p95:quantile(series,.95),series})
  }
}
const w=society()
run(w,365*DAY,0,(v,n)=>v.events.some(e=>e.n>n&&e.key==='meet'))
const i=w.events.findLast(e=>e.key==='meet').i
const sample=local(w,i)
const start=performance.now()
let check=0
for(let n=0;n<10000;n++)check+=local(w,i).actors.length
assert.equal(check,10000*sample.actors.length)
const sceneUs=(performance.now()-start)/10
console.log(JSON.stringify({version:process.version,timings,sceneUs,actors:sample.actors.length,
  sceneAt:w.t,maxRSSKiB:process.resourceUsage().maxRSS},null,2))

// Stress the actual six-person book. No walks are skipped and the same
// fixed six-leg route is used for every month. The referee is stable here.
import {lab as L,source} from './lib.mjs'
import {resolve,join} from 'node:path'
import {mkdirSync,writeFileSync} from 'node:fs'
import {performance} from 'node:perf_hooks'
import assert from 'node:assert/strict'
const out=resolve(process.argv[2]||'../out/stage2')
mkdirSync(out,{recursive:true})
const {walk,depart}=Function('"use strict";\n'+source+';return {walk,depart}')()
const s=L.newLab({scenario:'blank',tier:'top'})
s.coins=2500
const results=[],versions=[]
const equal=(x,y)=>assert.equal(JSON.stringify(x)===JSON.stringify(y),true)
const begin=performance.now()
for(let trip=1;trip<=100;trip++){
  for(const k of ['inner','neck','west','east','neck','inner'])walk(s,k)
  depart(s,30,'spell')
  const history=s.versions.at(-1)
  versions.push({trip:history.trip,at:history.at,guide:history.guide,picks:history.picks,
    decisions:s.decisions,ids:s.book.slice(0,history.until).map(n=>n.id),cart:history.cart})
  if(![10,20,40,70,100].includes(trip))continue
  const saved=L.serialize(s)
  const legacy=JSON.stringify({...s,versions})
  const start=performance.now()
  const opened=L.reopen(saved)
  const load=performance.now()
  const view=L.publicView(opened)
  const at=performance.now()
  const snapshot=L.publicView(opened,{version:trip-1})
  const end=performance.now()
  equal(s,opened)
  for(const k of [0,Math.floor(trip/2),trip-1]){
    const a=L.publicView(opened,{version:k}),b=L.publicView(L.reopen(legacy),{version:k})
    equal(a,b)
    assert.equal(a.records.length,versions[k].ids.length)
  }
  assert.equal(view.versions.length,trip)
  assert.equal(snapshot.records.length,history.count)
  const bytes=text=>Buffer.byteLength(text,'utf8')
  const stats={trip,records:view.records.length,bytes:bytes(saved),before:bytes(legacy),
    manifestBytes:bytes(JSON.stringify(s.versions)),legacyManifestBytes:bytes(JSON.stringify(versions)),
    jsonSlotChars:JSON.stringify({s:saved}).length,reopenMs:+(load-start).toFixed(2),projectionMs:+(at-load).toFixed(2),
    historicViewMs:+(end-at).toFixed(2)}
  assert.ok(stats.bytes<stats.before)
  console.log(stats.trip,stats.records,stats.before,stats.bytes,stats.jsonSlotChars,stats.reopenMs,stats.projectionMs,stats.historicViewMs)
  results.push(stats)
  if(trip===100)writeFileSync(join(out,'long-save.json'),saved)
}
const performanceData={node:process.version,elapsed_s:+((performance.now()-begin)/1000).toFixed(2),
  peakRSSKiB:process.resourceUsage().maxRSS,results}
writeFileSync(join(out,'archives.json'),JSON.stringify(performanceData,null,2))
console.log('Full save round trips and 15 archived projections match the uncompressed format')

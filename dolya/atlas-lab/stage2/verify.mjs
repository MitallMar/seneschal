// Node 22+ and a local Chromium browser. Dedicated empty profile, no listening port.
import {spawn} from 'node:child_process'
import {readFileSync,writeFileSync,mkdtempSync,existsSync} from 'node:fs'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import assert from 'node:assert/strict'
const out=resolve(process.argv[2]||'../../../../out/stage2')
const chrome=process.argv[3]||['C:/Program Files/Google/Chrome/Application/chrome.exe','C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe'].find(existsSync)
if(!chrome||!existsSync(out))throw Error('Missing browser or output folder')
const profile=mkdtempSync(join(out,'qa-profile-'))
console.log('profile',profile)
const proc=spawn(chrome,['--headless=new','--mute-audio','--no-default-browser-check','--no-first-run','--disable-sync','--disable-background-networking','--disable-extensions','--disable-component-update','--user-data-dir='+profile,'--remote-debugging-pipe','about:blank'],{stdio:['ignore','ignore','ignore','pipe','pipe'],windowsHide:true})
const pending=new Map(),errors=[]
let id=0,buf='',sessionId
proc.stdio[4].setEncoding('utf8')
proc.stdio[4].on('data',v=>{
 buf+=v
 let i
 while((i=buf.indexOf('\0'))>=0){
  const m=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1)
  if(m.method==='Runtime.exceptionThrown') errors.push(m.params.exceptionDetails.exception?.description||m.params.exceptionDetails.text)
  if(m.id&&pending.has(m.id)){
   const [done,bad]=pending.get(m.id)
   pending.delete(m.id)
   if(m.error)bad(new Error(m.error.message));else done(m.result)
  }
 }
})
function send(method,params={}){
 return new Promise((ok,no)=>{
  pending.set(++id,[ok,no])
  proc.stdio[3].write(JSON.stringify({id,method,params,sessionId})+'\0')
 })
}
const wait=ms=>new Promise(ok=>setTimeout(ok,ms))
async function run(expression){
 const r=await send('Runtime.evaluate',{expression,awaitPromise:true,returnByValue:true})
 if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||r.exceptionDetails.text)
 return r.result.value
}
const viewport=(width,height)=>send('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
const screenshot=async k=>writeFileSync(join(out,k+'.png'),Buffer.from((await send('Page.captureScreenshot',{format:'png'})).data,'base64'))
const checks=[]
const deadline=setTimeout(()=>{proc.kill();process.exitCode=2;console.error('timeout')},90000)
try{
 const {targetId}=await send('Target.createTarget',{url:'about:blank'})
 sessionId=(await send('Target.attachToTarget',{targetId,flatten:true})).sessionId
 await send('Page.enable')
 await send('Runtime.enable')
 for(const [html,j] of [['Atlas','field'],['Director','atlas']]){
  const json=JSON.parse(readFileSync(join(out,j+'.json'),'utf8'))
  await viewport(1280,820)
  const url=pathToFileURL(join(out,html+'.html')).href
  await send('Page.navigate',{url})
  for(let i=0;i<100;i++){
   await wait(50)
   if(await run('location.href==='+JSON.stringify(url)+' && document.readyState==="complete" && !!document.querySelector("#data")'))break
  }
  assert.deepEqual(errors,[])
  assert.deepEqual(JSON.parse(await run('document.querySelector("#data").textContent')),json)
  assert.equal(await run('document.querySelectorAll("main .grid .card").length'),15)
  if(html==='Atlas')await screenshot('Home')
  const go=async sel=>{
   assert.ok(await run(`!!document.querySelector(${JSON.stringify(sel)})`),sel)
   await run(`document.querySelector(${JSON.stringify(sel)}).click()`)
   await wait(75)
  }
  const find=async t=>{
   await run(`document.querySelector("#query").value=${JSON.stringify(t)};document.querySelector("#find button").click()`)
   await wait(75)
  }
  const follow=async key=>{
   await go('main a[href="#atlas_'+key+'"]')
   assert.equal(await run('document.querySelector("main h1").textContent'),Object.values(json).find(g=>g['atlas_'+key]?.name)['atlas_'+key].name)
  }
  await find('скребок')
  await follow('scrape')
  await follow('tooth')
  await follow('z1c')
  await follow('peel')
  await find('ШЕЛК подводный')
  await follow('silk')
  await follow('barge')
  await follow('z8c')
  await follow('lensbreak')
  await find('подбойный слушатель')
  await follow('deepEar')
  await follow('ear')
  await follow('skin')
  await go('#index [data-kind=lots]')
  await run('document.getElementById("floor").value="atlas_8";document.getElementById("floor").dispatchEvent(new Event("change",{bubbles:true}))')
  await wait(80)
  assert.equal(await run('document.querySelectorAll("main .grid .card").length'),8)
  await run('document.getElementById("sort").value="g";document.getElementById("sort").dispatchEvent(new Event("change",{bubbles:true}))')
  await wait(80)
  const masses=await run('Array.from(document.querySelectorAll("main .card"),a=>d.lots[a.hash.slice(1)].g)')
  assert.deepEqual(masses,masses.toSorted((a,b)=>a-b))
  await follow('seam')
  await go('#prev')
  assert.equal(await run('document.querySelectorAll("main .grid .card").length'),8)
  if(html==='Director'){
   await go('#floors [href="#atlas_8"]')
   await go('[data-mode=atlas_rivals]')
   await run('document.querySelector("#day").value=6;document.querySelector("#day").dispatchEvent(new Event("input",{bubbles:true}));document.querySelector("#day").scrollIntoView();window.scrollBy(0,-135)')
   assert.equal(await run('document.querySelector("#dayValue").textContent'),'6')
   assert.equal(await run('document.querySelector("#sim tr.active td:nth-child(2)").textContent'),'0')
   await screenshot('Return')
   await follow('scene5')
   await follow('seam')
  }else{
   await find('поколения')
   assert.equal(await run('Object.hasOwn(d,"results")||Object.hasOwn(d,"events")'),false)
  }
  const result={edition:html,chains:3}
  for(const [w,h] of [[1280,820],[375,770]]){
   await viewport(w,h)
   const audit=await run(`(()=>{
    let count=0,links=0
    const broken=[]
    for(const k of Object.keys(all)){
     main.innerHTML=article(k)
     afterRender(k)
     if(!main.querySelector("h1")||main.querySelector("h1").textContent!==name(k)||/undefined|NaN|\\[object Object\\]/.test(main.textContent))broken.push('text/'+k)
     if(document.documentElement.scrollWidth>innerWidth+1)broken.push('width/'+k)
     for(const a of main.querySelectorAll('a')){
      links++
      if(!Object.hasOwn(all,a.hash.slice(1))&&!a.hash.startsWith('#browse?'))broken.push(k+a.hash)
     }
     count++
    }
    return {count,links,broken}
   })()`)
   assert.equal(audit.broken.length,0,JSON.stringify(audit.broken.slice(0,5)))
   result[w]=audit
  }
  await find('парный резец')
  await follow('tooth')
  if(html==='Atlas') await screenshot('Pocket')
  checks.push(result)
  assert.deepEqual(errors,[])
  console.log(result)
 }
 writeFileSync(join(out,'browser.json'),JSON.stringify(checks,null,2))
}finally{
 clearTimeout(deadline)
 sessionId=undefined
 if(proc.exitCode===null)await Promise.race([send('Browser.close'),wait(1300)])
}
// Independent checks on the delivered files, including old-to-new identifiers.
const read=p=>JSON.parse(readFileSync(join(out,p),'utf8'))
const dev=read('atlas.json'), field=read('field.json')
for(const key of ['sites','zones','animals','families','lots','hazards','web']){
 assert.deepEqual(Object.keys(dev[key]),Object.keys(field[key]))
 for(const [id,r] of Object.entries(field[key])){
  assert.ok(id.startsWith('atlas_'))
  for(const [attr,value] of Object.entries(r)){
   assert.equal(['idle','cycle','diet','trigger','delay_s','active_s','renew_days','scar','rival_sign','after_loss','energy','migration','origin'].includes(attr),false)
   assert.deepEqual(value,dev[key][id][attr])
  }
 }
}
for(const [id,v] of Object.entries(dev.animals)){
 assert.ok(dev.families[v.family].floors.includes(v.floor))
 for(const x of v.diet)assert.ok(dev.animals[x]||dev.lots[x]||dev.inputs[x])
 assert.equal(dev.zones[v.zone].floor,v.floor)
}
for(const [n,v] of Object.entries(dev.web)){
 assert.ok(dev.sites[v.to]&&dev.sites[n]&&dev.hazards[v.hazard]&&dev.animals[v.competitor])
 assert.ok(dev.animals[v.hunter].diet.includes(v.grazer))
 assert.ok(dev.animals[v.grazer].diet.includes(v.root))
 for(const mode of Object.keys(dev.modes)) for(const r of dev.results[mode][n].series){
  assert.equal(5+r.recovered,r.crew+r.other+r.quarry)
  assert.equal(6+r.root_recovered,r.crew_root+r.other_root+r.root)
 }
}
for(const [k,v] of Object.entries(dev.lots)){
 if(v.source)assert.equal(dev.animals[v.source].zone,v.zone)
 assert.equal(dev.jobs[k][1].ml,v.ml)
}
for(const r of Object.values(dev.routes))assert.equal(dev.lots[r.lot].floor,r.floor)
for(const v of Object.values(dev.events)) for(const a of v.anchors)assert.ok(dev.zones[a.zone])
for(const s of Object.values(dev.scenes))for(const ref of s.links)assert.ok(dev.animals[ref]||dev.lots[ref]||dev.hazards[ref])
const old=join(out,'..','atlas.json')
if(existsSync(old)){
 const base=read('../atlas.json')
 for(const g of ['sites','animals','lots','hazards','routes'])for(const [k,v] of Object.entries(base[g])){
  assert.ok(dev[g][k])
  for(const key of ['g','ml','count','work_s','renew_days','delay_s','active_s','base_s','loop_s'])if(key in v)assert.equal(v[key],dev[g][k][key])
 }
}
console.log('JSON OK')

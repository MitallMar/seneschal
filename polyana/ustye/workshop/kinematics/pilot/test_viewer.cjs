const {chromium} = require(process.env.PW_CORE || "playwright-core")
const assert = require("node:assert/strict")
const {pathToFileURL} = require("node:url")
const fs = require("node:fs")
const path = require("node:path")
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:["--disable-background-networking","--mute-audio"]})
 try{
  const p=await b.newPage(),errors=[]
  p.setDefaultTimeout(5000)
  p.on("pageerror",e=>errors.push(String(e)))
  p.on("request",r=>{if(!r.url().startsWith("file:"))errors.push(r.url())})
  await p.goto(pathToFileURL(process.argv[2]).href)
  for(const a of await p.locator("a").evaluateAll(links=>links.map(el=>el.getAttribute("href")))){
   if(!a.startsWith("#"))assert.ok(fs.statSync(path.join(path.dirname(process.argv[2]),a)).size>0)
  }
  for(const width of [320,380,600,820,1024,1440]){
   await p.setViewportSize({width,height:840})
   assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),"Overflow "+width)
  }
  const state=()=>p.evaluate(()=>[$("clip").value,side,tick,$("shape").value,$("version").value,
     $("count").textContent,$("state").textContent,$("meshNote").textContent])
  const pixels=()=>p.evaluate(()=>["bones","mesh"].map(id=>{
   const c=$(id),a=c.getContext("2d").getImageData(0,0,c.width,c.height).data
   let n=0
   for(let i=0;i<a.length;i+=4)if(a[i]>100&&a[i+3])n++
   return n
  }))
  const values=await p.evaluate(()=>{
   const totals=[0,0,0,0,0,0,0,0]
   let poses=0,old=0
   for(const [key,t] of Object.entries(D.tracks)){
    const a=binary(t.values)
    if(a.length!==63*t.n||!a.every(Number.isFinite))throw Error(key)
    for(let i=0;i<t.n;i++){
     if(!!t.pairs[i] !== (a[i*63+22]>0))throw Error("Witness "+key+" "+i)
     if(key.startsWith("Original/"))old++
     else{totals[a[i*63+21]]++;poses++}
    }
   }
   for(const e of D.events){
    jump(e.clip,e.side,e.k)
    if(+$("events").value!==D.events.indexOf(e))throw Error(e.clip)
    if(track.data[63*tick+21]!==e.code)throw Error(e.code)
   }
   return [poses,old,totals]
  })
  assert.deepEqual(values,[13450,2300,[12907,201,127,0,125,0,90,0]])
  for(const [i,[name,s,k,c]] of [["run","R",88,"13"],["trot","L",104,"0"],["strike","L",44,"37"],["alert","R",100,"0"]].entries()){
   await p.locator("#controls button").nth(i).click()
   assert.deepEqual((await state()).slice(0,6),[name,s,k,"full","Hound02",c])
   assert.ok((await pixels()).every(n=>n>500))
  }
  assert.equal(await p.locator("[data-event]").count(),8)
  for(const btn of await p.locator("[data-event]").all()){
   await btn.click()
   assert.equal(await btn.getAttribute("aria-pressed"),"true")
   assert.equal(await p.inputValue("#events"),await btn.getAttribute("data-event"))
  }
  await p.click("#miss")
  assert.match((await state())[7],/пропустил/)
  await p.selectOption("#shape","full")
  await p.click("#zoom")
  assert.equal(await p.getAttribute("#zoom","aria-pressed"),"true")
  for(const value of ["35","90","0"]){
   await p.selectOption("#view",value)
   assert.ok((await pixels()).every(n=>n>500))
  }
  await p.click("#extra")
  assert.match((await state())[7],/Ложный/)
  await p.click("#leap")
  assert.equal((await state())[4],"Original")
  assert.match((await state())[7],/пропустил/)
  await p.selectOption("#version","Hound02")
  assert.equal((await state())[5],"0")
  assert.ok(Math.abs(parseFloat((await p.textContent("#wrist")).replace(",","."))-12)<.1)
  await p.click("#between")
  assert.equal((await state())[2],125)
  await p.click("#next")
  assert.equal((await state())[2],126)
  await p.click("#peak")
  assert.match(await p.textContent("#boneLabel"),/78,44/)
  await p.click("#R")
  assert.equal((await state())[1],"R")
  await p.locator("#slider").press("Home")
  assert.equal((await state())[2],0)
  assert.deepEqual(errors,[])
  console.log("PASS offline, 6 widths, 40 spans, 8 examples, 4 controls, 5 probes, 2 versions",values)
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

const {chromium}=require(process.env.PW_CORE||'playwright-core')
const check=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL,fileURLToPath}=require('node:url')
const root=path.dirname(__dirname)
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage({viewport:{width:1366,height:840}}),errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
  p.setDefaultTimeout(7500)
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  const click=id=>p.locator('#'+id).click()
  const ready=()=>p.waitForFunction(()=>v.readyState>=2&&!v.seeking)
  const get=()=>p.evaluate(()=>[frame(),active,v.paused,segment])
  const sizes=[390,768,1024,1366,1920]
  for(const w of sizes){
   await p.setViewportSize({width:w,height:820})
   check.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
  }
  let tests=0
  for(const variant of ['plain','clear']){
   await click(variant);await ready()
   for(const a of await p.locator('#links a').evaluateAll(ns=>ns.map(n=>n.href)))check.ok(fs.existsSync(fileURLToPath(a)))
   const snap=JSON.parse(fs.readFileSync(path.join(root,'review',(variant==='plain'?'pairfilm':'clearfilm')+'-video.json'),'utf8'))
   for(const [index,entry] of snap.cuts.entries()){
    await p.locator('#chapters button').nth(index).click()
    await p.waitForFunction(i=>v.readyState>=2&&frame()>=i&&!v.paused&&!v.seeking,entry[1])
    await click('play')
    const [f,_,held,j]=await get()
    check.ok(held&&f>=entry[1]&&f<entry[1]+60&&j===index)
    tests++
   }
   await click('jump');await ready()
   check.equal((await get())[0],369)
   await click('next');await ready()
   check.equal((await get())[0],370)
   await click('back');await ready()
   check.equal((await get())[0],369)
   await click(variant==='plain'?'clear':'plain');await ready()
   check.deepEqual(await get(),[369,variant==='plain'?1:0,true,2])
  }
  await click('loop')
  await p.locator('#speed').selectOption('2')
  await p.locator('#chapters button').first().click()
  await p.waitForFunction(()=>frame()>75)
  await p.waitForFunction(()=>frame()<45&&v.readyState>=2&&!v.seeking)
  await click('play')
  check.equal((await get())[3],0)
  check.deepEqual(errors,[])
  const result={version:b.version(),sizes,tests,errors}
  fs.writeFileSync(path.join(root,'review','ui.json'),JSON.stringify(result,null,2))
  console.log(result)
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

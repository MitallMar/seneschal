const {chromium}=require(process.env.PW_CORE||'playwright-core')
const check=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL,fileURLToPath}=require('node:url')
const root=path.dirname(__dirname)
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage({viewport:{width:1366,height:840}}),errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
  p.setDefaultTimeout(7500)
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  const click=id=>p.locator('#'+id).click()
  const ready=()=>p.waitForFunction(()=>v.readyState>=2&&!v.seeking)
  const get=()=>p.evaluate(()=>[frame(),d.id,v.paused,still])
  const sizes=[390,768,1024,1366,1920]
  for(const w of sizes){
   await p.setViewportSize({width:w,height:820})
   check.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
  }
  let tests=0,images=0
  for(const tab of ['jumps','audit']){
   await click(tab);await ready()
   const cards=await p.evaluate(()=>tabList())
   check.equal(cards.length,tab==='jumps'?6:27)
   for(const c of cards){
    await p.locator('[data-clip="'+c.id+'"]').click()
    if(c.cut){
     await p.waitForFunction(a=>v.readyState>=2&&frame()>=a.cut.begin&&!v.paused&&!v.seeking&&d.id===a.id,c)
     await click('key');await ready()
     check.deepEqual(await get(),[c.cut.still,c.id,true,false])
     await click('next');await ready()
     check.equal((await get())[0],c.cut.still+1)
     tests++
    }
    for(const [j,entry] of c.pictures.entries()){
     await p.locator('[data-photo="'+j+'"]').click()
     await p.waitForFunction(url=>pic.complete&&pic.naturalWidth===1600&&pic.src.endsWith(url)&&!pic.hidden,urlFor(entry[1]))
     check.ok(fs.existsSync(fileURLToPath(await p.locator('#open').evaluate(a=>a.href))))
     images++
    }
   }
  }
  function urlFor(s){return encodeURI(s)}
  for(const [name,count] of Object.entries({bend:8,skin:7,both:5,other:17,all:27})){
    await p.selectOption('#filter',name)
    check.equal(await p.locator('#buttons button').count(),count)
  }
  await click('jumps');await ready()
  await click('loop')
  await p.locator('#speed').selectOption('2')
  await p.evaluate(()=>{const a=document.getElementById('bar');a.value='240';a.dispatchEvent(new Event('input'))})
  await ready();await click('play')
  await p.waitForFunction(()=>frame()<85&&v.readyState>=2&&!v.seeking)
  await click('play')
  check.equal((await get())[1],'leapLeft90')
  for(const x of await p.locator('a').evaluateAll(ns=>ns.map(n=>n.href)))check.ok(fs.existsSync(fileURLToPath(x)))
  check.deepEqual(errors,[])
  const result={version:b.version(),sizes,tests,images,errors}
  fs.writeFileSync(path.join(root,'review','ui.json'),JSON.stringify(result,null,2))
  console.log(result)
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

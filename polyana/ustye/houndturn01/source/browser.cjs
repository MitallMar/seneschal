const {chromium}=require(process.env.PW_CORE||'playwright-core')
const path=require('node:path'),fs=require('node:fs'),{fileURLToPath,pathToFileURL}=require('node:url')
const check=require('node:assert/strict')
;(async()=>{
 const root=path.dirname(__dirname),out=path.join(root,'review',process.argv[2])
 fs.mkdirSync(out)
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']})
 try{
  const p=await browser.newPage({viewport:{width:1440,height:940}})
  const errs=[]
  p.on('pageerror',e=>errs.push(String(e)))
  p.setDefaultTimeout(7500)
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  const click=id=>p.locator('#'+id).click()
  const shot=id=>p.screenshot({path:path.join(out,id+'.png')})
  for(const [section,label] of [['turns','turns02'],['combo','combo02']]){
   await p.setViewportSize({width:1440,height:940})
   const meta=JSON.parse(fs.readFileSync(path.join(root,'50-trials',label,'shots.json')))
   await click(section)
   await p.waitForFunction(()=>document.querySelector('video').readyState>=2)
   check.equal(Math.round(await p.locator('#v').evaluate(v=>v.duration)*60),meta.frames)
   for(const a of await p.locator('a').evaluateAll(ns=>ns.map(n=>n.href)))check(fs.existsSync(fileURLToPath(a)))
   await click('play')
   await p.waitForFunction(()=>document.querySelector('video').currentTime>.17)
   await click('play')
   const marks=p.locator('#marks button')
   for(const b of await marks.all()){
    await b.click()
    await p.waitForFunction(()=>!document.querySelector('video').seeking)
    check(await p.locator('#v').evaluate(v=>v.paused))
   }
   await marks.nth(section==='turns'?1:4).click()
   await p.waitForFunction(()=>!document.querySelector('video').seeking)
   const frame=section==='turns'?51:223
   await p.waitForFunction(t=>+document.querySelector('#track').value===t,frame)
   await shot(section)
   await click('next')
   await p.waitForFunction(t=>+document.querySelector('#track').value===t,frame+1)
   await click('prev')
   await p.waitForFunction(t=>+document.querySelector('#track').value===t,frame)
   const chapters=p.locator('#chapters button')
   check.equal(await chapters.count(),meta.shots.length)
   for(const [i,r] of meta.shots.entries()){
    await chapters.nth(i).click()
    await p.waitForFunction(at=>{const v=document.querySelector('video');return !v.seeking&&v.currentTime>=at&&v.currentTime<at+.6},r[1]/60-.0001)
   }
   await click('play')
   await click('repeat');check.equal(await p.locator('#repeat').getAttribute('aria-pressed'),'true');await click('repeat')
   for(const w of [360,390,768,1280,1920]){
    await p.setViewportSize({width:w,height:820})
    check(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout '+w)
   }
   console.log('PASS',section,meta.shots.length,'chapters',meta.frames,'frames')
  }
  check.deepEqual(errs,[])
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

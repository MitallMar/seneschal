const {chromium}=require(process.env.PW_CORE||'playwright-core')
const path=require('node:path'),fs=require('node:fs'),{fileURLToPath,pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
;(async()=>{
 const root=path.dirname(__dirname),out=path.join(root,'review',process.argv[2])
 fs.mkdirSync(out)
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']})
 try{
  const p=await browser.newPage({viewport:{width:1440,height:940},locale:'ru-RU'})
  const errs=[]
  p.on('pageerror',e=>errs.push(String(e)))
  p.setDefaultTimeout(12000)
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  const click=id=>p.locator('#'+id).click()
  const shot=id=>p.screenshot({path:path.join(out,id+'.png')})
  await p.waitForFunction(()=>document.querySelector('video').readyState>=2)
  const meta=await p.locator('#video').evaluate(v=>[v.duration,v.videoWidth,v.videoHeight])
  assert.deepEqual(meta,[50.55,1920,1080])
  const links=await p.locator('a').evaluateAll(ns=>ns.map(n=>n.href))
  for(const a of links)assert(fs.existsSync(fileURLToPath(a)))
  await shot('movie')
  await p.getByRole('button',{name:'Дорога',exact:true}).click()
  await p.waitForFunction(()=>document.querySelector('video').currentTime>30.1)
  await click('pair')
  assert(await p.locator('#video').evaluate(v=>v.paused))
  const images=new Set()
  const options=await p.locator('#camera option').evaluateAll(o=>o.map(x=>x.value))
  for(const key of options){
   await p.locator('#camera').selectOption(key)
   const pics=await p.evaluate(async()=>Promise.all([...document.querySelectorAll('#swipe img')].map(async im=>{await im.decode();return [im.src,im.naturalWidth,im.naturalHeight]})))
   for(const [src,w,h] of pics){assert.equal(w,2560);assert.equal(h,1440);images.add(src)}
  }
  assert.equal(images.size,28)
  for(const id of [0,1,2]){await p.locator('#legend button').nth(id).click();assert.equal(await p.locator('#camera').inputValue(),['Mfront','Tfront','Ffront'][id])}
  await click('onlyL');assert.equal(await p.locator('#split').inputValue(),'1000')
  await click('onlyR');assert.equal(await p.locator('#split').inputValue(),'0')
  await click('reset');await shot('flanker')
  for(const w of [360,390,768,1280,1920]){
   await p.setViewportSize({width:w,height:820})
   for(const id of ['film','pair']){
    await click(id)
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout '+w)
   }
  }
  assert.deepEqual(errs,[])
  console.log('PASS',meta,links.length,'links',images.size,'images, play, slider, 5 sizes')
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

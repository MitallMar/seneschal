const assert=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path')
const {chromium}=require(process.env.PW_CORE||'playwright-core')
const {pathToFileURL,fileURLToPath}=require('node:url')
const dir=path.resolve(process.argv[2])
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage({viewport:{width:1440,height:940}})
  const errors=[]
  p.setDefaultTimeout(12000)
  p.on('request',req=>{if(!req.url().startsWith('file:'))errors.push(req.url())})
  p.on('pageerror',err=>errors.push(err.message))
  await p.goto(pathToFileURL(path.join(dir,'index.html')).href)
  for(const key of ['K03','K04']){
   await p.click('#'+key)
   await p.waitForFunction(()=>document.querySelector('video').readyState>=2)
   const result=await p.evaluate(async()=>{
    await Promise.all([...document.images].map(im=>im.decode()))
    const f=document.querySelector('video')
    return [f.videoWidth,f.videoHeight,Math.round(f.duration*30)]
   })
   assert.deepEqual(result,[1280,720,key==='K03'?612:759])
   await p.click('#chapters button:nth-child(4)')
   await p.waitForFunction(()=>document.querySelector('video').currentTime>5.22)
   await p.click('#play')
   await p.waitForFunction(()=>document.querySelector('video').paused)
   const before=await p.locator('video').evaluate(f=>Math.round(f.currentTime*30))
   await p.click('#next')
   await p.waitForFunction(n=>Math.round(document.querySelector('video').currentTime*30)===n+1,before)
   await p.click('#prev')
   await p.click('#speed')
   assert.equal(await p.locator('video').evaluate(f=>f.playbackRate),.5)
   await p.click('#loop')
   assert.equal(await p.locator('video').evaluate(f=>f.loop),key==='K03')
   for(const a of await p.locator('a').all())assert(fs.existsSync(fileURLToPath(await a.evaluate(x=>x.href))))
   await p.screenshot({path:path.join(dir,'Show','qa','home-'+key+'.png'),fullPage:true})
   await p.click('#distance summary')
   for(const w of [360,820,1280,1920]){
     await p.setViewportSize({width:w,height:900})
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'width '+w)
     assert(!/NaN|undefined|Infinity/.test(await p.locator('body').innerText()))
   }
   await p.click('#distance summary')
   await p.setViewportSize({width:1440,height:940})
   console.log('WEB_OK',key,result)
  }
  assert.deepEqual(errors,[])
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

// Offline playback and split-view regression. Requires local Chrome and Playwright Core.
const { chromium }=require(process.env.PW_CORE||'playwright-core')
const assert=require('node:assert/strict')
const path=require('node:path')
const fs=require('node:fs')
const { pathToFileURL,fileURLToPath }=require('node:url')
;(async()=>{
 const root=path.dirname(__dirname)
 const output=path.join(root,'review',process.argv[2])
 fs.mkdirSync(output)
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']})
 try {
  const page=await browser.newPage({viewport:{width:1600,height:1000},locale:'ru-RU'})
  page.setDefaultTimeout(9000)
  const errors=[]
  page.on('pageerror',err=>errors.push(String(err)))
  page.on('requestfailed',req=>{if(!req.url().includes('.mp4')||!req.failure()?.errorText.includes('ABORTED'))errors.push(req.url())})
  await page.goto(pathToFileURL(path.join(root,'index.html')).href)
  const pic=async name=>page.screenshot({path:path.join(output,name+'.png')})
  const q=sel=>page.locator(sel)
  const open=async()=>page.evaluate(async()=>{for(const n of document.querySelectorAll('.frame img'))await n.decode()})
  await page.waitForFunction(()=>document.querySelector('video').duration>52)
  await pic('film')
  await page.getByRole('button',{name:'GameAsset',exact:true}).click()
  await page.waitForFunction(()=>document.querySelector('video').currentTime>35.24)
  await q('#pair').click()
  assert(await q('video').evaluate(n=>n.paused))
  await open();await pic('detail')
  const sources=new Set()
  for(let i=0;i<6;i++){
   await q('#legend button').nth(i).click()
   await q('#right').selectOption(String(i))
   for(const name of ['hero','face','side','rear','back']){
    await q('#camera').selectOption(name);await open()
    const info=await q('#rhs').evaluate(n=>[n.naturalWidth,n.naturalHeight,n.src])
    assert.deepEqual(info.slice(0,2),[1920,1080])
    sources.add(info[2])
   }
   for(const x of await q('a').evaluateAll(nodes=>nodes.map(a=>a.href))){
    assert(fs.existsSync(fileURLToPath(x)),path.basename(fileURLToPath(x)))
   }
  }
  assert.equal(sources.size,30)
  await q('#onlyL').click();assert.equal(await q('#split').inputValue(),'1000')
  await q('#onlyR').click();assert.equal(await q('#split').inputValue(),'0')
  await q('#reverse').click();assert.equal(await q('#left').inputValue(),'5')
  await q('#reset').click();assert.equal(await q('#split').inputValue(),'500')
  for(const w of [360,390,768,1024,1366,1920]){
   await page.setViewportSize({width:w,height:860})
   for(const id of ['film','pair']){
    await q('#'+id).click()
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'width '+w+' '+id)
   }
   if(w===390)await pic('mobile')
  }
  assert.deepEqual(errors,[])
  console.log('PASS 30 views, file links, 6 widths, split, play & seek')
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

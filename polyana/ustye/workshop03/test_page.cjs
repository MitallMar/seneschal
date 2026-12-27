// Offline catalog acceptance, isolated browser profile, no requests to external sites.
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const {chromium}=require(path.join(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'))
const {pathToFileURL,fileURLToPath}=require('node:url')
const [dir,file]=process.argv.slice(2)
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try{
  const page=await b.newPage({viewport:{width:1440,height:900}})
  const failures=[]
  page.on('pageerror',e=>failures.push(e.message))
  page.on('requestfailed',r=>failures.push([r.resourceType(),r.failure()?.errorText,r.url()]))
  await page.goto(pathToFileURL(path.resolve(dir,'index.html')).href)
  const click=(id,key)=>page.locator('#'+id+' button[data-key="'+key+'"]').click({timeout:3000})
  const keys=id=>page.locator('#'+id+' button').evaluateAll(items=>items.map(i=>i.dataset.key))
  const seen=new Set()
  async function check(){
    const urls=await page.evaluate(async()=>{
      let images=[...document.querySelectorAll('article img')]
      await Promise.all(images.map(im=>im.decode()))
      if(images.length!==(document.querySelector('.duo')?2:3)||document.body.scrollWidth>innerWidth)throw Error('illustrations/layout')
      return images.map(im=>im.src)
    })
    urls.forEach(k=>seen.add(k))
  }
  await check()
  if(file)await page.screenshot({path:file+'-start.png',fullPage:true})
  for(const body of ['0','1']){
    await click('cast',body)
    for(const tab of ['fit','hand','shell','shield','light','game']){
      await click('tabs',tab)
      for(const key of await keys('options')){
        await click('options',key)
        if(await page.locator('#stance').isVisible())for(const stance of await keys('stance')){
          await click('stance',stance)
          await check()
        }else await check()
      }
    }
  }
  assert.equal(seen.size,232)
  await click('cast','0')
  await click('tabs','hand')
  await click('options','arm')
  await click('stance','idle')
  await page.locator('.pic').nth(1).click()
  assert(await page.locator('dialog').isVisible())
  await page.keyboard.press('ArrowRight')
  assert((await page.locator('#zoomtitle').innerText()).includes('хват'))
  await page.keyboard.press('Escape')
  await click('tabs','shell')
  if(file)await page.screenshot({path:file+'-shell.png',fullPage:true})
  await click('tabs','film')
  await page.locator('video').evaluate(async v=>{v.muted=true;await v.play()})
  await page.waitForFunction(()=>document.querySelector('video').currentTime>.18,null,{timeout:5000})
  assert.equal(await page.locator('video').evaluate(v=>v.videoWidth),1536)
  await click('tabs','measure')
  for(const href of await page.locator('a').evaluateAll(as=>as.map(a=>a.href))){
    assert(fs.existsSync(fileURLToPath(href)),href)
  }
  await page.setViewportSize({width:390,height:844})
  await click('tabs','fit');await check()
  await click('tabs','hand');await check()
  await page.setViewportSize({width:1280,height:720})
  await click('tabs','game');await check()
  assert.deepEqual(failures,[])
  console.log('PAGE_OK',seen.size,'views, video, modal, 3 widths')
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

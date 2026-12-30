const fs=require('node:fs'),path=require('node:path'),{pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require(process.env.PW_CORE||'playwright-core');
const assert=require('node:assert/strict');
const root=path.resolve(process.argv[2]),dir=path.join(root,process.argv[3]);
fs.mkdirSync(dir);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-background-networking']});
 try{
  const page=await browser.newPage({viewport:{width:1540,height:940}});
  const failures=[];
  page.on('pageerror',err=>failures.push(err.message));
  page.on('requestfailed',r=>{if(!r.failure().errorText.includes('ABORTED'))failures.push(r.url())});
  page.setDefaultTimeout(7500);
  await page.goto(pathToFileURL(path.join(root,'index.html')).href);
  const links=await page.locator('a').evaluateAll(a=>a.map(v=>v.href));
  for (const x of links)assert(fs.existsSync(fileURLToPath(x)),x);
  await page.waitForFunction(()=>document.querySelector('#body').currentTime>.17);
  await page.keyboard.press('Space');
  const at=async f=>page.waitForFunction(f=>{
   const v=document.querySelector('video:not([hidden])');
   return v.readyState>=2&&v.paused&&!v.seeking&&Math.abs(v.currentTime*60-f)<.17
  },f);
  for(const key of ['body','face','game']){
   await page.click('[data-lens="'+key+'"]');
   await page.click('[data-at="405"]');await at(405);
   await page.keyboard.press('ArrowRight');await at(406);
   await page.click('#prev');await at(405);
   await page.click('[data-at="1080"]');await at(1080);
   await page.click('[data-at="324"]');await at(324);
   await page.click('[data-rate=".5"]');
   assert.equal(await page.locator('#'+key).evaluate(v=>v.playbackRate),.5);
   await page.click('#play');
   await page.waitForFunction(()=>document.querySelector('video:not([hidden])').currentTime>5.62);
   await page.click('#play');
   await page.click('[data-at="405"]');
   await at(405);
   await page.screenshot({path:path.join(dir,key+'.png'),fullPage:true});
   const v=await page.locator('#'+key).evaluate(m=>[m.videoWidth,m.videoHeight,m.duration]);
   assert.equal(v[2],23);console.log(key,v);
  }
  for(const key of ['face','body','game']){await page.click('[data-lens="'+key+'"]');await at(405)}
  await page.click('#big');await page.waitForFunction(()=>document.fullscreenElement);
  await page.evaluate(()=>document.exitFullscreen());
  for(const width of [1280,920,800,412]){
   await page.setViewportSize({width,height:800});
   for(const key of ['body','face','game']){
    await page.click('[data-lens="'+key+'"]');
    assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),key+width);
   }
  }
  assert.deepEqual(failures,[]);console.log('VIEW OK',links.length);
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message);process.exitCode=1});

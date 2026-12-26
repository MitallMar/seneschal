// Standalone offline deliverable test. Use a disposable Chromium context.
const {chromium}=require(process.env.PW_CORE || 'playwright-core');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const root=path.resolve(__dirname,'../..');
const report=path.join(root,'00-stage','checks',process.argv[2]||'web');
fs.mkdirSync(report,{recursive:true});
const test=(ok,msg)=>{if(!ok)throw new Error(msg)};
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
 const page=await browser.newPage({viewport:{width:1440,height:940},locale:'ru-RU',reducedMotion:'reduce'});
 const failures=[];
 page.on('pageerror',err=>failures.push(err.message));
 page.on('requestfailed',r=>{if(!r.failure().errorText.includes('ABORTED'))failures.push(r.url())});
 await page.goto(pathToFileURL(path.join(root,'workshop.html')).href);
 await page.waitForSelector('#species button');
 await page.screenshot({path:path.join(report,'wide.png')});
 const imgReady=async selector=>{await page.locator(selector).evaluate(async el=>{el.loading='eager';await el.decode();if(!el.naturalWidth)throw Error(el.src)})};
 const found=new Set();
 const read=async()=>{for(const u of await page.locator('a[href],img[src],video[src]').evaluateAll(els=>els.map(e=>e.href||e.src)))found.add(u)};
 await read();
 await page.locator('.hero video').evaluate(async el=>{el.muted=true;await el.play()});
 await page.waitForFunction(()=>document.querySelector('.hero video').currentTime>.08);
 await page.locator('.hero video').evaluate(el=>el.pause());
 const count=await page.locator('#species button').count();
 test(count===6,'Missing species');
 for(let i=0;i<count;i++){
    await page.locator('#species button').nth(i).click();
    await read();
    if(await page.locator('#plate video').count()){
      await page.locator('#plate video').evaluate(async el=>{el.muted=true;await el.play();el.pause();if(!el.videoWidth)throw Error('Missing video')});
    }
    for(let j=0;j<4;j++){
      await page.locator('#views button').nth(j).click();
      await imgReady('#plate img');
      await read();
    }
 }
 for(const b of await page.locator('#knobs button').all()){await b.click();await imgReady('#raw img');await read()}
 for(const b of await page.locator('#sheets button').all()){await b.click();await imgReady('#page');await read()}
 for(const b of await page.locator('.story button').all()){await b.click();await b.evaluate(el=>el.closest('.story').querySelector('img').decode());await read()}
 await page.locator('#species button').first().click();
 await page.locator('#views button').first().click();
 await imgReady('#plate img');
 await page.locator('#animals').evaluate(el=>el.scrollIntoView());
 await page.screenshot({path:path.join(report,'entry.png')});
 for(const width of [1440,1024,840,390,340]){
    await page.setViewportSize({width,height:900});
    test(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'Overflow at '+width);
    if(width===390){await page.locator('#animals').evaluate(el=>el.scrollIntoView());await page.screenshot({path:path.join(report,'mobile.png')})}
 }
 for(const u of found){
    test(u.startsWith('file:'),'External fetch '+u);
    const p=fileURLToPath(u);
    test(fs.existsSync(p) && fs.statSync(p).size>0,'Missing '+p);
 }
 test(failures.length===0,'Page errors '+failures);
 const status={species:count,links:found.size,errors:failures,screen:[1440,1024,840,390,340]};
 fs.writeFileSync(path.join(report,'test.json'),JSON.stringify(status));
 console.log(status);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

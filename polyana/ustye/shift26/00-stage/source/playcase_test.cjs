const {chromium}=require(process.env.PW_CORE || 'playwright-core');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL}=require('node:url');
const root=path.resolve(__dirname,'../..');
const report=path.join(root,'00-stage','checks',process.argv[2]||'ambush');
fs.mkdirSync(report,{recursive:true});
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
 const page=await browser.newPage({viewport:{width:1480,height:910},locale:'ru-RU',reducedMotion:'reduce'});
 const failures=[];page.on('pageerror',err=>failures.push(err.message));
 const pic=async label=>{await page.locator('#shot').evaluate(el=>el.decode());if(label)await page.screenshot({path:path.join(report,label+'.png')})};
 const act=async id=>{await page.locator('[data-choice="'+id+'"]').click();await pic()};
 await page.goto(pathToFileURL(path.join(root,'ambush.html')).href);
 await pic('path');
 await page.locator('#zoom button').nth(1).click();await pic();
 await act("cross");await pic('trap');
 await act('brace');await act('finish');
 assert.ok(await page.locator('#answer').isVisible());
 await page.locator('#reset').click();await act("scout");
 assert.equal(await page.locator('#signal').getAttribute('class'),'trace');
 await page.locator('#sight button').nth(2).click();await pic("expert");
 assert.equal(await page.locator('#signal').getAttribute('class'),'target');
 await act("bait");await act("step");await act("leave");
 for(const w of [1200,1024,840,390,340]){
  await page.setViewportSize({width:w,height:880});await page.locator('#reroll').click();await pic(w===390?"mobile":null);
  assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth));
  await act("bypass");
 }
 await page.locator("summary").click();
 await page.locator("video").evaluate(async el=>{el.muted=true;await el.play()});
 await page.waitForFunction(()=>document.querySelector("video").currentTime>.08);
 assert.deepEqual(failures,[]);
 console.log('PASS surprise, survey, expert, alternate routes, small screens and playback')
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

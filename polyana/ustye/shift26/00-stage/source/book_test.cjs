const {chromium}=require(process.env.PW_CORE||'playwright-core');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const root=path.resolve(__dirname,'../..');
const report=path.join(root,'00-stage','checks',process.argv[2]||'book');
fs.mkdirSync(report,{recursive:true});
const assert=require("node:assert/strict");
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
 const page=await browser.newPage({viewport:{width:1450,height:1010},locale:'ru-RU',reducedMotion:'reduce'});
 const failures=[];const urls=new Set();
 page.on('pageerror',err=>failures.push(err.message));
 page.on('requestfailed',r=>{if(!r.failure().errorText.includes('ABORTED'))failures.push(r.url())});
 const uri=pathToFileURL(path.join(root,process.argv[3]||'index.html')).href;
 for(const [key,file] of [["atlas","lineup.png"],["scale","silhouettes.png"]]){
   await page.goto(uri+"?sheet="+key);
   await page.waitForSelector("#finished",{timeout:12000});
   const buf=await page.locator('#finished').screenshot({type:'png',animations:'disabled'});
   console.log(file,buf.readUInt32BE(16),buf.readUInt32BE(20));
   fs.writeFileSync(path.join(root,'90-review',file),buf);
 }
 await page.goto(uri);await page.locator('#portrait').evaluate(i=>i.decode());
 await page.screenshot({path:path.join(report,'desk.png')});
 const entries=new Set();
 const read=async()=>{for(const u of await page.locator('a[href],img[src],video[src]').evaluateAll(els=>els.map(e=>e.href||e.src)))urls.add(u)};
 await read();
 for(let i=0;i<6;i++){
   await page.locator('#familynav button').nth(i).click();
   const n=await page.locator('#variants button').count();
   assert.equal(n,i===0?4:3);
   for(let j=0;j<n;j++){
     await page.locator('#variants button').nth(j).click();
     await page.locator('#portrait').evaluate(el=>el.decode());
     await read();
     entries.add(await page.locator('#name').textContent());
   }
 }
 assert.equal(entries.size,19);
 for(const button of await page.locator('#actors button').all()){
    await button.click();
    await page.locator('#footage video').evaluate(async el=>{el.muted=true;await el.play();el.pause();if(!el.videoWidth) throw Error(el.src)});
    await read();
    for(const i of [1,2]){
      await page.locator('#quality button').nth(i).click();
      for(const b of await page.locator('#instants button').all()){
        await b.click();await page.locator('#footage img').evaluate(el=>el.decode());await read();
      }
    }
 }
 await page.locator('#actors button').nth(3).click();
 await page.locator('#motion').evaluate(e=>e.scrollIntoView());
 await page.screenshot({path:path.join(report,'motion.png')});
 for(const set of ["scales","inks","grounds"])for(const b of await page.locator('#'+set+' button').all())await b.click();
 await page.locator('#scale').evaluate(e=>e.scrollIntoView());
 await page.screenshot({path:path.join(report,'scale.png')});
 for(const route of await page.locator('.route button').all())await route.click();
 for(const width of [1440,1120,920,768,540,390,340]){
   await page.setViewportSize({width,height:923});
   await page.locator('header').evaluate(el=>window.scrollTo(0,0));
   assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'Overflow at '+width);
   if(width===390)await page.screenshot({path:path.join(report,'mobile.png')});
 }
 for(const u of urls){
   const f=fileURLToPath(u);
   assert.ok(fs.existsSync(f)&&fs.statSync(f).size>0,'Missing '+u);
 }
 assert.deepEqual(failures,[]);
 const summary={species:entries.size,links:urls.size,viewports:7,errors:failures};
 fs.writeFileSync(path.join(report,'book-test.json'),JSON.stringify(summary,null,2));console.log(summary)
 } finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

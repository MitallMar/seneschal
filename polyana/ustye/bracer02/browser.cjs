const {chromium}=require(process.env.PW_CORE||'playwright-core');
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL,fileURLToPath}=require('node:url');
(async()=>{
 const [home,work,ref]=process.argv.slice(2);
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
   const p=await browser.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1});
   p.setDefaultTimeout(4500);let issues=[],seen=new Set();
   p.on('pageerror',e=>issues.push(e.message));
   p.on('requestfailed',q=>{if(!q.failure().errorText.includes('ABORTED'))issues.push(q.url())});
   p.on('request',req=>{if(!req.url().startsWith('file:'))issues.push(req.url())});
   const q=s=>p.locator(s);
   const visit=async()=>{
      await p.evaluate(()=>Promise.all(Array.from(document.images,i=>i.decode())));
      const urls=await q('article img').evaluateAll(nodes=>nodes.map(el=>el.getAttribute('src')));
      assert.equal(urls.length,2);
      for(const src of urls){assert(fs.existsSync(path.join(home,src)));seen.add(src)}
      return urls;
   };
   await p.goto(pathToFileURL(path.resolve(home,'index.html')).href);
   assert.deepEqual(await visit(),['frames/original_arm.png','frames/seat_arm.png']);
   await p.screenshot({path:work+'/web.png'});
   if(!ref){await q('#bench').screenshot({path:home+'/compare.png'});await q('#pair').screenshot({path:home+'/pair.png'});}
   await q('#film').click();
   await p.waitForFunction(()=>document.querySelector('video')?.currentTime>.08);
   await p.keyboard.press('Escape');
   await q('#help').click();assert(await q('#guide').isVisible());await p.keyboard.press('Escape');
   for(let i=0;i<4;i++){
     await q('#presets button').nth(i).click();const pair=await visit();
     if(i===3)assert(pair[0].includes('_static'));
     await q('#swap').click();assert.deepEqual(await visit(),[pair[1],pair[0]]);
     await q('#swap').click();assert.deepEqual(await visit(),pair);
   }
   await q('#divider').focus();await p.keyboard.press('ArrowRight');
   assert.equal(await q('#divider').inputValue(),'50.5');
   await q('#wipe').click();assert(!(await q('#slide').isVisible()));
   await q('#presets button').first().click();
   await q('article img').last().click();assert(await q('#media img').isVisible());await p.keyboard.press('Escape');
   for(let i=0;i<4;i++){
     await q('article select').first().selectOption({index:i});
     for(let id of await p.evaluate(()=>Object.keys(poses))){
       if(await p.evaluate(k=>sheets.includes(k),id))await q('#shots button').nth(await p.evaluate(k=>sheets.indexOf(k),id)).evaluate(el=>el.click());
       else await q('#more').selectOption(id);
       await visit();
       if(await q('#style').isHidden())continue;
       for(const key of await q('#style option').evaluateAll(a=>a.map(el=>el.value))){
         await q('#style').selectOption(key);await visit()
       }
     }
   }
   await q('#presets button').last().click();
   for(const button of await q('#shots button:visible').all()){await button.evaluate(el=>el.click());await visit()}
   for(const f of fs.readdirSync(home+'/frames').filter(a=>a.endsWith('.png'))){assert(seen.has('frames/'+f),f)}
   await q('#presets button').first().click();
   for(const width of [390,780,1160,1920]){
     await p.setViewportSize({width,height:885});await visit();
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth),'overflow '+width)
   }
   if(ref){
     const link=await q('footer a[href*="Library"]').first().getAttribute('href');
     assert(link.endsWith('#'+ref));await q('footer a[href*="Library"]').first().click();
     await p.waitForFunction(r=>document.querySelector('.version .id')?.textContent===r.split('@')[0]&&document.querySelector('.version select')?.value===r.split('@')[1],ref);
     const links=await q('.file a').evaluateAll(a=>a.map(n=>n.href));
     assert(links.length>14)
     for(const link of links)assert(fs.existsSync(fileURLToPath(link)),link);
     await q('.inspector img').first().evaluate(i=>i.decode());
     console.log("CARD_OK",ref,links.length)
   }
   assert.deepEqual(issues,[]);console.log("BR_WEB_OK",seen.size)
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

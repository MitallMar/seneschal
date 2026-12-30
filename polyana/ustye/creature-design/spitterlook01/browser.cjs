const fs=require('node:fs'),path=require('node:path'),{pathToFileURL,fileURLToPath}=require('node:url');
const {chromium}=require(process.env.PW_CORE||'playwright-core');
const root=path.resolve(process.argv[2]);
const tag=process.argv[3];
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true});
 try {
   const tab=await browser.newPage({viewport:{width:1540,height:950}});
   const errors=[];
   tab.on('pageerror',e=>errors.push(String(e)));
   tab.on('requestfailed',r=>{if(r.resourceType()!=='media')errors.push(r.url())});
   await tab.goto(pathToFileURL(path.join(root,'index.html')).href);
   tab.setDefaultTimeout(7500);
   async function images(){
     await tab.evaluate(()=>Promise.all(Array.from(document.querySelectorAll('img[src]'),i=>i.decode())));
     assert(await tab.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'width');
   }
   const click=async name=>tab.getByRole('button',{name,exact:true}).click();
   const snap=async n=>tab.screenshot({path:path.join(root,'review',tag+'-'+n+'.png'),fullPage:true});
   const links=await tab.locator('a').evaluateAll(a=>a.map(v=>v.href));
   for(const v of links)assert(fs.existsSync(fileURLToPath(v)),v);
   await images();await snap('first');
   for(const name of ['Выстрел','Покой','Пасть','Бутон','Мешок','Сжатие','Лучи','Сбоку','Со спины']){await click(name);await images()}
   await click('Попарно');await click('Пасть');
   for(const v of ['OB','OA','AB']){await tab.locator('select').selectOption(v);await images()}
   await tab.locator('#drag').press('ArrowRight');
   assert.equal(await tab.locator('#drag').inputValue(),'51');
   await snap('pair');
   await click('Камера 49°');
   for(const maps of ['1К','2К']){
   await click(maps)
   for(let i=0;i<2;++i){
    for(const n of [150,200,250,300]){
      await click(String(n));
      for(const k of ['Покой','Вдох','Сжатие']){await click(k);await images()}
    }
    await click(i?'Боковой свет':'Тёплый свет')
   }
   }
   await snap('native');
   await click('Мешки Б+');
   for(const k of ['Покой','Вдох','Сжатие']){await click(k);await images()}
   await click('В движении');
   await click('Б и Б+');
   await tab.waitForFunction(()=>{const v=document.querySelector('video');return v.currentTime>10.9&&v.readyState>=2&&!v.paused});
   await tab.evaluate(()=>document.querySelector('video').pause());await snap('play');
   await click('Свет');await click('Справа');
   await tab.waitForFunction(()=>{const v=document.querySelector('#light video');return v.currentTime===4&&v.readyState>=2&&v.paused});
   await snap('light');
   for(const width of [1280,800,390]){
     await tab.setViewportSize({width,height:820});
     for(const m of ['Крупно','Попарно','Камера 49°','Мешки Б+']){await click(m);await images()}
   }
   assert.deepEqual(errors,[]);
   console.log('VIEW OK',links.length);
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message);process.exitCode=1});
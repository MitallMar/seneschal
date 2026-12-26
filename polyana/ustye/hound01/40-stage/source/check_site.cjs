const {chromium}=require(process.env.PW_CORE||'playwright-core');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const assert=require("node:assert/strict");
(async()=>{
 const root=path.resolve(__dirname,'../..');
 const report=path.join(root,'50-trials',process.argv[2]||'web');
 fs.mkdirSync(report);
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
 const p=await browser.newPage({viewport:{width:1440,height:940},locale:'ru-RU',reducedMotion:'reduce'});
 const failures=[];const targets=new Set();
 p.on('pageerror',err=>failures.push(err.message));
 p.on('requestfailed',r=>{if(!r.failure().errorText.includes('ABORTED'))failures.push(r.url())});
 const uri=pathToFileURL(path.join(root,'index.html')).href;
 await p.goto(uri);
 const q=s=>p.locator(s);
 const click=async s=>q(s).first().click({timeout:4000});
 async function snap(name){await p.screenshot({path:path.join(report,name+'.png')})}
 async function waitImgs(){await p.evaluate(async()=>Promise.all(['imageA','imageB','pose'].map(id=>document.getElementById(id).decode())))}
 await waitImgs();
 await snap('wide');
 assert.equal(await q('#results tr').count(),5);
 let widths=[];
 for(const w of [360,390,480,766,818,952,1280,1440,1920]){
   await p.setViewportSize({width:w,height:w<800?920:960});
   const data=await p.evaluate(()=>[innerWidth,document.documentElement.scrollWidth]);
   widths.push(data);
   if(w===390||w===818||w===952)await snap('wide'+w);
   if(data[0]!==data[1])failures.push('Overflow '+data.join('/'));
 }
 await p.setViewportSize({width:1440,height:940});
 await click('a[href="#studio"]');
 await p.waitForFunction(()=>Math.abs(document.querySelector('#studio').getBoundingClientRect().top-22)<3);
 await snap('test');
 let combinations=0;
 for(const phase of ['16','32','close_run','face','close_prepare','warm','close_strike']){
   await click('#features [data-choice="'+phase+'"]');
   for(const lod of ['H','M','L'])for(const tex of ['1','2','4']){
    await q('#meshA').selectOption(lod);
    await q('#sizeA').selectOption(tex);
    await waitImgs();
    combinations++;
   }
   if(phase==='16'||phase==='32'){
     await q('#view').selectOption('fire');
     await waitImgs();await click('#compareNote button');await click('#compareNote button');
   }
 }
 await click('#swap');
 await q('#wipe').focus();await p.keyboard.press('End');
 assert.equal(await q('#wipe').inputValue(),'100');
 for(const d of ['16','32'])for(const t of ['s','r'])for(const code of ['H4','M1','M2','L1']){
   await click('#distances [data-choice="'+d+'"]');await click('#cameras [data-choice="'+t+'"]');
   await q('#costpick').selectOption(code);
   assert.equal(await q('#results tr').count(),5);
   assert(!(await q('#results').textContent()).includes('NaN'));
 }
 await click('a[href="#cost"]');
 await p.waitForFunction(()=>Math.abs(document.querySelector('#cost').getBoundingClientRect().top-22)<3);
 await snap('cost');
 await click('#enlarge');
 for(let i=0;i<72;i++){
   await waitImgs();
   targets.add(await q('#pose').getAttribute('src'));
   await click('[data-response="prepare"]');await click('#next')
 }
 assert.equal(targets.size,72);
 assert((await q('#feedback').textContent()).includes('24 из 72'));
 await click('#fresh');
 const vids={};
 for(const film of ['portrait','decisions','family']){
   await click('[data-film="'+film+'"]');
   await p.waitForFunction(()=>document.querySelector('#screen').currentTime>.08,null,{timeout:8000});
   vids[film]=await q('#screen').evaluate(e=>[e.videoWidth,e.videoHeight,e.duration]);
   await click('#close');
 }
 await click('#pause');
 await p.waitForFunction(()=>document.querySelector('#loop').currentTime>.08,null,{timeout:8000});
 await click('#pause');
 const files=await p.locator('a[href]').evaluateAll(nodes=>nodes.map(el=>el.href));
 for(const item of files)if(!fs.existsSync(fileURLToPath(item)))failures.push('Not found '+item);
 const summary={combinations,clips:vids,quiz:targets.size,links:files.length,widths,failures};
 fs.writeFileSync(path.join(report,'web.json'),JSON.stringify(summary,null,2));
 console.log(JSON.stringify(summary));assert.deepEqual(failures,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

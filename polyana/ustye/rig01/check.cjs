const {chromium}=require(process.env.PW_CORE||'playwright-core');
const assert=require("node:assert/strict");
const {pathToFileURL}=require('node:url');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio']});
 try{
 const p=await b.newPage({viewport:{width:1380,height:875}});
 p.setDefaultTimeout(3000);
 const errors=[];p.on('pageerror',e=>errors.push(e.message));
 await p.goto(pathToFileURL(process.argv[2]+'/index.html').href);
 const images=()=>p.evaluate(()=>Promise.all(Array.from(document.images,i=>i.decode())));
 await images();
 await p.screenshot({path:process.argv[3]+'/pair.png'});
 for(let i=0;i<6;i++) {
   await p.locator('select').first().selectOption({index:i});
   for (let j=0;j<11;j++) {
     await p.locator('button').nth(j).evaluate(b=>b.click());await images();
     assert((await p.locator('article img').first().getAttribute('src')).startsWith('frames/'+['human_f','human_m','orc_m','orc_f','saive_f','saive_m'][i]+'_'));
   }
 }
 await p.setViewportSize({width:390,height:840});
 assert(await p.evaluate(()=>document.documentElement.scrollWidth<=390));
 console.log("66 views");
 const url=pathToFileURL('C:/Polyana/Dolya/Library/index.html').href;
 for(const i of [43,44,45,46,47,48,107]){
   const ref=i===107?'DI-0107@pilot01':'DI-00'+i+'@rig01';
   await p.goto(url+'#'+ref);await p.waitForFunction(a=>document.querySelector('.version .id')?.textContent===a.split('@')[0]&&document.querySelector('.version select')?.value===a.split('@')[1],ref);
 }
 assert.deepEqual(errors,[]);console.log('PILOT_OK');
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const [file,folder,mode]=process.argv.slice(2);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1366,height:840}});
   const errors=[];
   p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
   p.on('console',m=>{if(m.type()==='error')console.error(m.text().slice(0,240))});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.study!=null,undefined,{timeout:16000});
   const snap=name=>p.screenshot({path:path.join(folder,name+'.png')});
   if(mode==='quick'){
     await snap('home');
     for(const [name,cam,t,lid,len] of [['above','top',.538,'off',368],['fold','top',.735,'one',368],
         ['rest','top',.012,'one',308],['front','front',.392,'full',368],['closed','home',0,'full',308]]){
       await p.evaluate(args=>study.seek(args),{cam,t,lid,len});await snap(name);
     }
   }else if(mode==='check'){
     for(const sel of ['cam','lid','len','t']){
       const btns=await p.locator('[data-'+sel+']').all();
       for(const b of btns){
         await b.click();
         const val=await b.getAttribute('data-'+sel),got=await p.evaluate(k=>study.state[k],sel);
         assert.equal(String(got),sel==='t'?String(Number(val)/1000):val);
       }
     }
     await p.click('#play');await p.waitForFunction(()=>study.state.t>.025&&study.state.t<.95);
     await p.click('#play');
     const t=await p.evaluate(()=>study.state.t);await p.waitForTimeout(240);
     assert.equal(t,await p.evaluate(()=>study.state.t));assert.equal(false,await p.evaluate(()=>study.state.run));
     await p.locator('#slider').fill('410');assert.equal(.41,await p.evaluate(()=>study.state.t));
     await p.selectOption('#speed','1');
     await p.locator('#slider').fill('991');await p.click('#play');await p.waitForFunction(()=>study.state.t<.55);
     await p.click('#play');
     await p.evaluate(()=>study.seek({cam:'home',lid:'full',len:368,t:.394}));
     for(const [width,height] of [[1440,900],[1366,768],[390,844]]){
       await p.setViewportSize({width,height});await p.waitForTimeout(125);
       assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await snap('size'+width)
     }
     console.log('Controls, loop, pause, viewport OK.');
   }else await require('./film.cjs')(p,folder,mode);
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

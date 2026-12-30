const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
async function review(file,out){
 fs.mkdirSync(out);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1366,height:768}}),issues=[];
   p.on('pageerror',err=>issues.push(err.message));
   p.on('request',req=>{if(/^https?:/.test(req.url()))issues.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
   const state=()=>p.evaluate(()=>({...studio.state,eye:studio.camera.position.toArray()}));
   const snap=name=>p.screenshot({path:path.join(out,name+'.png')});
   const start=await state();
   assert.equal(start.f,49);assert.equal(start.old,false);
   await snap('New');
   await p.click('#old');assert.equal((await state()).old,true);
   assert.deepEqual((await state()).eye,start.eye);
   await snap('Earlier');
   await p.click('#new');assert.deepEqual((await state()).eye,start.eye);
   await p.click('#section');
   await p.waitForFunction(()=>studio.state.f>=55&&studio.state.run);
   await p.waitForFunction(()=>studio.state.f<46&&studio.state.run);
   await p.click('#run');
   assert.equal((await state()).run,false);
   await p.selectOption('#fieldSize','16');
   await p.click('[data-clip="Dive"]');
   assert.equal((await state()).cam,'tact16');
   await p.click('#section');assert.equal((await state()).cam,'tact16');
   await p.click('#run');await p.locator('#slider').fill('49');
   assert.equal((await state()).f,49);
   await snap('Tactical');
   await p.click('[data-cam="close"]');
   await p.click('#plain');assert.equal(await p.locator('#swap').isVisible(),false);
   await p.click('#plain');
   for(const width of [1920,1440,1366,1280,1050,821,770,390,360]){
     await p.setViewportSize({width,height:width>1400?900:width<800?844:768});
     await p.waitForTimeout(100);
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),'layout '+width);
     if([1280,390].includes(width))await snap('Width'+width);
   }
   const tracks=await p.evaluate(()=>{
     const result=[];
     for(const old of [true,false]){
       for(let f=32;f<=76;f+=.5){
         studio.set({old,clip:'Dive',f,run:false});
         const obj=studio.parts.Body,a=obj.geometry.attributes.position;
         const tip=obj.applyBoneTransform(RAW.tip,obj.position.clone().fromBufferAttribute(a,RAW.tip));
         result.push({old,f,tip:tip.applyMatrix4(obj.matrixWorld).toArray(),
                      q:['Abdomen','Belly','Sheath','Sting'].map(k=>studio.joints[k].quaternion.toArray())});
       }
     }
     return result;
   });
   assert.deepEqual(issues,[]);
   fs.writeFileSync(path.join(out,'tracks.json'),JSON.stringify(tracks),{flag:'wx'});
   console.log('Toggle, focus, section, tactical playback, 9 widths and',tracks.length,'poses verified');
 }finally{await browser.close()}
}
review(...process.argv.slice(2)).catch(err=>{console.error(err);process.exitCode=1});

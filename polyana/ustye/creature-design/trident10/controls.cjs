const assert=require('node:assert/strict');
module.exports=async(p,snap,save)=>{
 const get=key=>p.evaluate(k=>studio.state[k],key);
 for(const key of ['clip','cam']){
   for(const b of await p.locator('[data-'+key+']').all()){
     await b.click();assert.equal(await get(key),await b.getAttribute('data-'+key));
   }
 }
 assert.equal(await get('f'),56);assert.equal(await get('clip'),'Dive');
 await p.locator('#slider').fill('32.25');assert.equal(await get('f'),32.25);
 await p.click('#next');assert.equal(await get('f'),33);
 await p.click('#prev');assert.equal(await get('f'),32);
 await p.click('[data-f="56"]');assert.equal(await get('f'),56);
 for(const v of ['16','32']){
   await p.selectOption('#fieldSize',v);assert.equal(await get('cam'),'tact'+v);
 }
 for(const id of ['plain','trail','light','loop']){
   const init=await get(id);await p.click('#'+id);assert.notEqual(init,await get(id));await p.click('#'+id)
 }
 await p.click('[data-clip="All"]');await p.locator('#slider').fill('355.75');await p.click('#run');
 await p.waitForFunction(()=>studio.state.f>=84&&studio.state.f<150&&studio.state.run);
 await p.click('#run');const f=await get('f');await p.waitForTimeout(210);assert.equal(await get('f'),f);
 await p.click('[data-clip="Hover"]');await p.locator('#slider').fill('143.5');await p.click('#run');
 await p.waitForFunction(()=>studio.state.f<60&&studio.state.run);await p.click('#run');
 await p.selectOption('#speed','.25');assert.equal(await get('speed'),.25);
 await p.click('[data-clip="Takeoff"]');await p.locator('#slider').fill('83.75');await p.click('#run');
 await p.waitForFunction(()=>studio.state.f===84&&!studio.state.run);
 await p.click('[data-cam="wide"]');
 const samples=[];
 for(const [clip,frames] of Object.entries({All:[0,20,20.25,36,83.5,84,86,121,227.5,228,249,259,283.5,284,285,304,355.5,356],
  Takeoff:[0,20,24,52.25,84],Hover:[0,2,4,8,66,100.5,144],Dive:[0,16,24,35.25,46,54,55.75,56,56.5,72,88,102,128]})){
   for(const f of frames){
     samples.push(await p.evaluate(({clip,f})=>{
       studio.set({clip,f,run:false});
       const results={};
       for(const [k,obj] of Object.entries(studio.parts)){
         const a=obj.geometry.attributes.position;
         results[k]=[0,Math.floor(a.count*.25),Math.floor(a.count*.50),a.count-1].map(i=>
           obj.applyBoneTransform(i,obj.position.clone().fromBufferAttribute(a,i)).applyMatrix4(obj.matrixWorld).toArray());
       }
       return {clip,f,results};
     },{clip,f}));
   }
 }
 save('positions.json',JSON.stringify(samples));
 await p.evaluate(()=>studio.set({cam:'follow',clip:'All',f:120,run:false}));
 for(const [width,height] of [[1440,900],[1366,768],[390,844]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(180);
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await snap('size'+width)
 }
 console.log('Checked playback, stance, subframes, loop, pause, controls, 3 widths and',samples.length,'poses.');
};

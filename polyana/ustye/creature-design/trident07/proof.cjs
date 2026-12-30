const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const [file,folder,mode]=process.argv.slice(2);
const save=(name,data)=>fs.writeFileSync(path.join(folder,name),data,{flag:'wx'});
async function quick(p,snap){
 await snap('Home');
 for(const [name,cam,clip,f,lid,bones] of [
   ['Front','front','Unfurl',82,'full','none'],['Open','top','Unfurl',116,'off','none'],
   ['Veins','top','Unfurl',116,'off','vein'],['Nest','nest','Unfurl',181,'one','none'],
   ['Rest','home','Unfurl',0,'full','none'],['Body','belly','Guard',65,'full','body'],
   ['Bite','head','Guard',66,'full','none'],['Side','side','Guard',82,'full','none'],
   ['Left','home','Left',110,'full','none'],['Rig','home','Unfurl',82,'ghost','all']]){
   await p.evaluate(opts=>studio.set(opts),{cam,clip,f,lid,bones});await snap(name);
 }
}
async function inspect(p,snap){
 const get=key=>p.evaluate(k=>studio.state[k],key);
 for(const key of ['clip','cam','lid']){
   for(const b of await p.locator('[data-'+key+']').all()){
     await b.click();assert.equal(await get(key),await b.getAttribute('data-'+key));
   }
 }
 for(const v of ['all','body','wing','vein','none']){
   await p.selectOption('#bones',v);assert.equal(await get('bones'),v);
 }
 await p.click('[data-clip="Unfurl"]');await p.click('#reset');
 await p.locator('#slider').fill('87.25');assert.equal(await get('f'),87.25);
 await p.click('#next');assert.equal(await get('f'),88);await p.click('#prev');assert.equal(await get('f'),87);
 await p.click('button[data-f="181"]');assert.equal(await get('f'),181);
 await p.locator('#slider').fill('215.5');await p.click('#play');
 await p.waitForFunction(()=>studio.state.f<150&&studio.state.run);await p.click('#play');
 let f=await get('f');await p.waitForTimeout(240);assert.equal(await get('f'),f);
 await p.selectOption('#speed','1');await p.click('#dark');assert(await get('dark'));
 await p.click('button[data-f="82"]');
 await p.click('summary');await p.selectOption('#joint','Wing.L');
 const tip=()=>p.evaluate(()=>['Membrane.L','Membrane.R'].map(k=>{
   const mesh=studio.parts[k],i=1001;
   return mesh.applyBoneTransform(i,mesh.position.clone().fromBufferAttribute(mesh.geometry.attributes.position,i)).toArray();
 }));
 const before=await tip();
 await p.locator('#az').fill('15');let changed=await tip();
 assert.notDeepEqual(before[0],changed[0]);assert.deepEqual(before[1],changed[1]);
 await snap('Angle');await p.click('#zero');assert.deepEqual(before,await tip());
 await p.locator('#ax').fill('-10');await p.click('#next');
 assert.deepEqual(await get('offset'),[0,0,0]);await p.click('#reset');
 const rows=[];
 for(const clip of ['Unfurl','Guard','Left','Right'])for(const f of [0,30.5,53,82,106.25,141,clip==='Guard'?156:216]){
   rows.push(await p.evaluate(({clip,f})=>{
     studio.set({clip,f});
     const positions={};
     for(const [k,obj] of Object.entries(studio.parts)){
       const x=obj.geometry.attributes.position;
       positions[k]=[0,Math.floor(x.count/3),Math.floor(x.count*.5),x.count-1].map(i=>
         obj.applyBoneTransform(i,obj.position.clone().fromBufferAttribute(x,i)).applyMatrix4(obj.matrixWorld).toArray());
     }
     return {clip,f,positions};
   },{clip,f}));
 }
 save('positions.json',JSON.stringify(rows));
 await p.evaluate(()=>studio.set({cam:'home',clip:'Unfurl',f:82}));
 for(const [width,height] of [[1440,900],[1366,768],[390,844]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(130);
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await snap('size'+width);
 }
 console.log(rows.length,'poses, playback, pause, controls, isolated left twist and reset OK');
}
(async()=>{
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1366,height:840}});
   const errors=[];
   p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
   p.on('console',m=>{if(['warning','error'].includes(m.type())&&!m.text().includes('GPU stall')){
     console.error(m.text().slice(0,200));if(m.type()==='error')errors.push(m.text().slice(0,100))}});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:16000});
   const snap=name=>p.screenshot({path:path.join(folder,name+'.png')});
   if(mode==='quick')await quick(p,snap);
   else if(mode==='check')await inspect(p,snap);
   else await require('./film.cjs')(p,folder,mode);
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

// Offline navigation, file targets, comparison modes, camera matrix, actual local video seeking.
const {chromium}=require(process.env.PW_CORE);
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL,fileURLToPath}=require('node:url');
const [root,out,mode]=process.argv.slice(2);
(async()=>{
 fs.mkdirSync(out,{recursive:false});
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
  const p=await b.newPage({viewport:{width:1440,height:960},deviceScaleFactor:1,reducedMotion:'reduce'});
  const faults=[],urls=new Set();
  p.on('pageerror',e=>faults.push(e.message));
  p.on('request',r=>{if(!r.url().startsWith('file:'))faults.push(r.url());else urls.add(r.url())});
  p.on('requestfailed',r=>{if(!r.failure().errorText.includes('ABORTED')&&!(mode==='draft'&&r.url().includes('.mp4')))faults.push(r.url())});
  const shot=id=>p.screenshot({path:path.join(out,id+'.png')});
  const images=async()=>p.evaluate(async()=>{
    await Promise.all([...document.images].map(im=>{im.loading='eager';return im.decode()}));
    return [...document.images].map(im=>[im.currentSrc,im.naturalWidth,im.naturalHeight])
  });
  const click=async selector=>p.locator(selector).click();
  await p.goto(pathToFileURL(path.resolve(root,'index.html')).href);
  await images();await shot('start');
  for(let key of ['K01','F03']){
   await click('#species [data-v="'+key+'"]');
   for(let v of ['three','head','palm','pbr','study','basis']){
    await click('#views [data-v="'+v+'"]');
    for(let k of (['basis','study'].includes(v)?[null]:['E','B','G'])){
     if(k)await p.selectOption('#pickB',k);
     await images();
    }
   }
   await click('#views [data-v="head"]');await click('#mode');
   await p.focus('#wipe');await p.keyboard.press('ArrowRight');await images();
   assert(await p.locator('#wipe').evaluate(e=>e.valueAsNumber>50));
   await shot('wipe'+key);await click('#mode');await click('#swap');await click('#swap');
   await click('#views [data-v="three"]');
  }
  let frames=0;
  for(let key of ['K01','F03']){
   await click('#fieldSpecies [data-v="'+key+'"]');
   for(let d of ['02','16','32']){
    await click('#dist [data-v="'+d+'"]');
    for(let light of ['day','mask','fire']){
     await click('#lights [data-v="'+light+'"]');
     for(let theta of ['000','090','180','270']){
      await p.selectOption('#angle',theta);
      const all=await images();const shots=all.filter(([u])=>u.includes('/field/')||u.includes('/close/'));
      assert.equal(shots.length,6);frames+=shots.length;
      assert(shots.every(([u,w])=>u.includes(key)&&w===({'02':1320,'16':300,'32':150})[d]));
     }
    }
   }
  }
  await click('#gain');await images();await shot('distance');
  const links=await p.evaluate(()=>Array.from(document.links).map(a=>a.href));
  for(let href of links){
   if(mode==='draft'&&/RESULT\.md|\.mp4/.test(href))continue;
   assert(fs.existsSync(fileURLToPath(href)),href);
  }
  const screens=[];
  for(let width of [1920,1366,1024,810,768,600,390,360]){
   await p.setViewportSize({width,height:900});await p.evaluate(()=>window.scrollTo(0,0));await images();
   const w=await p.evaluate(()=>document.documentElement.scrollWidth);screens.push([width,w]);assert(w<=width+1);
   if([1366,390].includes(width))await shot('width'+width)
  }
  let played=0;
  if(mode!=='draft'){
   await p.setViewportSize({width:1420,height:900});
   await p.waitForFunction(()=>document.querySelector('video').duration>62);
   const times=await p.evaluate(()=>sections.map(q=>q[0]));
   for(let i=0;i<times.length;i++){
    await p.locator('#chapters button').nth(i).click();
    await p.waitForFunction(t=>{let v=document.querySelector('video');return !v.seeking&&!v.paused&&v.currentTime>t+.055&&v.currentTime<t+1.6},times[i],{timeout:8000});
    await p.evaluate(()=>document.querySelector('video').pause());played++
   }
   await p.locator('video').scrollIntoViewIfNeeded();await shot('film');
  }
  const result={frames,links:links.length,screens,played,faults,local:urls.size};
  fs.writeFileSync(path.join(out,'result.json'),JSON.stringify(result,null,2));
  console.log(result);
  assert.deepEqual(faults,[])
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

// Run with local Playwright Core and Chrome on the offline build.
const {chromium}=require(process.env.PW_CORE||'playwright-core');
const path=require('node:path');
const fs=require('node:fs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const assert=require("node:assert/strict");
(async()=>{
 const src=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]);
 fs.mkdirSync(out);
 const url=pathToFileURL(src).href;
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']});
 try{
 const page=await browser.newPage({viewport:{width:1480,height:950},locale:'ru-RU',reducedMotion:'reduce'});
 page.setDefaultTimeout(5000);
 const failures=[];
 page.on('pageerror',err=>failures.push(err.message));
 page.on('requestfailed',r=>{if(!r.failure().errorText.includes('ABORTED'))failures.push(r.url())});
 page.on('request',r=>{if(!r.url().startsWith('file:'))failures.push(r.url())});
 const q=s=>page.locator(s);
 const click=async s=>q(s).first().click();
 const expect=async (s,txt)=>{const a=(await q(s).first().textContent()).replace(/\s/g,' ');assert(a.includes(txt),s+' expected '+txt+' in '+a.slice(0,200))};
 const wait=async s=>q(s).first().waitFor({state:'visible'});
 const images=async sel=>page.evaluate(async s=>{const a=Array.from(document.querySelectorAll(s));await Promise.all(a.map(async im=>{im.loading='eager';await im.decode()}));return a.length},sel);
 const shot=async n=>page.screenshot({path:path.join(out,n+'.png')});
 await page.goto(url);await wait('.card');
 const stats=await page.evaluate(()=>JSON.parse(document.querySelector('#records').textContent).stats);
 const initial=await images('.card img');
 await shot('landing');
 assert.equal(initial,stats.cards);
 await click('.card[data-id="DI-0001@v08"]');await wait('.inspector');
 await images('#detail img');await shot('single');
 await expect('#content','Гончая');
 await expect('#content','26 792');
 await expect('.statbox','32');
 await expect('.statbox','25');
 await q('.action button').last().click();
 await wait('.pair');await images('.pair img');
 await expect('#content','Длины или привязка различаются');
 const second=q('.pair select').nth(1);
 assert.equal(await second.inputValue(),'DI-0002@v08');
 await expect('#content','33 клипов');await expect('#content','pinLeft');await expect('#content','3,495');await shot('compare');
 await second.selectOption('DI-0002@v07');
 await expect('#content','bite, run');await expect('#content','2 клипов');await shot('compare-trial');
 await click('#return');await wait('.inspector');
 await q('.version select').selectOption('v07');
 await page.waitForFunction(()=>location.hash.includes('@v07'));
 await expect('#content','Предыдущая привязка');
 await click('#close');await q('dialog').waitFor({state:'hidden'});
 await q('#search').fill('матерая');await expect('#list','Матёрая');
 await click('.card[data-id="DI-0002@v08"]');await wait('.inspector');
 await expect('#content','28 786');await expect('#content','pinRight');await shot('matron');
 await page.getByRole('button',{name:'Борзые вместе · 1080p60',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('video')?.currentTime>.08);
 await click('#close');await q('dialog').waitFor({state:'hidden'});
 await q('#search').fill('54a6cc12bf62');assert.equal(await q('.card').count(),1);
 await q('#search').fill('несуществующий запрос');await wait('.blank');
 await click('#clear');
 await click('#rig');assert.equal(await q('.card').count(),stats.animated);
 await click('#clear');await click('#history');
 assert.equal(await q('.card').count(),stats.versions);
 await click('#clear');await click('#moves');
 await wait('.rowbox');await shot('motions');
 assert.equal(await q('.rowbox .chip').count(),stats.clips);
 await q('#search').fill('run');await expect('#list','Матёрая');
 await q('#search').fill('DI-0001@v08#strike');await click('.rowbox .chip');
 await wait('.inspector');await expect('#content','DI-0001@v08#strike');
 await click('#close');await click('#clear');await click('#copies');await wait('details.block');
 assert.equal(await q('details.block').count(),stats.same_bytes);
 await click('details.block summary');await shot('copies');
 await q('#search').fill('54a6cc12bf62');assert.equal(await q('details.block').count(),1);
 await click('#clear');await click('#catalog');await wait('.card');
 let links=new Set();
 const refs=await page.evaluate(()=>JSON.parse(document.querySelector('#records').textContent).cards.flatMap(c=>c.versions.map(v=>[c.id+'@'+v.rev,v.files.length])));
 for(const [ref,n] of refs){
  await page.evaluate(r=>{location.hash=r},ref);
  await page.waitForFunction(r=>document.querySelector('.version .id')?.textContent===r.split('@')[0]&&document.querySelector('.version select')?.value===r.split('@')[1],ref);
  const a=await q('.file a').evaluateAll(nodes=>nodes.map(el=>el.href));
  assert.equal(a.length,n,ref);
  for(const x of a)links.add(x);
  assert.equal(await images('#content .inspector img'),1,ref);
 }
 for(const x of links)if(!fs.existsSync(fileURLToPath(x)))failures.push(x);
 assert.equal(links.size,stats.paths);
 await click('#close');await wait('.card');
 const screens=[];
 for(const width of [360,390,540,768,834,900,1024,1280,1440,1920]){
  await page.setViewportSize({width,height:880});
  if([390,1024].includes(width))await shot('screen'+width);
  const total=await page.evaluate(()=>document.documentElement.scrollWidth);screens.push([width,total]);
  if(total>width)failures.push('body '+width+' '+total);
  await click('.card');await wait('.inspector');
  const dialog=await page.evaluate(()=>{let d=document.querySelector('dialog');return [d.clientWidth,d.scrollWidth]});
  if(dialog[1]>dialog[0]+1)failures.push('dialog '+width+' '+dialog);
  if(width===390)await shot('mini');
  await click('#close');await wait('.card')
 }
 await page.goto(url+'#M2-1#run');await wait('.inspector');await expect('#content','2,45 м');
 await page.goto(url+'#DI-0001@v08/controls');await wait('.inspector');await page.waitForFunction(()=>[...document.querySelectorAll('.file')].some(x=>x.style.background&&x.textContent.includes('Скелет с управлением лапами')));
 await page.goto(url+'#DI-0001@v08');await wait('.inspector');await page.waitForFunction(()=>document.querySelector('#detail').scrollTop===0 && !document.querySelector('.file[style]'));
 await page.getByRole('button',{name:'Движение',exact:true}).click();
 await page.waitForFunction(()=>document.querySelector('video')?.currentTime>.08,null,{timeout:10000}).catch(async e=>{console.log('Playback',await page.evaluate(()=>{let v=document.querySelector('video');return [location.hash,v?.readyState,v?.paused,v?.error?.message,v?.currentSrc]}),failures);throw e});
 await click('#close');await click('#guide');await expect('#content','Как добавить');
 const result={stats,links:links.size,initial,versions:refs.length,screens,failures};
 fs.writeFileSync(path.join(out,'results.json'),JSON.stringify(result,null,2));
 console.log(result);
 assert.deepEqual(failures,[])
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

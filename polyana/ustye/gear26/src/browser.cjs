const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict');
const qa='C:/Polyana/_work/Ustye/Gear26', art=process.argv[2]||'C:/Polyana/Dolya/art/Gear26', out=process.argv[3]||qa+'/browser';
const {chromium}=require(process.env.PW_CORE||qa+'/view/node_modules/playwright-core');
fs.mkdirSync(out,{recursive:true});
(async()=>{
const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader']});
const page=await browser.newPage({viewport:{width:1540,height:954},locale:'ru-RU'});
page.setDefaultTimeout(15000);
const errs=[];page.on('pageerror',e=>{errs.push(e.message);console.log(String(e))});
page.on('console',e=>{if(['warning','error'].includes(e.type))console.log(e.text().slice(0,200))});
page.on('requestfailed',q=>{if(!q.failure()?.errorText.includes('ABORTED'))errs.push(q.url().slice(0,100))});
page.on('request',q=>{if(/^https?:/.test(q.url()))errs.push(q.url())});
const $=q=>page.locator(q),click=q=>$(q).first().click(),shot=async name=>{await page.evaluate(()=>Promise.all(Array.from(document.images).filter(x=>x.src).map(i=>i.decode())));await page.screenshot({path:path.join(out,name+'.png')})};
const count=async n=>page.waitForFunction(n=>Number(document.querySelector('#triangles').textContent.replace(/\D/g,''))===n,n);
try{
await page.goto(pathToFileURL(path.resolve(art,'index.html')).href);
await count(87644);
await shot('start');console.log('OPEN OK');
await click('#turn');await shot('back');await click('#pack');await count(63726);
assert.equal(await $('#rows [data-id="EQ34"] img').count(),1);await shot('drop');
await $('#slots [data-id="E21"]').dragTo($('#rows [data-id="E21"]'));await count(87644);
await click('#turn');await click('[data-q=low]');await count(12403);await shot('far');
const totals={E02:376,E11:700,E37:1434,E21:2484,EQ34:880};let rem=12403;
for(const [id,n] of Object.entries(totals)){
 await $('#rows [data-id="'+id+'"]').dragTo($('#slots [data-id="'+id+'"]'));
 rem-=n;await count(rem);assert.equal(await $('#slots img').count(),5-await $('#rows img').count())
}
await shot('base');await click('#reset');await count(12403);
await $('#rows [data-id=E02]').dblclick();await count(12403-376);await click('#equip');await count(12403);
await click('#enlarge');assert(await $('#pop').isVisible());await page.keyboard.press('Escape');
await click('[data-q=full]');await count(87644);await click('[data-tab=compare]');await shot('compare');
assert.equal(await $('#table img').count(),15);await click('#table button');await click('#close');
await click('[data-tab=field]');await shot('stage');await click('#drop');await click('[data-w="32"]');await click('#face');
await page.waitForFunction(()=>document.querySelector('#shot').src.endsWith('front32_lod_drop.png'));
await click('#bigFrame');await shot('open');await click('#close');await click('[data-tab=fitting]');
const screens=[];
for(const [width,height] of [[1920,1080],[1366,768],[1280,720],[1024,768],[390,844]]){
 await page.setViewportSize({width,height});await page.waitForTimeout(150);
 const wh=await page.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight]);
 screens.push([width,height,...wh]);assert(wh[0]<=width);
 if(width===1366||width===390)await shot('fit'+width);
}
console.log({screens,errs});assert.deepEqual(errs,[]);
fs.writeFileSync(path.join(out,'result.json'),JSON.stringify({screens,errs,all:'OK'},null,2));
} catch(e){await page.screenshot({path:path.join(out,'error.png')});throw e}
finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

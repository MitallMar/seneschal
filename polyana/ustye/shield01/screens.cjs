const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require(path.join(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'));
const [dir,out]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:false});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,
   args:['--enable-unsafe-swiftshader','--disable-background-timer-throttling']});
 try{
 const errors=[],hits=new Set();
 const p=await browser.newPage({viewport:{width:1600,height:940}});
 p.on('pageerror',e=>errors.push(String(e)));p.on('requestfailed',r=>errors.push(r.url()));
 p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
 p.on('request',r=>{if(!/^(blob|file|data):/.test(r.url()))errors.push(r.url());hits.add(r.url())});
 const size=async(w,h)=>p.setViewportSize({width:w,height:h});
 const click=s=>p.locator(s).click({timeout:8000});
 const screen=async(label,check=true)=>{
    await p.evaluate(async()=>{await Promise.all([...document.images].map(im=>im.decode()));await document.fonts.ready});
    if(check)assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth),'overflow '+label);
    if(label)await p.screenshot({path:path.join(out,label+'.png'),fullPage:true});
 };
 const flag=key=>click('[data-flag="'+key+'"]');
 const tab=key=>click('[data-tab="'+key+'"]');
 const waiting=async s=>{await p.waitForFunction(k=>document.querySelector('#work').dataset.mesh===k&&document.querySelector('#loading').hidden,s,{timeout:15000})};
 await p.goto(pathToFileURL(path.resolve(dir,'index.html')).href);
 await screen('shelf');assert.equal(await p.locator('.card').count(),4);
 const catalog=JSON.parse(fs.readFileSync(path.join(dir,'catalog.json'),'utf8'));
 const refs=await p.locator('.card .subline a').evaluateAll(nodes=>nodes.map(el=>el.href));
 const library=await browser.newPage({viewport:{width:1380,height:940}});
 for(const link of refs){
   const key=new URL(link).hash.slice(1);
   assert(Object.values(catalog.versions).includes(key));
   await library.goto(link);
   await library.waitForFunction(k=>document.querySelector('dialog[open] .version .id')?.innerText===k.split('@')[0] && document.querySelector('dialog[open] .version select')?.value===k.split('@')[1],key,{timeout:8000});
   assert(await library.locator('dialog[open] .file').count()>=10);
 }
 await library.close();
 await flag('alt');await screen('alt');await flag('alt');
 await flag('rear');await screen('reverse');
 await flag('clay');await screen('neutral');
 await click('#blind');assert.equal(await p.locator('.card a').count(),0);
 await click('#blind');await flag('face');
 await tab('wear');await screen('orc');
 const numbers=await p.locator('#body option').count();assert.equal(numbers,6);
 for(let i=0;i<6;i++){
    await p.selectOption('#body',String(i));await screen('person'+i);
    for(const k of ['alt','march','alt','march']){await flag(k);await screen('')}
 }
 await tab('field');await screen('field');await flag('torch');await screen('light');
 await tab('shelf');await size(390,840);await screen('phone');await size(1280,720);await screen('laptop');
 await size(1540,936);await click('[data-open="E12"]');
 await waiting('E12_steel');await screen('inspection');
 for(const k of ['E35','E11','E12','E36']){
    await click('[data-choice="'+k+'"]');await waiting(k+'_steel');
    await click('#front');await screen('front'+k);
    await click('#rear');await screen('back'+k);
    await click('#side');await flag('lod');await waiting(k+'_steel_lod');
    await flag('plain');await flag('finish0');
    if(k!=='E11'){
        await flag('finish1');await waiting(k+'_special_lod');
        await flag('detail');await waiting(k+'_special');
        await flag('parts');await waiting(k+'_raw');
        const want=await p.evaluate(k=>window.SHIELDS.cards[k].parts[0],k);
        assert.equal(await p.locator('#work').getAttribute('data-count'),String(want));
        await click('#front');
        await p.locator('#spread').focus();await p.keyboard.press('End');
        await p.locator('#work canvas').click();await screen('parts'+k);
        await flag('lod');await waiting(k+'_raw_lod');await flag('finish0');
    }
    await flag('detail');await waiting(k+'_steel');
 }
 await click('#spin');await click('#spin');await size(390,844);await screen('phone3d');
 await click('#take');await screen('phoneWear');
 assert.deepEqual(errors,[]);
 console.log('VIEW_OK',hits.size,'requests,',numbers,'actors');
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

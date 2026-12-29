const path=require('node:path'), {pathToFileURL}=require('node:url'), assert=require('node:assert/strict')
const root=path.resolve(process.argv[2])
const {chromium}=require(path.join(root,'web/node_modules/playwright-core'))
;(async()=>{
 const b=await chromium.launch({executablePath:process.argv[3],headless:true,
  args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader']})
 try{
 const p=await b.newPage({viewport:{width:1360,height:890}}),errors=[]
 p.setDefaultTimeout(5000)
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 p.on('request',r=>{if(!/^(file|data):/.test(r.url()))errors.push(r.url())})
 p.on('requestfailed',r=>errors.push(r.url()))
 await p.goto(pathToFileURL(path.join(root,'index.html')).href)
 const shot=async n=>p.screenshot({path:path.join(root,n+'.png'),fullPage:true})
 const state=async()=>p.evaluate(()=>['stamp','gap','line','outcome'].map(id=>document.getElementById(id).textContent))
 const select=async n=>p.click('[data-key='+n+']')
 console.log(await state())
 await shot('review')
 assert.deepEqual(errors,[])
 assert.equal((await state())[3],'Сигнал подтверждён')
 await p.click('#zoom');await p.click('#solo');await p.click('#mesh')
 await shot('detail')
 for(const n of ['start','miss','run','leapLeft360','arm','both']){
  await select(n);const s=await state();console.log(s)
  assert.equal(s[3],n==='both'?'Сигнал подтверждён':n==='miss'?'Лишняя тревога':'Пропуск')
 }
 await p.click('#single');assert.equal((await state())[3],'Обе проверки чисты')
 await p.click('#both');await p.locator('#slider').press('ArrowLeft')
 assert.equal((await state())[3],'Пропуск')
 await p.locator('#slider').press('ArrowLeft');assert.equal((await state())[3],'Обе проверки чисты')
 await p.selectOption('#level',{index:4});assert.equal((await state())[3],'Лишняя тревога')
 await select('both');await p.click('#zoom');await p.click('#solo');await shot('both')
 await select('run');await p.click('#back');await p.click('#back');assert.equal((await state())[3],'Обе проверки чисты')
 await p.click('#play');await p.waitForFunction(()=>document.querySelector('#slider').value>68)
 await p.click('#reset')
 for(const width of [1440,1024,840,560,360]){
   await p.setViewportSize({width,height:840})
   assert.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
 }
 assert.deepEqual(errors,[])
 console.log('VIEW_OK')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

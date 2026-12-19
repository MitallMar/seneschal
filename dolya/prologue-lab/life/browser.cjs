'use strict'
const {chromium}=require(process.env.PW_CORE||'playwright-core')
const A=require('node:assert/strict')
const path=require('node:path')
const {pathToFileURL}=require('node:url')
const G=require('./game.cjs')
const out=path.resolve(process.argv[2]||'../../../../out/stage2')
async function run(){
 const browser=await chromium.launch({executablePath:process.env.BROWSER_EXE,headless:true})
 try{
 for(const [width,height] of [[1366,768],[390,844]]){
   const ctx=await browser.newContext({viewport:{width,height},acceptDownloads:true,offline:true})
   const page=await ctx.newPage()
   const errors=[]
   page.on('pageerror',e=>errors.push(e.message))
   page.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())})
   page.setDefaultTimeout(2500)
   await page.goto(pathToFileURL(path.join(out,'Крытый-ряд.html')).href)
   const cmd=async id=>page.locator('button[data-cmd="'+id+'"]:visible').first().click()
   const text=()=>page.locator('article').innerText()
   async function check(){
     const ok=await page.evaluate(()=>[document.documentElement,...document.querySelectorAll('dialog[open],article,nav')].every(x=>x.scrollWidth<=x.clientWidth+1))
     A(ok,await page.locator('h1').innerText())
   }
   const click=async id=>{
     let target=page.locator('article [data-id="'+id+'"]').first()
     if(!await target.count()){
       await page.locator('[data-cmd=filter][data-id=closed]').click()
       target=page.locator('article [data-id="'+id+'"]').first()
     }
     await target.click()
     if(await page.locator('dialog[open]').count()){
       await check()
       await page.locator('dialog[open] [data-id="'+id+'"]').click()
     }
     await check()
   }
   async function upload(file){
     await page.locator('#upload').setInputFiles(file)
     await page.waitForTimeout(70)
     await check()
   }
   async function checkpoint(){
     const before=await text()
     const wait=page.waitForEvent('download')
     await cmd('save')
     const file=await wait
     const bytes=[]
     for await(const b of await file.createReadStream())bytes.push(b)
     const data=Buffer.concat(bytes)
     // Playwright owns the temporary download for the lifetime of this context.
     await cmd('prev')
     await upload({name:'resume.json',mimeType:'application/json',buffer:data})
     A.equal(await text(),before)
     return JSON.parse(data)
   }
   const start=async (id,world)=>{
     await page.locator('summary').first().click()
     await page.selectOption('#world',world)
     await click(id)
   }
   const go=async line=>{for(const id of line.split(' '))await click(id)}
   const again=async()=>{await cmd('restart');await cmd('confirm')}
   const sample=async name=>upload(path.join(out,'Путь-'+name+'.json'))
   await check()
   await start('play','A')
   await go('ring seam self sign rest')
   A.equal((await checkpoint()).mode,'short')
   await go('rent read olesh coal gate')
   A((await text()).includes('Третий рывок'))
   await go('ring line boat child row axle alone iva')
   A((await text()).includes('отказывается'))
   await checkpoint()
   await go('ok yar ruta both inspect pair walk work yes yes self help help go take four friends rest keep my')
   const record=await checkpoint()
   A.deepEqual(record.first,G.kits.dry.split(' '))
   const pending=await text()
   await go('now listen')
   A(!(await text()).includes('Все вышли'))
   const saved=await checkpoint()
   A(!('result' in saved))
   await go('hear talk further')
   A((await text()).includes('Пока тянется нить'))
   await cmd('journal')
   for(const id of ['money','orders','roster','diary']){
     await page.locator('#page button[data-id="'+id+'"]').click()
     await check()
   }
   await cmd('close')
   await sample('Тот-же-гонец')
   A.equal(await text(),pending)
   await go('now listen hear')
   A((await text()).includes('Все вышли'))
   await go('home land')
   await sample('Без-доли')
   await go('nesha bor own stay rest keep my sell end land')
   A((await text()).includes('Пока тянется нить'))
   await sample('Дело-сестры')
   await go('six friends rest buy base aid end land')
   A((await text()).includes('Соня'))
   await sample('Перед-вестью')
   await go('ignore listen hear')
   A.equal(await page.locator('[data-id=write]').count(),0)
   const current=await text()
   await upload({name:'bad.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify({...saved,path:['wrong']}))})
   A.equal(await text(),current)
   A(await page.locator('#alert').isVisible())
   await again()
   await start('skip','D')
   await go('ridge chase rest plan guard ruta stone gate')
   A((await text()).includes('Третий рывок'))
   await again()
   await start('dry','D')
   await go('ford back ink mother door free survey')
   A((await text()).includes('Денег не взяли'))
   A.deepEqual(errors,[])
   console.log(width,height,'offline, play / skip / preset, 4 round trips, refusal, 4 fixture saves, two outcomes, invalid import OK')
   await ctx.close()
 }
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})

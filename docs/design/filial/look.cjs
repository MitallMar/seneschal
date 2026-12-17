// Визуальная и функциональная проверка локальных файлов. Playwright Core и браузер задаются снаружи.
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
const pw=require(process.env.PW_CORE||'playwright-core')
const target=process.argv[2]||path.join(__dirname,'proba.html')
const save=process.argv[3]
async function main(){
 const browser=await pw.chromium.launch({headless:true,executablePath:process.env.BROWSER_EXE})
 try{
 const errors=[]
 const page=await browser.newPage({viewport:{width:1440,height:940},locale:'ru-RU',reducedMotion:'reduce'})
 page.setDefaultTimeout(4500)
 page.on('pageerror',e=>errors.push(String(e)))
 page.on('console',m=>{if(m.type()==='error')errors.push(m.text())})
 const unwanted=[]
 page.on('request',req=>{if(!/^(file|data|blob):/.test(req.url()))unwanted.push(req.url().slice(0,80))})
 const go=async a=>{
   const root=await page.locator('dialog[open]').count()?'dialog[open] ':''
   await page.locator(root+'button[data-a="'+a+'"]:visible').first().click()
 }
 const choose=async(k,v)=>{await go('pick.'+k);await go('choose.'+k+'.'+v)}
 const read=()=>page.locator('#side').innerText()
 const check=async name=>{
   await page.evaluate(async()=>{await Promise.all([...document.images].map(i=>i.decode()))})
   const good=await page.evaluate(async()=>{
    const el=document.querySelector('.portrait')
    if(!art||!el)return true
    const v=getComputedStyle(el).backgroundImage
    if(!v.startsWith('url'))return false
    const pic=new Image();pic.src=art[4];await pic.decode();return pic.naturalWidth>1000
   })
   assert.ok(good,'Не загрузились портреты')
   const sizes=await page.evaluate(()=>[innerWidth,document.documentElement.scrollWidth,document.body.scrollHeight])
   assert.ok(sizes[0]>=sizes[1],JSON.stringify({name,sizes}))
   if(save)await page.screenshot({path:path.join(save,name+'.jpg'),quality:88,fullPage:true})
   console.log(name,sizes.join(' / '))
 }
 if(save)fs.mkdirSync(save,{recursive:true})
 await page.goto(pathToFileURL(path.resolve(target)).href,{waitUntil:'load'})
 if(errors.length)throw Error(errors.join('\n'))
 assert.match(await read(),/80%/)
 await check('01-town')
 await go('year.1');await go('zoom');await go('late');await go('person.2');await page.keyboard.press('Escape')
 await go('zoom');await go('bare');await go('bare')
 await go('loc.market')
 await go('go.group')
 await check('02-party')
 await choose('deep',1)
 assert.match(await read(),/Радко не подпишет/)
 await choose('deal',3)
 await choose('guide',1)
 assert.match(await read(),/вынос 4 из 5/)
 await choose('guide',0)
 await choose('cart',2)
 await choose('charm',1)
 assert.match(await read(),/100%/)
 await go('go.cave')
 await check('03-map')
 await go('go.cash');await check('04-money')
 assert.match(await page.locator('#view').innerText(),/43,75–52,5 м\./)
 assert.match(await page.locator('#view').innerText(),/17,5 м\./)
 await go('go.rep')
 await check('05-repute')
 await go('odds')
 assert.match(await page.locator('#dialog').innerText(),/25 из 25/)
 await page.keyboard.press('Escape')
 await go('send')
 assert.match(await page.locator('#dialog').innerText(),/Седьмая отметка/)
 await check('06-outcome')
 await go('same')
 await go('reset')
 await go('send')
 assert.match(await page.locator('#dialog').innerText(),/шесть отметок/)
 await go('draw');await go('presets')
 await go('preset.2')
 await go('story')
 await page.keyboard.press('Escape')
 await go('go.town')
 await page.setViewportSize({width:1280,height:720})
 await check('07-laptop')
 for(const w of [1024,900,690,390,360]){
   await page.setViewportSize({width:w,height:820})
   for(const t of ['group','cave','cash','rep','town']){
    await go('go.'+t)
    const extra=await page.evaluate(()=>document.documentElement.scrollWidth-innerWidth)
    assert.ok(extra<=0,JSON.stringify({w,t,extra}))
   }
   if(w===390)await check('08-phone')
 }
 await go('loc.mine');await go('presets');await go('preset.3')
 await go('send')
 assert.match(await page.locator('#dialog').innerText(),/Седьмая отметка/)
 assert.deepEqual(errors,[]);assert.deepEqual(unwanted,[])
 console.log('OK · нет ошибок страницы и сетевых запросов')
 }finally{await browser.close()}
}
main().catch(e=>{console.error(e);process.exitCode=1})

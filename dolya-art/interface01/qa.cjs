const {chromium}=require(process.argv[2]), {pathToFileURL}=require('node:url'),path=require('node:path')
const home=process.argv[3],dir=process.argv[4],assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'})
 try {
 const page=await b.newPage({viewport:{width:1920,height:1080},reducedMotion:'reduce'})
 const issues=[]
 page.on('pageerror',e=>issues.push(e.message))
 page.on('requestfailed',r=>issues.push(r.url().slice(0,60)))
 await page.goto(pathToFileURL(path.resolve(home,'Интерфейс.html')).href)
 const wait=()=>page.evaluate(async()=>{await document.fonts.ready;await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)))})
 const go=k=>page.locator('.tab[data-view="'+k+'"]').click({timeout:2600})
 const grab=async (label,folder=dir)=>{
  await wait()
  await page.screenshot({path:path.join(folder,label+'.png')})
 }
 const check=async k=>{
   const over=await page.evaluate(()=>[...document.querySelectorAll('.group,.window,.content,.details,.facts,.map-sheet,.grid-head,.sources,.slots,.heading,.window p,.caption,.person-info,.read,.navline,.tab')].filter(e=>e.clientHeight>0&&(e.scrollWidth-e.clientWidth>4||e.scrollHeight-e.clientHeight>4)).map(e=>[e.className,e.scrollWidth-e.clientWidth,e.scrollHeight-e.clientHeight]))
   if(over.length)issues.push([k,over])
 }
 const click=s=>page.locator(s).first().click({timeout:2000})
 await go('field');await check('field');await grab('01-Поход')
 assert.ok((await page.locator('.read').first().evaluate(e=>e.clientHeight))<20)
 for(const i of [0,1,2]){
   await go('sheet')
   await click('[data-actor="'+i+'"]')
   const name=['Радан','Рута','Эдда'][i]
   assert.equal(await page.locator('.caption h3').innerText(),name)
   await check('sheet'+i);await grab('0'+(2+i)+'-Лист-'+name)
   await click('[data-wear]')
   assert.ok((await page.locator('.details').innerText()).includes(name))
   await check('bag'+i)
   await grab('0'+(5+i)+'-Инвентарь-'+name)
   const result=await page.evaluate(()=>{
    let errors=[]
    for(const slot of document.querySelectorAll('[data-item]')){
      slot.click()
      const box=document.querySelector('.details')
      if(box.scrollHeight>box.clientHeight+1||!slot.title.startsWith(box.querySelector('h3').innerText))errors.push([slot.title,box.scrollHeight-box.clientHeight])
    }
    return errors
   })
   if(result.length)issues.push([name,result])
 }
 await go('field');await click('[data-find]')
 await check('cargo')
 await grab('08-Поклажа')
 assert.equal(await page.locator('.details h3').innerText(),'Кристаллы')
 for(let n=16;n<=27;n++){
   await click('[data-item="'+n+'"]')
   const title=await page.locator('[data-item="'+n+'"]').getAttribute('title')
   assert.ok(title.startsWith(await page.locator('.details h3').innerText()))
   await check('cargo'+n)
 }
 await go('field');await click('.map-pin');await check('map')
 await grab('09-Карта')
 await click('[data-ink="2"]');await click('[data-ink="1"]')
 await grab('10-Запись-капитана')
 const variants=new Set()
 const reports=await page.evaluate(()=>{
   const states=[]
   for(let p=0;p<8;p++){
     document.querySelectorAll('[data-ink]').forEach((_,i)=>{
       const btn=document.querySelector('[data-ink="'+i+'"]')
       if((btn.getAttribute('aria-pressed')==='true')!==!!(p&(1<<i)))btn.click()
     })
     const g=document.querySelector('.vellum')
     states.push([g.innerHTML.length,g.textContent])
   }
   return states
 })
 for(let i=0;i<8;i++){
   const [length,txt]=reports[i];variants.add(length)
   assert.equal(txt.includes('Озеро'),!!(i&1));assert.equal(txt.includes('Стоянка'),!!(i&2));assert.equal(txt.includes('Друза'),!!(i&4))
 }
 assert.equal(variants.size,8)
 await click('[data-all]');await page.keyboard.press('Escape')
 for(const [w,h] of [[1280,720],[1366,768],[1600,900],[1920,1080],[1024,768]]){
  await page.setViewportSize({width:w,height:h})
  for(const k of ['field','sheet','bag','cargo','map']){
   await go(k);await wait();await check(k+'_'+w)
   const r=await page.locator('.stage').boundingBox()
   if(r.x<-.6||r.y<-.6||r.x+r.width>w+1||r.y+r.height>h+1)issues.push([k,w,r])
  }
 }
 await page.emulateMedia({reducedMotion:'no-preference'})
 await page.keyboard.press('Escape')
 await page.keyboard.press('m')
 assert.ok((await page.locator('.vellum').innerText()).includes('Озеро'))
 await page.waitForFunction(()=>document.querySelector('.vellum')?.textContent.includes('Друза'),null,{timeout:3900})
 await click('[data-all]'); await go('bag')
 assert.ok((await page.locator('.window h2').innerText()).includes('Инвентарь'))
 await page.keyboard.press('Escape')
 assert.ok(await page.locator('.map-pin').isVisible())
 console.log('5 tabs, 3 portraits, equipment and cargo items, 8 ink combinations, auto sketch, exit, 5 sizes')
 if(issues.length){console.log(JSON.stringify(issues).slice(0,500));process.exitCode=1}
 else console.log('PASS')
 }finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,290));process.exitCode=1})

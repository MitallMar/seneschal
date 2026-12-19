const {chromium}=require(process.env.PW_CORE||'playwright-core')
const {pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const routes=[
 ['play ring seam self sign rest rent read olesh coal','4½','Олеш отводит'],
 ['play ridge mica help more splash rest plan guard sev stone','13','заклинили'],
 ['play ring seam help more light rest rent spark iva stone','4½','Ива находит'],
 ['play ridge seam self more chase rest plan guard ruta coal','0','Рута подставляет'],
 ['skip ring pull rest rent read sev coal','13','заклинили']
]
async function run(){
 const browser=await chromium.launch({executablePath:process.env.BROWSER_EXE,headless:true})
 try{
  for(const [width,height] of [[1366,768],[390,844]]){
   const ctx=await browser.newContext({viewport:{width,height},offline:true})
   const page=await ctx.newPage(),errors=[]
   page.on('pageerror',e=>errors.push(String(e)))
   await page.goto(pathToFileURL(process.argv[2]).href)
   const check=async()=>assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
   const text=()=>page.locator('article').innerText()
   const click=async id=>{await page.locator('[data-id="'+id+'"]').click({timeout:2000});await check()}
   let max=0
   for(const [line,share,final] of routes){
    for(const id of line.split(' ')){
      if(id==='rest'){
       assert((await text()).includes('Ваша доля — '+share+' '))
       await page.locator('summary').click()
       assert((await page.locator('details').innerText()).includes('Залог 80'))
      }
      await click(id)
      if(id==='rest'&&share==='0')assert.equal(await page.locator('[data-id="rent"]').count(),0)
      max=Math.max(max,await page.evaluate(()=>document.documentElement.scrollHeight))
    }
    assert((await text()).includes(final))
    await page.click('#prev')
    assert((await text()).includes('Кузнец'))
    await page.click('#reset')
    assert((await text()).includes('Два рывка'))
   }
   for(const id of 'play ring seam self more chase'.split(' '))await click(id)
   await page.click('#prev')
   await click('pull')
   assert((await text()).includes('Ваша доля — 13 '))
   assert.deepEqual(errors,[])
   assert(max<=height,'Вертикальная прокрутка основной сцены')
   console.log(width,height,'routes',routes.length,'retry ok, max height',max)
   await ctx.close()
  }
 }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})

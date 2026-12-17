const assert=require('node:assert/strict')
const {chromium}=require(process.env.PW_CORE||'playwright-core')
const {resolve,dirname,join}=require('node:path')
const {pathToFileURL}=require('node:url')
async function run(){
  const browser=await chromium.launch({executablePath:process.env.BROWSER_EXE,headless:true})
  const file=resolve(process.argv[2])
  try{
    const c=await browser.newContext({locale:'ru-RU',acceptDownloads:true,viewport:{width:1366,height:768}})
    await c.setOffline(true)
    const page=await c.newPage()
    const issues=[]
    c.on('request',req=>{if(!/^(file|blob|data):/.test(req.url()))issues.push(req.url())})
    page.on('pageerror',err=>issues.push(err.message))
    page.on('console',m=>{if(m.type()==='error')issues.push(m.text())})
    page.setDefaultTimeout(5000)
    await page.goto(pathToFileURL(file).href)
    assert.equal(await page.locator('details[open]').count(),0)
    for(const width of [1366,375,320]){
      await page.setViewportSize({width,height:812})
      for(const row of await page.locator('summary').all())await row.click()
      assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth),width)
      if(width!==320)for(const row of await page.locator('summary').all())await row.click()
    }
    await page.fill('#moment','Кирра · «Белый берег»')
    const down=page.waitForEvent('download')
    await page.click('#save')
    const data=await (await down).createReadStream(),pieces=[]
    for await(const part of data)pieces.push(part)
    assert.match(Buffer.concat(pieces).toString('utf8'),/Кирра · «Белый берег»/)
    await page.setViewportSize({width:1366,height:768})
    const start=c.waitForEvent('page')
    await page.click('a.action')
    const tab=await start
    await tab.waitForSelector('.front',{timeout:5000})
    assert.equal(tab.url(),pathToFileURL(join(dirname(file),'Устье.html')).href)
    assert.deepEqual(issues,[])
    console.log('Памятка · 1366, 375, 320, скрытые ответы, экспорт текста и переход в игру без сети.')
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})

const {chromium}=require(process.env.PW_CORE||'playwright-core')
const path=require('node:path'),{pathToFileURL}=require('node:url'),assert=require('node:assert/strict')
const root=process.argv[2]
;(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true})
 try{
 const page=await browser.newPage({viewport:{width:1360,height:940}})
 const errors=[]
 page.on('pageerror',err=>errors.push(err.message))
 await page.goto(pathToFileURL(path.resolve(root,'index.html')).href)
 const sizes=async()=>page.locator('.big').allTextContents()
 assert.deepEqual(await sizes(),['63 см','89 см'])
 await page.screenshot({path:path.join(root,'Adult.png'),fullPage:true})
 for(let i=0;i<5;i++)await page.locator('#n').press('ArrowRight')
 assert.deepEqual(await sizes(),['73 см','99 см'])
 await page.locator('#old').click()
 assert.deepEqual(await sizes(),['1,84 м','2,65 м'])
 for(let i=0;i<4;i++)await page.locator('#n').press('ArrowRight')
 assert.deepEqual(await sizes(),['2,23 м','3,05 м'])
 await page.locator('#f').press('ArrowLeft')
 assert.deepEqual(await sizes(),['2,21 м','3,03 м'])
 await page.locator('#reset').click()
 assert.deepEqual(await sizes(),['1,84 м','2,65 м'])
 await page.locator('#small').click()
 assert.deepEqual(await sizes(),['63 см','89 см'])
 for(let width of [1280,920,768,390]){
  await page.setViewportSize({width,height:855})
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1))
 }
 assert.deepEqual(errors,[]);console.log('SIZE OK')
 }finally{await browser.close()}
})().catch(err=>{console.error(err.message);process.exitCode=1})
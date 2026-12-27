const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const {chromium}=require(path.join(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'))
const {pathToFileURL}=require('node:url')
const dir='C:/Polyana/Dolya/Library'
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try{
  const p=await b.newPage({viewport:{width:1366,height:768},acceptDownloads:true})
  const errors=[]
  p.on('pageerror',e=>errors.push(e.message))
  await p.goto(pathToFileURL(path.resolve(dir,'index.html')).href)
  await p.click('a[href="gear/index.html"]',{timeout:5000})
  assert.equal(await p.locator('th').count(),3)
  const out=process.argv[2]
  await p.screenshot({path:out+'/list.png'})
  for(const [text,expected] of [['dt-0001','DT-0001'],['меч рукоять','DT-0001'],['меч гарда','DT-0007'],['бронза заклепка','DT-0004'],['щит лямка','DT-0011'],['обух','DT-0009']]){
   await p.fill('#q',text)
   assert((await p.locator('tbody').innerText()).includes(expected),text)
  }
  await p.fill('#q','')
  await p.click('#next')
  assert.equal(await p.locator('tbody tr').count(),160)
  await p.setViewportSize({width:390,height:850})
  assert(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
  const dl=p.waitForEvent('download',{timeout:5000})
  await p.click('a[download]')
  const got=await dl
  assert(fs.readFileSync(await got.path()).equals(fs.readFileSync(path.join(dir,'gear/parts.csv'))))
  assert.deepEqual(errors,[])
  console.log('GEAR_OK 6 queries, page link, CSV, 2 widths')
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

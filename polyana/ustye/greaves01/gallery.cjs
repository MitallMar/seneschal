const path = require('node:path')
const { pathToFileURL } = require('node:url')
const assert = require('node:assert/strict')
const {chromium} = require(process.env.PW_CORE || 'playwright-core')
;(async()=>{
 const app=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-gpu','--mute-audio','--disable-background-networking']})
 try {
  const page=await app.newPage({viewport:{width:1440,height:940}})
  const issues=[]
  page.on("pageerror",e=>issues.push(String(e)))
  page.on("requestfailed",r=>issues.push([r.url(),r.failure()?.errorText]))
  await page.goto(pathToFileURL(path.resolve(process.argv[2])).href)
  const linked=await page.evaluate(()=>{
    const urls=new Set()
    for(person=0;person<6;person++){
      for(mode=0;mode<9;mode++){
        for(source of (mode===7?[true,false]:[false])){
          for(shoes of [true,false]){
            for(variant=0;variant<variants[mode].length;variant++){
              draw()
              urls.add(q('photo').src)
            }
          }
        }
      }
    }
    person=0;mode=0;variant=0;shoes=true;source=false;draw()
    return [...urls]
  })
  assert.equal(linked.length,498)
  const batch=async urls=>page.evaluate(async arr=>Promise.all(arr.map(async s=>{
    const i=new Image();i.src=s;await i.decode()
    if(i.width!==1280 || i.height!==800)throw Error(s)
  })),urls)
  for(let i=0;i<linked.length;i+=12)await batch(linked.slice(i,i+12))
  for (const width of [1440,390]){
    await page.setViewportSize({width,height:920})
    await page.locator('#view button').first().click()
    await page.locator('#actor').selectOption('2')
    await page.locator('#view button').nth(7).click()
    await page.locator('#move button').nth(1).click()
    await page.locator('#sub button').nth(2).click()
    const before=await page.locator('#photo').getAttribute('src')
    await page.keyboard.press('Space')
    const after=await page.locator('#photo').getAttribute('src')
    assert.notEqual(before,after)
    await page.locator('#shoe button').nth(1).click()
    assert.equal(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth),true)
    await page.locator('#view button').nth(4).click()
    await page.locator('#sub button').nth(1).click()
    assert.match(await page.locator('#photo').getAttribute('src'),/earlier/)
    await page.locator('#view button').nth(9).click()
    await page.evaluate(()=>document.querySelector('video').play())
    await page.waitForFunction(()=>document.querySelector('video').currentTime>0)
    assert.ok(await page.evaluate(()=>document.querySelector('video').duration>19))
  }
  assert.deepEqual(issues,[])
  console.log("EQ14_GALLERY",linked.length,"images, two viewports, film, no failed requests")
 } finally {await app.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

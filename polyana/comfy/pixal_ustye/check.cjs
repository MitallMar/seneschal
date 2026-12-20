const {chromium} = require(process.argv[2])
const {pathToFileURL} = require('node:url')
const assert = require('node:assert/strict')
;(async () => {
  const browser = await chromium.launch({executablePath: process.argv[3], headless: true})
  try {
    const page = await browser.newPage({viewport:{width:1366,height:840}})
    const errors = []
    page.on('pageerror', e => errors.push(e.message))
    await page.goto(pathToFileURL(process.argv[4]).href)
    const items = page.locator('#items button')
    assert.equal(await items.count(), 6)
    let pages = 0
    for (let i=0;i<6;i++) {
      await items.nth(i).click()
      const buttons = page.locator('#views button')
      assert.equal(await buttons.count(), i===5 ? 2 : 10)
      for (let j=0;j<await buttons.count();j++) {
        await buttons.nth(j).click()
        const n = await page.locator('img').evaluateAll(async images=>{
          await Promise.all(images.map(im=>im.decode()))
          return images.filter(im=>im.naturalWidth>=700).length
        })
        assert.equal(n,i===5 || [0,2,3,4].includes(j) ? 3 : 2)
        pages++
      }
    }
    for(const width of [390,1366]){
      await page.setViewportSize({width,height:840})
      assert.ok(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
    }
    assert.deepEqual(errors,[])
    console.log("OK",pages,"views")
  } finally { await browser.close() }
})().catch(err=>{console.error(err);process.exitCode=1})

// Optional, for the full Shift26 --studio --challenge run. No network.
const {chromium} = require(process.env.PW_CORE || 'playwright-core')
const assert = require('node:assert/strict')
const path = require('node:path')
const {pathToFileURL,fileURLToPath} = require('node:url')
const fs = require('node:fs')
const root = path.resolve(process.argv[2])
;(async () => {
  const b = await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
    args:['--disable-gpu','--mute-audio','--disable-background-networking']})
  try {
    const p = await b.newPage({viewport:{width:1440,height:940},locale:'ru-RU',offline:true})
    const errors = []
    p.on('pageerror', e => errors.push(e.message))
    await p.goto(pathToFileURL(path.join(root,'index.html')).href)
    assert.equal(await p.locator('#cards article').count(),3)
    assert.match(await p.locator('#technical').innerText(),/12,36 мм/)
    if (process.argv.includes('--preview'))
      await p.screenshot({path:path.join(root,'preview.png')})
    await p.locator('select').first().selectOption('F02')
    for (const id of ['#span button:nth-child(3)', '#angle button:nth-child(2)',
      '#light button:nth-child(3)', '#phase button:nth-child(3)']) await p.locator(id).click()
    assert.equal(await p.locator('#duo img').first().getAttribute('src'),'frames/F02_ink_32_90_2.png')
    await p.locator('#blind').click()
    assert.equal(await p.locator('#technical').isVisible(),false)
    assert.doesNotMatch(await p.locator('body').innerText(),/Осыпник|Перевозчик|Скребок/)
    const hidden = await p.locator('#duo img').evaluateAll(imgs=>imgs.map(i=>i.src))
    await p.locator('#blind').click()
    assert.deepEqual(await p.locator('#duo img').evaluateAll(imgs=>imgs.map(i=>i.src)), hidden)
    assert.equal(await p.locator('#technical').isVisible(),true)
    const paths = await p.locator('a').evaluateAll(links=>links.map(a=>a.href))
    for (const url of paths){
      const f=fileURLToPath(url)
      assert.ok(!path.relative(root,f).startsWith('..') && fs.statSync(f).isFile(), f)
    }
    const count = await p.evaluate(async()=>{
      const files = Object.keys(data.frames)
      for (let k=0;k<files.length;k+=8) await Promise.all(files.slice(k,k+8).map(async file=>{
        const i = new Image()
        i.src='frames/'+file
        await i.decode()
        if (i.naturalWidth!==640 || i.naturalHeight!==360) throw Error(file)
      }))
      return files.length
    })
    assert.equal(count,331)
    await p.locator('details').evaluateAll(nodes=>nodes.forEach(n=>n.open=true))
    for(const width of [1440,1024,760,390,340]){
      await p.setViewportSize({width,height:900})
      assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width)
    }
    assert.deepEqual(errors,[])
    console.log(JSON.stringify({frames:count,links:paths.length,layouts:5,blind:true,errors}))
  } finally {await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

const {chromium}=require(process.env.PW_CORE||'playwright-core')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage(),errors=[]
  p.setDefaultTimeout(15000)
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!r.url().startsWith('file:')) errors.push(r.url())})
  await p.goto(pathToFileURL(process.argv[2]).href)
  const count=await p.evaluate(async()=>{
    let n=0
    const model=document.querySelector('#model')
    for(let i=0;i<model.options.length;i++){
      model.selectedIndex=i;model.dispatchEvent(new Event('change'))
      for(let b of document.querySelectorAll('#modes button')){
        b.click()
        for(let x of [0,5,16,24,32]){
          let frame=document.querySelector('#frame')
          frame.value=x;frame.dispatchEvent(new Event('input'))
          for(let img of document.querySelectorAll('.grid img')){
            await img.decode();if(img.naturalWidth!==832||img.naturalHeight!==288)throw Error('wrong size')
            n++
          }
        }
      }
    }
    return n
  })
  assert(count>=60)
  assert.equal(await p.locator('#family tr').count(),3)
  await p.locator('summary').click()
  assert(await p.locator('#breeds').evaluate(async img=>{await img.decode();return img.naturalWidth===1344}))
  await p.locator('#peak').click()
  await p.locator('#toggle').click()
  await p.waitForFunction(()=>Number(document.querySelector('#frame').value)>16)
  await p.locator('#toggle').click()
  await p.locator('#peak').click()
  await p.locator('#next').click()
  assert.equal(await p.locator('#frame').inputValue(),'17')
  assert.equal(await p.locator('#yield').textContent(),'400')
  await p.locator('#accepted').fill('0')
  assert.equal(await p.locator('#months').textContent(),'—')
  await p.locator('#accepted').fill('50')
  assert.equal(await p.locator('#yield').textContent(),'600')
  assert(!/NaN|undefined|Infinity/.test(await p.locator('body').innerText()))
  for(const a of await p.locator('a').all())assert(fs.existsSync(path.resolve(path.dirname(process.argv[2]),await a.getAttribute('href'))))
  for(const width of [390,768,1280,1920]){
    await p.setViewportSize({width,height:900})
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),String(width))
  }
  assert.deepEqual(errors,[])
  console.log('VIEW PASS',count,'images, playback, links, 4 widths, cost scenarios')
 } finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

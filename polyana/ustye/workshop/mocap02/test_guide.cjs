const {chromium}=require(process.env.PW_CORE||'playwright-core')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs'),path=require('node:path')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage(),errors=[]
  p.setDefaultTimeout(10000)
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!r.url().startsWith('file:')) errors.push(r.url())})
  await p.goto(pathToFileURL(process.argv[2]).href)
  const n=await p.evaluate(()=>{
    let count=0
    const cases=document.querySelector('#mode'),clips=document.querySelector('#clip')
    for(let i=0;i<cases.options.length;i++){
      cases.selectedIndex=i;cases.dispatchEvent(new Event('change'))
      for(let j=0;j<clips.options.length;j++){
        clips.selectedIndex=j;clips.dispatchEvent(new Event('change'))
        const rows=document.querySelectorAll('#stats tr')
        if(rows.length!==(i<4?11:9)||[...rows].some(row=>row.cells.length!==10||/NaN|undefined/.test(row.innerText))) throw Error('table')
        count++
      }
    }
    return count
  })
  assert.equal(n,48)
  for(const item of await p.locator('nav button').all()){
    await item.click()
    assert.equal(await item.getAttribute('aria-pressed'),'true')
    assert.ok(await p.locator('img').evaluate(async img=>{await img.decode();return img.naturalWidth===1920}))
  }
  for(const a of await p.locator('a').all()){
    assert.ok(fs.existsSync(path.resolve(path.dirname(process.argv[2]),await a.getAttribute('href'))))
  }
  await p.evaluate(async()=>{let v=document.querySelector("video");v.muted=true;await v.play()})
  await p.waitForFunction(()=>document.querySelector("video").currentTime>.25)
  await p.evaluate(()=>document.querySelector("video").pause())
  for(const width of [390,768,1280,1920]){
    await p.setViewportSize({width,height:900})
    assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),String(width))
  }
  assert.deepEqual(errors,[])
  console.log('GUIDE PASS 48 tables, 6 views, 4 widths, local links and playback')
 } finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

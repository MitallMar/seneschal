const {chromium}=require(process.env.PW_CORE||'playwright-core')
const assert=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
const fs=require('node:fs')
const path=require('node:path')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage(),errors=[]
  p.setDefaultTimeout(5000)
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!r.url().startsWith('file:')) errors.push(r.url())})
  await p.goto(pathToFileURL(process.argv[2]).href)
  assert.equal(await p.locator('#stats tr').count(),7)
  const n=await p.evaluate(()=>{
    let count=0
    const cases=document.querySelector('#conditions'),clips=document.querySelector('#clips')
    for(let i=0;i<cases.options.length;i++){
      cases.selectedIndex=i;cases.dispatchEvent(new Event('change'))
      for(let j=0;j<clips.options.length;j++){
        clips.selectedIndex=j;clips.dispatchEvent(new Event('change'))
        if(!clips.value||clips.selectedOptions[0].text.includes('undefined')) throw Error('clip')
        const rows=document.querySelectorAll('#stats tr')
        if(rows.length!==7||[...rows].some(row=>row.cells.length!==9||/NaN|undefined/.test(row.innerText))) throw Error('table')
        count++
      }
    }
    return count
  })
  assert.equal(n,137)
  for(const item of await p.locator('nav button').all()){
    await item.click()
    assert.equal(await item.getAttribute('aria-pressed'),'true')
    assert.ok(await p.locator('img').evaluate(async img=>{await img.decode();return img.naturalWidth>1000}))
  }
  for(const a of await p.locator('#links a').all()){
    assert.ok(fs.existsSync(path.resolve(path.dirname(process.argv[2]),await a.getAttribute('href'))))
  }
  for(const width of [375,768,1280,1920]){
    await p.setViewportSize({width,height:900})
    assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  }
  assert.deepEqual(errors,[])
  console.log('GUIDE_OK 137 tables, 7 images, 4 layouts')
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

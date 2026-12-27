const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const {chromium}=require(path.join(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'))
const {pathToFileURL,fileURLToPath}=require('node:url')
const [dir,out]=process.argv.slice(2)
;(async()=>{
 fs.mkdirSync(out)
 const browser=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 try{
  const p=await browser.newPage({viewport:{width:1440,height:940},acceptDownloads:true})
  const bad=[]
  p.on('pageerror',e=>bad.push(e.message))
  const interrupted=[],downloaded=new Set()
  p.on('requestfailed',r=>interrupted.push([r.url(),r.failure()?.errorText]))
  await p.goto(pathToFileURL(path.resolve(dir,'index.html')).href)
  const ready=async()=>p.waitForSelector('#window[data-ready=yes]',{timeout:8000})
  const click=async selector=>{await p.click(selector,{timeout:3500});await ready()}
  const pick=async (slot,key)=>{await p.selectOption('#choose-'+slot,key);await ready()}
  async function check(){
    const links=await p.evaluate(()=>{
      if(document.body.scrollWidth>innerWidth||document.querySelector('#note').textContent)throw Error('layout or script')
      const canvas=document.querySelector('canvas'),gl=canvas.getContext('webgl2')
      const pixels=new Uint8Array(4*canvas.width*canvas.height)
      gl.readPixels(0,0,canvas.width,canvas.height,gl.RGBA,gl.UNSIGNED_BYTE,pixels)
      let count=0
      for(let j=3;j<pixels.length;j+=4)if(pixels[j]>0)count++
      if(count<30)throw Error('empty preview')
      return [...document.querySelectorAll('a')].map(a=>a.href)
    })
    links.forEach(k=>assert(fs.existsSync(fileURLToPath(k)),k))
  }
  async function download(selector,file){
    const waiting=p.waitForEvent('download',{timeout:6000})
    await p.click(selector)
    const result=await waiting
    const dest=path.join(out,file)
    await result.saveAs(dest)
    assert.equal(await result.failure(),null)
    if(result.url().startsWith('file:')){
      assert(fs.readFileSync(dest).equals(fs.readFileSync(fileURLToPath(result.url()))))
      downloaded.add(result.url())
    }
  }
  await ready();await check()
  await p.screenshot({path:path.join(out,'main.png'),fullPage:true})
  for(const key of ['omut','nevod','light','sample','pleten']){
    await click('button[data-key='+key+']')
    for(let i=0;i<2;i++){
      await click('#lod')
      for(let k of ['front','side','rear','apart','reset'])await click('#'+k)
      await check()
      for(const s of ['board','face','rim','ties','heart','hold']){
        await click('#eye-'+s)
        await check()
        await click('#eye-'+s)
      }
    }
  }
  await pick('heart','lozenge@1')
  await pick('face','staves@1')
  await pick('hold','arm-twin@1')
  await click('#apart')
  await p.screenshot({path:path.join(out,'explode.png'),fullPage:true})
  await download('#source','kit.zip')
  await download('#pieces a:first-child','leaf.zip')
  await download('#recipe','cross.json')
  await download('#export','cross.glb')
  await click('#eye-heart')
  await click('#lod')
  await download('#export','cross_lod.glb')
  await p.setViewportSize({width:390,height:844})
  await click('#reset');await check()
  await p.screenshot({path:path.join(out,'small.png'),fullPage:true})
  await click('#undo')
  assert.equal(await p.locator('#choose-heart').inputValue(),'rose@1')
  for(const [url,code] of interrupted){
    if(code!=='net::ERR_ABORTED'||!downloaded.has(url))bad.push([url,code])
  }
  assert.deepEqual(bad,[])
  console.log('SHELF_OK 5 presets, 2 levels, 60 isolated views, 5 downloads')
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

const {chromium}=require(process.env.PW_CORE||'playwright-core')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const assert=require('node:assert/strict')
const root=path.resolve(process.argv[2]),output=path.resolve(process.argv[3])
fs.mkdirSync(output,{recursive:true})
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--mute-audio','--disable-background-networking','--enable-unsafe-swiftshader']})
 try{
  const log=[],p=await b.newPage({viewport:{width:1440,height:940}})
  p.setDefaultTimeout(7500)
  p.on('pageerror',err=>log.push(err.message))
  p.on('console',m=>{if(m.type()==='error')log.push(m.text())})
  await p.route(/^https?:/,route=>{log.push('Network access');return route.abort()})
  await p.goto(pathToFileURL(path.join(root,'index.html')).href)
  await p.evaluate(()=>window.ready)
  const capture=async name=>{
   await p.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
   await p.screenshot({path:path.join(output,name+'.jpg'),quality:94,fullPage:true})
  }
  await capture('home')
  assert.deepEqual(log,[])
  const click=sel=>p.locator(sel).click()
  const state=()=>p.evaluate(()=>({idx,playing,mode,az,el,rate,zoom,label:actor.label,
     cm:[...scene.cm.slice(idx*3,idx*3+3)],frames:d.frames,gl:scene.gl.getError(),field:view.width}))
  let init=await state()
  assert(init.playing && init.gl===0)
  await p.waitForFunction(i=>idx!==i,init.idx)
  await p.keyboard.press('Space')
  assert(!(await state()).playing)
  const forms=await p.locator('#forms button').count()
  let tests=0
  for(let f=0;f<forms;f++){
   await p.locator('#forms button').nth(f).click()
   await p.waitForFunction(f=>!locked&&actor===catalog[f],f)
   const actions=await p.evaluate(()=>actor.takes.length)
   for(let j=0;j<actions;j++){
    if(j){
     await p.locator('#motionPick select').selectOption(String(j))
     await p.waitForFunction(j=>!locked&&current===j,j)
    }
    await click('#home')
    assert.equal((await state()).idx,0)
    await click('#next');await click('#less')
    assert.equal((await state()).idx,3)
    await p.keyboard.press('Shift+ArrowRight')
    assert.equal((await state()).idx,4)
    await p.locator('#frame').fill('12.25')
    await p.keyboard.press('Enter')
    assert.equal((await state()).idx,49)
    await click('#rates button[data-rate=".5"]')
    assert.equal((await state()).rate,.5)
    let id='f'+f+'a'+j
    let peaks=await p.locator('#peaks button').count()
    for(let i=0;i<peaks;i++){
      await p.locator('#peaks button').nth(i).click()
      let s=await state()
      assert(!s.playing && s.idx>=0 && s.idx<s.frames && !s.gl)
      if(i<=2)await capture(id+'check'+i)
    }
    await click('#peaks button:first-child')
    let pose=await state()
    await click('#mass')
    for(let layer of ['bones','solid','combined','model']){
     await click('#layers button[data-layer="'+layer+'"]')
     let s=await state()
     assert.equal(s.mode,layer);assert.equal(s.idx,pose.idx);assert.deepEqual(s.cm,pose.cm)
     await capture(id+layer)
    }
    await click('#mass')
    let r=await p.locator('#field').boundingBox()
    await p.mouse.move(r.x+150,r.y+125);await p.mouse.down();await p.mouse.move(r.x+200,r.y+140);await p.mouse.up()
    assert.notEqual((await state()).az,28)
    await p.mouse.wheel(0,-100)
    await p.waitForFunction(()=>zoom>1)
    await click('#reset')
    for(let i=0;i<6;i++)await p.locator('#angles button').nth(i).click()
    await click('#reset');await p.keyboard.press('End')
    let last=await state()
    assert.equal(last.idx,last.frames-1)
    for(let width of ['16','32','0']){
     await p.locator('#scale').selectOption(width)
     await capture(id+'width'+width)
    }
    await click('#enlarge')
    await p.keyboard.press('Escape')
    await click('#loop')
    await click('#prev')
    await click('#play')
    await p.waitForFunction(()=>!playing && idx===d.frames-1)
    await click('#loop')
    await p.evaluate(()=>{for(let i=0;i<d.frames;i++)if(!Number.isFinite(scene.cm[3*i]+d.ground[i]+d.bank[i][0]+d.bank[i][1]))throw Error('sample '+i)})
    assert.equal((await state()).gl,0)
    tests++
   }
  }
  for(let width of [1920,1280,1024,760,390,320]){
   await p.setViewportSize({width,height:width>1400?1080:800})
   await capture('layout'+width)
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth+1),'width '+width)
  }
  assert.deepEqual(log,[])
  console.log('VIEWER_OK',forms,tests)
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

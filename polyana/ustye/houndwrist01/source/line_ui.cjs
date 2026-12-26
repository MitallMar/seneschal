const {chromium}=require(process.env.PW_CORE||'playwright-core')
const check=require('node:assert/strict')
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url')
const root=path.dirname(__dirname)
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader']})
 try{
  const p=await b.newPage({viewport:{width:1366,height:840}}),errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!r.url().startsWith('file:'))errors.push(r.url())})
  p.setDefaultTimeout(4500)
  await p.goto(pathToFileURL(path.join(root,'line.html')).href)
  const click=id=>p.locator('#'+id).click()
  const select=(id,v)=>p.locator('#'+id).selectOption(v)
  const read=()=>p.evaluate(()=>({...state,space:gl.getError(),first:pose(state,'control'),second:pose(state,state.mode)}))
  const initial=await read()
  check.equal(initial.time,89);check.equal(initial.space,0)
  check.equal(Math.round(initial.first.wrist),34);check.equal(Math.round(initial.second.wrist),12)
  await click('shot');check.ok((await read()).shot)
  await click('full');await click('bones');await click('solid')
  let u=await read();check.ok(!u.solid&&u.bones&&u.full)
  await click('reset')
  const box=await p.locator('#scene').boundingBox()
  await p.mouse.move(box.x+181,box.y+94);await p.mouse.down()
  await p.mouse.move(box.x+103,box.y+133);await p.mouse.up()
  u=await read();check.ok(u.yaw>30&&u.pitch>10)
  await p.mouse.wheel(0,-95);await p.waitForFunction(()=>state.zoom>1)
  await click('front');check.equal((await read()).yaw,90)
  await click('profile');check.equal((await read()).yaw,0)
  await click('play');await p.waitForFunction(()=>state.time!==89);await click('play')
  await click('orbit');await p.waitForFunction(()=>state.yaw>0);await click('orbit')
  await click('takeoff');check.equal((await read()).time,52)
  await click('touch');check.equal((await read()).time,132)
  await click('next');u=await read();check.ok(u.first.contact)
  check.deepEqual(u.first.p,u.second.p)
  await click('back');await click('apex');check.equal((await read()).time,92)
  await p.keyboard.press('Shift+ArrowLeft');check.equal((await read()).time,91)
  await click('curve');check.equal((await read()).time,90)
  await click('reset')
  let tests=0
  for(const name of await p.locator('#clip option').evaluateAll(nodes=>nodes.map(n=>n.value))){
   await select('clip',name)
   for(const side of ['L','R']){
    await select('side',side);await click('apex')
    for(const level of ['6','12','20']){
     await click('a'+level)
     for(const old of ['raw','old','20','12','6']){
      await select('old',old)
      const r=await read()
      check.equal(r.space,0)
      check.ok(Math.abs(r.second.wrist-Number(level))<1)
      for(const i of [0,3,4])check.deepEqual(r.first.p[i],r.second.p[i])
      if(level===old)check.deepEqual(r.first,r.second)
      tests++
     }
    }
   }
  }
  await click('reset')
  const before=await p.locator('#scene').screenshot()
  await click('soft')
  check.deepEqual((await read()).second,initial.second)
  const after=await p.locator('#scene').screenshot()
  check.notDeepEqual(before,after)
  const sizes=[390,768,1024,1366,1920]
  for(const w of sizes){
   await p.setViewportSize({width:w,height:820})
   check.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
  }
  check.deepEqual(errors,[])
  const result={version:b.version(),sizes,tests,errors}
  fs.writeFileSync(path.join(root,'review','line_ui.json'),JSON.stringify(result,null,2))
  console.log(result)
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

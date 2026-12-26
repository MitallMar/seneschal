const {chromium}=require(process.env.PW_CORE||'playwright-core')
const check=require('node:assert/strict')
const {pathToFileURL}=require('node:url')
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,args:['--disable-background-networking','--mute-audio']})
 try{
  const p=await b.newPage(),errors=[]
  p.on('pageerror',e=>errors.push(String(e)))
  p.on('request',r=>{if(!/^(file|data):/.test(r.url()))errors.push(r.url())})
  p.setDefaultTimeout(5000)
  await p.goto(pathToFileURL(process.argv[2]).href)
  const sizes=[360,540,820,1024,1440]
  for(const w of sizes){
   await p.setViewportSize({width:w,height:820})
   check.ok(await p.evaluate(()=>document.body.scrollWidth<=innerWidth))
  }
  const pos=()=>p.evaluate(()=>Object.fromEntries([...('SEWPT')].map(id=>{
    const n=document.getElementById(id)
    return [id,[Number(n.getAttribute('cx')),Number(n.getAttribute('cy'))]]
  })))
  const fixed=await pos()
  const dist=(x,y)=>Math.hypot(x[0]-y[0],x[1]-y[1])
  for(let n=0;n<=90;n++){
    await p.locator('#bend').fill(String(n))
    const pt=await pos()
    for(const id of 'SPT')check.deepEqual(pt[id],fixed[id])
    for(const [a,b,size] of [['S','E',322.6453161],['E','W',344.8245931],['W','P',109.767937]])check.ok(Math.abs(dist(pt[a],pt[b])/.57-size)<1e-6)
    const b=dist(pt.E,pt.W),c=dist(pt.W,pt.P),d=dist(pt.E,pt.P)
    const bend=Math.acos(Math.min(1,Math.max(-1,(d*d-b*b-c*c)/(2*b*c))))*180/Math.PI
    check.ok(Math.abs(n-bend)<1e-4)
  }
  for(const n of [79,34,12]){await p.click('[data-a="'+n+'"]');check.equal(await p.inputValue('#bend'),String(n))}
  const media=new Set()
  for(let i=0;i<4;i++){
   await p.locator('#tests button').nth(i).click()
   await p.waitForFunction(()=>document.querySelector('#proof').naturalWidth===1600)
   media.add(await p.locator('#meta').innerText())
  }
  check.equal(media.size,4)
  check.deepEqual(errors,[])
  console.log('PASS',sizes,'91 bends, 3 presets, 4 views, no network',b.version())
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

// Optional offline tests. Set PW_CORE and CHR_BIN to local tools.
const {chromium}=require(process.env.PW_CORE || "playwright-core")
const fs=require("node:fs"),path=require("node:path"),assert=require("node:assert/strict")
const {pathToFileURL}=require("node:url")
const root=path.resolve(process.argv[2])
const capture=process.argv.includes("--proof")
const read=file=>JSON.parse(fs.readFileSync(path.join(root,file),"utf8"))
;(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:["--disable-gpu","--mute-audio","--disable-background-networking"]})
 try{
  const log=[],p=await b.newPage({viewport:{width:1440,height:1090}})
  p.on("pageerror",err=>log.push(err.message))
  p.on("console",m=>{if(m.type()==="error")log.push(m.text())})
  await p.route(/^https?:/,route=>{log.push("Network access");return route.abort()})
  await p.goto(pathToFileURL(path.join(root,"index.html")).href)
  const proof=async name=>{
   if(capture){
    await p.evaluate(()=>scrollTo(0,0))
    await p.screenshot({path:path.join(root,name+".png")})
   }
  }
  assert.equal(await p.textContent("#bounds"),"5,6–12,0°")
  assert.equal(await p.locator("#jointList tr").count(),32)
  await proof("reach")
  await p.click("#wrong")
  assert.match(await p.textContent("#verdict"),/3,6 мм/)
  await p.click("#short")
  assert.match(await p.textContent("#verdict"),/24,8 мм/)
  await p.click("#undo")
  assert.equal(await p.textContent("#bounds"),"5,6–12,0°")
  await p.click("#case2")
  assert.match(await p.textContent("#caseNote"),/49 из 137/)
  assert.match(await p.textContent("#atlas summary"),/v11 · таблица основной версии/)
  assert.match(await p.textContent("#caseNote"),/есть пересечение/)
  await p.click("#case2")
  assert.match(await p.textContent("#caseNote"),/ 0 из 137/)
  await p.click("#case5")
  assert.equal(await p.locator("#rankList tr").count(),32)
  assert.equal(await p.textContent("#fullRank"),"45")
  assert.match(await p.textContent("#activeList"),/Бедро/)
  assert.match(await p.locator("#who option:checked").textContent(),/v10/)
  await proof("dependency")
  await p.selectOption("#algorithm","own_leg")
  assert.doesNotMatch(await p.textContent("#activeList"),/Бедро/)
  assert.equal(await p.locator("#driver option").count(),51)
  await p.selectOption("#sample","0")
  assert.equal(await p.textContent("#contactRank"),"39")
  assert.equal(await p.textContent("#fullRank"),"27")
  await p.click("#case4")
  await proof("transfer")
  assert.match(await p.textContent("#grade"),/удерживается/)
  await p.selectOption("#how","plain")
  assert.match(await p.textContent("#grade"),/выходит/)
  await p.click("#case0")
  await p.click("#go")
  await p.waitForFunction(()=>Number(document.getElementById("progress").value)>18)
  await p.click("#go")
  const old=Number(await p.inputValue("#progress"))
  await p.click("#next")
  assert.equal(Number(await p.inputValue("#progress")),old+1)
  const totals=await p.evaluate(()=>{
   const stats={clips:0,poses:0,legs:0,transfer:0,drivers:0,span:0,maxError:0,bad:0}
   const check=(q,t)=>{if(!q)throw Error(t)}
   $("skin").checked=false
   for(const [k,b] of Object.entries(DB.bodies)){
    for(const [id,d] of Object.entries(b.clips)){
     change("law",k,id,1,0)
     check(scene.n===d.n && flags.length===d.n,"pose grid "+id)
     check(scene.p.length===d.n*96 && scene.rot.length===d.n*128,"tracks "+id)
     stats.clips++
     stats.poses+=d.n
     for(let j=0;j<4;j++){
      leg=j
      for(tick=0;tick<d.n;tick++){
       const {D,a,b,c,a0,b0}=dimensions()
       const e=error(D,a,b,c,a0,b0)
       check(Number.isFinite(e),"bad pose "+id)
       if(e>.01)stats.bad++
       stats.maxError=Math.max(e,stats.maxError);stats.legs++
      }
     }
     tick=d.n-1;seek(tick);check(!$("verdict").classList.contains("bad"),"verdict "+id)
     if(!d.pred) continue
     for(let j=0;j<4;j++){
      for(const [name,res] of Object.entries(d.pred[j])){
       check(unpack(res.points).length===d.n*15,"prediction count")
       if(name==="held")check(res.metrics.drift_mm<5&&res.metrics.height_mm<5,"slip")
      }
      stats.transfer++
     }
    }
   }
   for(const r of DB.links)for(const d of Object.values(DB.drivers).flat()){
    check(r.affected[d].every(n=>idx(n)>=0),"unknown driver")
    stats.drivers++
   }
   change("body","Hound","run",1,80)
   for(selection=0;selection<B.length;selection++){
    chartBone();check(!/NaN|undefined/.test($("exc").textContent),"non-finite span");stats.span++
   }
   selection=2
   $("skin").checked=true;change("law","Hound","stop",1,16)
   return stats
  })
  assert.equal(totals.clips,93);assert.equal(totals.poses,22925)
  assert.equal(totals.legs,91700);assert.equal(totals.bad,0);assert.equal(totals.transfer,36)
  assert.equal(totals.drivers,714)
  for(const w of [320,390,760,1024,1440]){
   await p.setViewportSize({width:w,height:900})
   for(const id of ["law","body","links","test"]){
    await p.click("#"+id)
    const result=await p.evaluate(()=>({overflow:document.documentElement.scrollWidth-innerWidth,
       img:document.getElementById("pose").width,bad:/NaN|undefined|Infinity/.test(document.body.innerText)}))
    assert.ok(result.overflow<=1&&result.img>100&&!result.bad,JSON.stringify({w,id,result}))
   }
  }
  await p.click("#law")
  for(const k of ["Hound","Matron","Flanker"]){
   await p.selectOption("#who",k)
   for(const c of ["run","walk","trot","fall"]){
    await p.selectOption("#clip",c)
    await p.evaluate(()=>seek(Math.floor(scene.n/2)))
    assert.ok(await p.evaluate(()=>depth.filter(Number.isFinite).length>8000))
   }
  }
  const sources=await p.locator("footer a").evaluateAll(v=>v.map(a=>a.getAttribute("href")))
  for(const file of sources)assert.ok(fs.statSync(path.join(root,file)).size>500)
  assert.equal(read("study.json").checks.Hound.samples,6725)
  assert.deepEqual(log,[])
  console.log("PASS",JSON.stringify(totals),"widths 320 390 760 1024 1440","offline")
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

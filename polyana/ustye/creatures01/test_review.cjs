// Optional offline UI test. Local user-supplied executable and playwright-core.
const {chromium}=require(process.env.PW_CORE || "playwright-core")
const path=require("node:path")
const fs=require("node:fs")
const {pathToFileURL,fileURLToPath}=require("node:url")
const assert=require("node:assert/strict")
const root=path.resolve(process.argv[2])
const output=path.resolve(process.argv[3])
;(async()=>{
 fs.mkdirSync(output)
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true,
   args:["--disable-gpu","--mute-audio","--disable-background-networking"]})
 try{
  const page=await browser.newPage({viewport:{width:1440,height:940},offline:true,locale:"ru-RU"})
  const issues=[]
  let images=0, movies=0, links=0
  page.on("pageerror",err=>issues.push(err.message))
  page.on("request",r=>{if(!r.url().startsWith("file:"))issues.push("nonlocal")})
  page.setDefaultTimeout(7500)
  await page.goto(pathToFileURL(path.join(root,"index.html")).href)
  assert.equal(await page.locator("nav button").count(),5)
  await page.screenshot({path:path.join(output,"desk.png")})
  for(let n=0;n<5;n++){
   await page.locator("nav button").nth(n).click()
   assert.equal(await page.locator("nav button[aria-pressed=true]").count(),1)
   const addresses=await page.locator("#files a").evaluateAll(xs=>xs.map(a=>a.href))
   for(const a of addresses){
    const p=fileURLToPath(a)
    assert(p.startsWith(root+path.sep) && fs.statSync(p).size>0)
    links++
   }
   for(const b of await page.locator("#choices button").all()){
    await b.click()
    const elements=await page.locator("#screen img").all()
    for(const node of elements){
     await node.evaluate(i=>i.decode())
     assert.equal(await node.evaluate(i=>i.naturalWidth),1280)
     images++
    }
    if(await page.locator("input").count()){
     await page.locator("input").focus()
     await page.keyboard.press("ArrowRight")
     assert.equal(await page.locator("#screen").evaluate(s=>s.style.getPropertyValue("--cut")),"51%")
     if(n===4)await page.screenshot({path:path.join(output,"compare.png")})
    }
    if(await page.locator("video").count()){
     await page.waitForFunction(()=>document.querySelector("video")?.readyState>=1)
     await page.locator("#chapters button").last().click()
     await page.waitForFunction(()=>{const v=document.querySelector("video");return !v.paused && v.currentTime>1 && !v.seeking})
     await page.locator("video").evaluate(v=>v.pause())
     movies++
    }
   }
  }
  await page.setViewportSize({width:390,height:844})
  await page.locator("nav button").nth(1).click()
  assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth))
  await page.screenshot({path:path.join(output,"mobile.png"),fullPage:true})
  assert.deepEqual(issues,[])
  assert(movies===5 && images>=40 && links>=15)
  console.log("REVIEW_OK",{movies,images,links})
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1})

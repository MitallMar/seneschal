// node check.cjs <fragment> [playwright-core] [evidence dir] [browser path]
const fs=require("node:fs"), path=require("node:path"), assert=require("node:assert/strict")
const [file,driver="playwright-core",dir,exe]=process.argv.slice(2)
const {chromium}=require(driver)
async function run(){
  const browser=await chromium.launch(exe?{executablePath:exe}:{channel:"chrome"})
  const issues=[]
  try{
    const page=await browser.newPage({locale:"ru-RU"})
    page.on("pageerror",err=>issues.push(err.message))
    const source=fs.readFileSync(file,"utf8")
    const base=require("node:url").pathToFileURL(path.resolve(file))
    const $=s=>page.locator("#d-shore "+s)
    const click=key=>$('[data-go="'+key+'"]:visible').first().click({timeout:2500})
    const read=s=>$(s).innerText()
    const snap=async label=>{
      const protruding=await page.evaluate(()=>{
        const root=document.querySelector("#d-shore")
        const box=root.getBoundingClientRect()
        return [root,...root.querySelectorAll("*")].filter(e=>{
          const b=e.getBoundingClientRect()
          return b.width&&(b.right>box.right+1||b.left<box.left-1||e.scrollWidth>e.clientWidth+2&&e.clientWidth>0)
        }).map(e=>e.tagName+"."+e.className)
      })
      if(protruding.length)issues.push([label,protruding])
      if(dir&&/^(1024|320|736)-/.test(label))await page.locator("#d-shore").screenshot({path:path.join(dir,label+".png")})
    }
    for(const w of [1024,736,630,550,480,375,320]){
      await page.setViewportSize({width:w,height:1100})
      await page.goto(base.href)
      await page.setContent('<!doctype html><meta charset="utf-8"><style>body{margin:0}</style>'+source)
      await page.evaluate(async()=>{
        const c=getComputedStyle(document.getElementById("d-shore"))
        for(const v of ["--kit","--road","--ready"]){
          const img=new Image()
          img.src=c.getPropertyValue(v).trim().slice(5,-2)
          await img.decode()
        }
      })
      await snap(w+"-road")
      await click("site");await snap(w+"-find")
      assert.match(await read(".find"),/Добыть 4 шт. · 2,24 кг/)
      await click("mine");await snap(w+"-bag")
      assert.match(await read(".details"),/Отборные кристаллы/)
      assert.match(await read(".details"),/2,24 кг · 1 л/)
      const loaded=await read(".load")
      for(const row of ["0-10","1-5","2-8"]){
        await click(row)
        assert.equal(await read(".load"),loaded)
      }
      assert.match(await read(".notice"),/носильщики/)
      await click("back");await click("drop");await snap(w+"-ready")
      await click("site")
      assert.match(await read(".find"),/Кирка в рюкзаке/)
      assert.equal(await $(".find [data-go=mine]").count(),0)
      await click("bag");await click("gem-0")
      assert.match(await read(".details"),/НА ЗЕМЛЕ/i)
      assert.match(await read(".load"),/1,44 \/ 54 кг/)
      await click("0-10");assert.match(await read(".notice"),/Доступно/)
      await click("back");await click("drop");await click("bag")
      assert.equal(await read(".load"),loaded)
      await click("back");await click("a1");await click("site");await click("mine")
      assert.match(await read(".details"),/Чистые кристаллы/)
      assert.match(await read(".details"),/1,12 кг · 0,5 л/)
      await snap(w+"-split")
      await click("gem-0");assert.match(await read(".details"),/Отборные/)
      await click("back");assert.ok(await $(".spot").isDisabled())
      console.log(w,loaded.replaceAll("\n"," "),"OK")
    }
    assert.deepEqual(issues,[])
  }finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})

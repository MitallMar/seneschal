// Check the local art gallery. Launch: node gallery_test.cjs <playwright-core> <Tripo03> [preview directory].
const {chromium}=require(process.argv[2])
const {pathToFileURL,fileURLToPath}=require("node:url")
const path=require("node:path")
const fs=require("node:fs")
const assert=require("node:assert/strict")
const root=path.resolve(process.argv[3])
const capture=process.argv[4]
;(async()=>{
 const b=await chromium.launch({channel:'chrome'})
 try{
  const p=await b.newPage({viewport:{width:1440,height:950}})
  const issues=[]
  p.on('pageerror',e=>issues.push(e.message))
  p.on('requestfailed',r=>issues.push(r.url().slice(0,100)))
  await p.goto(pathToFileURL(path.resolve(root,'Фигуры.html')).href)
  const n=await p.locator('[data-idx]').count(), modes=await p.locator('[data-view]').count()
  assert(n>=1&&modes===10)
  const paths=new Set()
  for(let i=0;i<n;i++){
   await p.locator('[data-idx="'+i+'"]').click({timeout:3000})
   for(const button of await p.locator('[data-view]').all()){
    await button.click({timeout:3000})
    const t=await p.evaluate(async()=>{
       const img=document.getElementById('frame')
       await img.decode()
       return [img.currentSrc,img.naturalWidth,img.naturalHeight,[...document.querySelectorAll('.actions a')].map(a=>a.href)]
    })
    assert.deepEqual(t.slice(1,3),/(clay|hand_a|hand_b)\.png$/.test(t[0])?[812,740]:[1440,1100])
    for(const ref of t[3]){
      const f=fileURLToPath(ref)
      assert(f.startsWith(root+path.sep)&&fs.statSync(f).size>5000)
    }
    assert.equal(t[0],t[3][2])
    paths.add(t[0])
   }
  }
  assert.equal(paths.size,n*modes)
  await p.locator('.row').evaluate(img=>img.decode())
  for(const a of await p.locator('.more a').all()){
    const f=fileURLToPath(await a.evaluate(el=>el.href))
    assert(f.startsWith(root+path.sep)&&fs.statSync(f).size>500)
  }
  await p.locator('[data-idx="0"]').click()
  await p.locator('[data-view="soft"]').click()
  for(const [w,h] of [[1440,950],[1110,760],[768,1024],[390,844]]){
   await p.setViewportSize({width:w,height:h})
   const wide=await p.evaluate(()=>document.documentElement.scrollWidth>innerWidth+2)
   if(wide) issues.push('overflow at '+w)
   if(capture&&[1440,390].includes(w))await p.screenshot({path:path.join(capture,'gallery-'+w+'.png'),fullPage:true})
  }
  assert.deepEqual(issues,[])
  console.log('GALLERY_OK',n,modes,paths.size)
 }finally{await b.close()}
})().catch(e=>{console.error(e.message.slice(0,260));process.exitCode=1})

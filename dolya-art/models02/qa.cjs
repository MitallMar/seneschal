const {chromium}=require(process.argv[2]), {pathToFileURL}=require('node:url'), path=require('node:path')
const assert=require('node:assert/strict')
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'})
 try {
 const p=await b.newPage(), issues=[]
 p.on('pageerror',e=>issues.push(e.message))
 p.on('requestfailed',r=>issues.push(r.url()))
 await p.goto(pathToFileURL(path.resolve(__dirname,'Сравнение.html')).href)
 for (const width of [1440,768,390]){
  await p.setViewportSize({width,height:900})
  const files=new Set()
  for(let i=0;i<11;i++){
   await p.locator('button').nth(i).click({timeout:2600})
   const result=await p.evaluate(async()=>{
    const imgs=[...document.images]
    await Promise.all(imgs.map(im=>im.decode()))
    return [document.documentElement.scrollWidth,imgs.map(im=>[im.naturalWidth,im.naturalHeight,im.src,im.parentElement.href])]
   })
   assert.ok(result[0]<=width)
   for (let [w,h,url,href] of result[1]){assert.equal(w,1920);assert.equal(h,1080);assert.equal(url,href);files.add(url)}
   if(width===1440 && i===2 && process.argv[3])await p.screenshot({path:process.argv[3]})
  }
  assert.equal(files.size,22)
  console.log(width,files.size,'OK')
 }
 assert.deepEqual(issues,[])
 }finally{await b.close()}
})()

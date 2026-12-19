const {chromium}=require(process.argv[2]), {pathToFileURL,fileURLToPath}=require('node:url'),path=require('node:path')
const assert=require('node:assert/strict'),fs=require('node:fs')
;(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe'})
 try {
 const p=await b.newPage(),issues=[]
 p.on('pageerror',e=>issues.push(e.message))
 p.on('requestfailed',r=>issues.push(r.url()))
 await p.goto(pathToFileURL(path.resolve(__dirname,'..','Мастерская.html')).href)
 for(const width of [1440,768,390]){
  await p.setViewportSize({width,height:900})
  const files=new Set(), links=new Set()
  let count=0
  for(let i=0;i<8;i++){
   await p.locator('nav button').nth(i).click({timeout:2700})
   const n=await p.locator('#steps button').count()
   for(let j=0;j<n;j++){
    await p.locator('#steps button').nth(j).click({timeout:2700})
    const result=await p.evaluate(async()=>{
     const imgs=[...document.images]
     await Promise.all(imgs.map(im=>im.decode()))
     return [document.documentElement.scrollWidth,imgs.map(im=>im.src),[...document.links].map(a=>a.href)]
    })
    count++
    assert.ok(result[0]<=width,[i,j,width,result[0]].join(' '))
    for(let f of result[1])files.add(f)
    for(let f of result[2])links.add(f)
    if(width===1440 && j===0 && process.argv[3])await p.screenshot({path:path.join(process.argv[3],'page'+i+'.png')})
   }
  }
  for(const a of links)if(!fs.existsSync(fileURLToPath(a)))issues.push(a)
  console.log(width,count,files.size,'frames',links.size,'links')
 }
 assert.deepEqual(issues,[])
 }finally{await b.close()}
})()

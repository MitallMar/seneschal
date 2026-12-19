// Build an offline report and check the local evidence links, slider and all eight image pairs.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const {pathToFileURL,fileURLToPath}=require('node:url')
const root=path.resolve(process.argv[2])
const {chromium}=require('node:module').createRequire(path.join(root,'src','package.json'))('playwright-core')
const paths=(...s)=>path.join(root,...s)
const html=fs.readFileSync(path.join(__dirname,'review.html'),'utf8')
const metrics=JSON.parse(fs.readFileSync(paths('logs','audit.json'),'utf8')).CinderStreet
const run=process.argv[3]||'ueQ'
assert.ok(/^ue[A-Z][0-9]*$/.test(run))
const bench=JSON.parse(fs.readFileSync(paths('logs',run+'-results.json'),'utf8'))
assert.equal(bench.groups,30)
assert.equal(bench.run,run)
const file=paths('index.html')
assert.equal(Object.keys(metrics).length,8)
assert.equal(html.split('__AUDIT__').length,2)
const frames=JSON.parse(fs.readFileSync(paths('evidence','ueM','frames.json'),'utf8'))
assert.equal(frames.length,10)
assert.ok(frames.every(x=>x.lod===0 && x.materials===8))
assert.ok(frames.some(x=>x.name==='jaw'&&x.blink>.93&&x.jaw>.57))
fs.writeFileSync(file,html.replace('__AUDIT__',JSON.stringify(metrics)).replace('__BENCH__',JSON.stringify(bench)))
async function main(){
 const b=await chromium.launch({executablePath:process.env.CHROME_EXE||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 const checks=[]
 try{
   for(const width of [1440,390]){
     const p=await b.newPage({viewport:{width,height:900},offline:true})
     const errors=[]
     p.on('pageerror',err=>errors.push(String(err)))
     p.on('requestfailed',req=>errors.push(req.url()))
     await p.goto(pathToFileURL(file).href)
     const ready=async()=>p.evaluate(async()=>{
       await document.fonts.ready
       await Promise.all([...document.images].map(i=>i.decode()))
       if(document.documentElement.scrollWidth>window.innerWidth)throw Error('Horizontal page overflow')
     })
     await ready()
     const links=await p.locator('a').evaluateAll(all=>all.map(x=>x.getAttribute('href')))
     for(const link of links){
       if(link.startsWith('#'))assert.equal(await p.locator(link).count(),1)
       else if(!link.startsWith('http'))assert.ok(fs.statSync(fileURLToPath(new URL(link,p.url()))).isFile())
     }
     if(width>800){
       for(const [id,file] of [['game','Play'],['lod','Compare'],['crowd','Crowd']]){
         const loc=p.locator('#'+id)
         await loc.scrollIntoViewIfNeeded()
         const r=await loc.boundingBox()
         const y=await p.evaluate(()=>window.scrollY)
         await p.screenshot({path:paths(file+'.png'),clip:{x:r.x-34,y:r.y+y,width:r.width+68,height:r.height},fullPage:true})
       }
     }
     for(const count of [1,16,48]){
       await p.locator('[data-count="'+count+'"]').click()
       await ready()
       assert.equal(await p.locator('#costs tr').count(),3)
       assert.ok((await p.locator('#loadshot').getAttribute('src')).endsWith('CinderStreet_'+count+'.png'))
       assert.equal(await p.locator('#counts [aria-pressed=true]').count(),1)
     }
     const buttons=p.locator('#views button')
     assert.equal(await buttons.count(),8)
     for(const key of Object.keys(metrics)){
       const bt=p.locator('[data-key="'+key+'"]')
       await bt.click()
       await ready()
       assert.equal(await bt.getAttribute('aria-pressed'),'true')
       assert.equal(await p.locator('#views [aria-pressed=true]').count(),1)
       for(const [id,name] of [['before','CinderGame'],['after','CinderStreet']]){
         assert.equal(await p.locator('#'+id).getAttribute('src'),'evidence/cast/'+name+'-'+key+'.png')
       }
       assert.equal(await p.locator('#h').innerText(),metrics[key].height_px+' пикс.')
       for(const [way,value] of [['Home','0%'],['End','100%'],['ArrowLeft','99%']]){
         await p.locator('#slider').press(way)
         assert.equal(await p.locator('#stage').evaluate(el=>el.style.getPropertyValue('--split')),value)
       }
     }
     if(width>800)for(const sheet of ['Anna','Motion','Studio','Fit','AnnaV3','MotionV3']){
       await p.goto(pathToFileURL(paths(sheet+'.html')).href)
       await p.evaluate(()=>Promise.all([...document.images].map(i=>i.decode())))
       for(const url of await p.locator('a').evaluateAll(all=>all.map(a=>a.href))){
         assert.ok(fs.statSync(fileURLToPath(url)).isFile())
       }
     }
     assert.deepEqual(errors,[])
     checks.push({width,views:8,groups:3,links:links.length,errors})
     await p.close()
   }
 }finally{await b.close()}
 fs.writeFileSync(paths('logs','gallery.json'),JSON.stringify(checks,null,2))
 console.log(checks)
}
main().catch(e=>{console.error(e);process.exitCode=1})

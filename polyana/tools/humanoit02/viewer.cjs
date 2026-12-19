// Build and exercise the offline viewer. Generated files and licensed characters stay outside git.
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const root=path.resolve(process.argv[2])
const dep=path.resolve(root,'..','Humanoit01','src')
const local=require('node:module').createRequire(path.join(dep,'package.json'))
const {chromium}=local('playwright-core')
const cast=require('./residents.json')
const read=(...bits)=>fs.readFileSync(path.join(...bits),'utf8')
const out=path.join(root,'Горожане.html')
const isolated=process.argv.includes('--preview')
function build(){
 fs.mkdirSync(path.join(root,'viewer'),{recursive:true})
 const data=cast.map(({id,name,role})=>{
   const info=JSON.parse(read(root,'finished',id+'.json'))
   const {newFaces}=JSON.parse(read(root,'finished',id+'-lod.json'))
   const size=fs.statSync(path.join(root,'finished',id+'.glb')).size
   if(!process.argv.includes('--page-only')){
     const data=fs.readFileSync(path.join(root,'finished',id+'.glb'))
     fs.writeFileSync(path.join(root,'viewer',id+'.js'),'window._town.'+id+'="'+data.toString('base64')+'";\n')
   }
   return {id,name,role,height:info.height,eye:info.eye,bytes:size,tris:newFaces}
 })
 const [bundle]=local('esbuild').buildSync({
   stdin:{contents:read(__dirname,'viewer.mjs'),resolveDir:dep,sourcefile:'viewer.mjs'},
   platform:'browser',format:'iife',bundle:true,write:false,minify:true,legalComments:'inline'
 }).outputFiles
 const license=read(dep,'node_modules','three','LICENSE')
 const script='/*\n'+license+'\n*/\n'+bundle.text.replace(/<\/script/gi,'<\\/script')
 const pageHtml=read(__dirname,'viewer.html').replace('__SCRIPT__',()=>script).replace('__CAST__',()=>JSON.stringify(data))
 fs.writeFileSync(out,pageHtml)
}
async function test(){
 const b=await chromium.launch({executablePath:process.env.CHROME_EXE||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 const errors=[],results=[]
 try{
   const p=await b.newPage({viewport:{width:1366,height:810},offline:true})
   p.on('pageerror',e=>errors.push(String(e)))
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())})
   await p.goto(require('node:url').pathToFileURL(out).href)
   const check=async r=>{
     await p.waitForSelector('#stage[data-ready="'+r.id+'"],#msg:not([hidden]):has-text("Не удалось")',{timeout:35000})
     if(!await p.isHidden('#msg'))throw Error(await p.innerText('#msg'))
     assert.equal(await p.innerText('#name'),r.name)
     const tris=Number((await p.innerText('#tris')).replace(/\D/g,''))
     assert.equal(tris,JSON.parse(read(root,'finished',r.id+'-lod.json')).newFaces)
     const response=await p.locator('canvas').screenshot()
     assert.ok(response.length>27000,r.id+' empty canvas')
     const hash=require('node:crypto').createHash('sha256').update(response).digest('hex')
     results.push({id:r.id,tris,bytes:response.length,hash})
     return hash
   }
   const screen=async tag=>p.screenshot({path:path.join(root,'evidence','Viewer-'+tag+'.jpg'),quality:93})
   await check(cast[0]);await screen('desk')
   await p.click('#near')
   await p.locator('#turn').fill('26')
   await p.locator('#smile').fill('42')
   await p.locator('#jaw').fill('28')
   await p.locator('#blink').fill('61')
   await p.locator('#brow').fill('77')
   const a=await check(cast[0])
   await p.click('#reset')
   const c=await check(cast[0]);assert.notEqual(a,c)
   await p.click('#full')
   for(const r of cast.slice(1)){
     await p.click('[data-id="'+r.id+'"]')
     await check(r)
     if(r.id.startsWith('R04')){
        await p.click('#near');await screen('face')
        await p.click('#full')
     }
     if(r.id.startsWith('R07')){
        await p.click('#back')
        const d=await check(r)
        await p.click('#wire');const e=await check(r)
        assert.notEqual(d,e);await p.click('#wire')
        await p.click('#full')
     }
   }
   await p.click('#step');const step=await check(cast[9])
   await p.click('#bind');const bind=await check(cast[9])
   assert.notEqual(step,bind)
   await p.click('#idle');await p.click('#spin');await p.waitForTimeout(380);await p.click('#spin')
   await p.click('#next');await check(cast[0])
   await p.click('#prev');await check(cast[9])
   await p.setViewportSize({width:390,height:844})
   await p.locator('[data-id="R09Ivo"]').click()
   await check(cast[8]);await screen('mobile')
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1))
   assert.equal(new Set(results.map(x=>x.id)).size,10)
   if(!isolated){
     const link=await p.locator('#perf').getAttribute('href')
     assert(fs.statSync(path.join(root,link)).size>500)
     await p.click('#perf');await p.waitForSelector('table')
     assert(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth+1))
     await p.setViewportSize({width:1400,height:940});await screen('report')
   }
   assert.deepEqual(errors,[])
   fs.writeFileSync(path.join(root,'logs','viewer-qa.json'),JSON.stringify({results,errors,isolated},null,2))
   console.log('Verified',results.length,'views, all characters, offline')
 }finally{await b.close()}
}
if(!process.argv.includes('--test-only'))build()
if(!process.argv.includes('--build-only'))test().catch(e=>{console.error(e);process.exitCode=1})

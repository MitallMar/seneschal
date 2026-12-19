// Build one self-contained local HTML preview. Its model and bundled libraries stay outside git.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict')
const root=path.resolve(process.argv[2])
const local=require('node:module').createRequire(path.join(root,'src','package.json'))
const {chromium}=local('playwright-core')
const read=(src,name)=>fs.readFileSync(path.join(src,name),'utf8')
const model=fs.readFileSync(path.join(root,'exports','CinderStreet.glb'))
const [bundle]=local('esbuild').buildSync({
  stdin:{contents:read(__dirname,'viewer.mjs'),resolveDir:path.join(root,'src'),sourcefile:'viewer.mjs'},
  platform:'browser',format:'iife',bundle:true,write:false,minify:true,legalComments:'inline'
}).outputFiles
const raw=read(__dirname,'viewer.html')
const license=read(path.join(root,'src','node_modules','three'),'LICENSE')
const script='/*\n'+license+'\n*/\n'+bundle.text.replace(/<\/script/gi,'<\\/script')
const pageHtml=raw.replace('__SCRIPT__',()=>script).replace('__CINDER__',()=>model.toString('base64'))
const out=path.join(root,'Viewer.html')
fs.writeFileSync(out,pageHtml)
async function test(){
 const b=await chromium.launch({executablePath:process.env.CHROME_EXE||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true})
 const log=[]
 try{
   const p=await b.newPage({viewport:{width:1380,height:875},offline:true})
   const errors=[]
   p.on('pageerror',e=>errors.push(String(e)))
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text().slice(0,200))})
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push(req.url())})
   await p.goto(require('node:url').pathToFileURL(out).href)
   await p.waitForSelector('#stage[data-ready], #error:not([hidden])',{timeout:45000})
   assert.equal(await p.locator('#error').textContent(),'')
   let baseline
   const shot=async label=>{
     const bytes=await p.locator('canvas').screenshot()
     assert.ok(bytes.length>20000,label+' empty')
     const hash=require('node:crypto').createHash('sha256').update(bytes).digest('hex')
     if(label==='near')baseline=bytes
     let delta=0
     if(baseline && label!=='near' && label!=='mobile'){
       delta=await p.evaluate(async urls=>{
         const [a,b]=await Promise.all(urls.map(async x=>{
            const img=await createImageBitmap(new Blob([Uint8Array.fromBase64(x)],{type:'image/png'}))
            const ctx=new OffscreenCanvas(img.width,img.height).getContext('2d')
            ctx.drawImage(img,0,0)
            return ctx.getImageData(0,0,img.width,img.height).data
         }))
         if(a.length!==b.length)throw Error('Different viewport')
         let moved=0
         for(let i=0;i<a.length;i+=4)if(Math.abs(a[i]-b[i])+Math.abs(a[i+1]-b[i+1])+Math.abs(a[i+2]-b[i+2])>30)moved++
         return moved
       },[baseline.toString('base64'),bytes.toString('base64')])
       console.log(label,delta)
       assert.ok(label==='reset'?delta<=4:delta>=100,label+' delta')
     }
     log.push({label,bytes:bytes.length,hash,delta})
     return hash
   }
   await shot('full')
   await p.locator('#back').click()
   await shot('back')
   await p.locator('#near').click()
   const rest=await shot('near')
   await p.screenshot({path:path.join(root,'Viewer.png'),fullPage:true})
   for(const name of ['turn','jaw','blink','smile','brow']){
      await p.locator('#'+name).press('End')
      const now=await shot(name)
      assert.notEqual(now,rest)
      await p.locator('#reset').click()
   }
   await shot('reset')
   await p.setViewportSize({width:390,height:844})
   await p.locator('#full').click()
   assert.ok(await p.evaluate(()=>document.documentElement.scrollWidth<=window.innerWidth))
   await shot('mobile')
   assert.equal(new Set(log.filter(x=>x.label!=='reset').map(e=>e.hash)).size,log.length-1)
   assert.deepEqual(errors,[])
   fs.writeFileSync(path.join(root,'logs','viewer.json'),JSON.stringify(log,null,2))
   console.log('Verified',log.map(x=>x.label).join(', '),'offline')
 }finally{await b.close()}
}
test().catch(e=>{console.error(e);process.exitCode=1})

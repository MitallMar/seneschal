// Batch on the local, pinned editor only. Isolated OPFS directory, no access to personal files.
// Run only for the authorised local test under the Epic agreement dated 10 December 2026.
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict')
const root=path.resolve(process.argv[2]),src=path.resolve(root,'..','Humanoit01','src')
const local=require('node:module').createRequire(path.join(src,'package.json'))
const {chromium}=local('playwright-core')
const {Client}=local('@modelcontextprotocol/sdk/client/index.js')
const {StdioClientTransport}=local('@modelcontextprotocol/sdk/client/stdio.js')
const people=require('./residents.json')
const url='http://localhost:5848/editor'
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
const logs=path.join(root,'logs')
const ledger=(id,data)=>fs.writeFileSync(path.join(logs,id+'.json'),JSON.stringify(data,null,2))
function parameters(person){
 const result=[]
 function fields(prefix,ids,values){
   const keys=ids.split(' ')
   assert.equal(keys.length,values.length)
   keys.forEach((key,i)=>result.push({id:prefix+'.'+key,value:values[i]}))
 }
 fields('body','0 28 29 27',person.global)
 fields('proportion','shoulder chest waist hip upper neck',person.form)
 fields('skin','skinMelanin skinWarmth skinOlive skinSun skinFreckles skinLines',person.skin)
 fields('face','faceWidth browHeight browArch eyeSize eyeSpace browDepth noseWidth noseLength noseDepth cheekbone cheekVolume mouthWidth upperLip jawWidth jawHeight chinLength chinWidth',person.face)
 const color=hex=>hex.slice(1).match(/../g).map(s=>parseInt(s,16))
 for(const k of ['iris.left.color','iris.right.color'])fields(k,'r g b',color(person.iris))
 fields('appearance.browColor','r g b',color(person.brow))
 fields('appearance','browDensity lipGloss',person.global[1]<0?[91,7]:[72,19])
 return result
}
async function setup(page){
  await page.addInitScript(()=>{
    window.showDirectoryPicker=async()=> (await navigator.storage.getDirectory()).getDirectoryHandle('Projects',{create:true})
    Object.defineProperty(navigator,'clipboard',{value:{writeText:async s=>window.pairLine=s}})
  })
}
async function localPair(page,call){
 const btn=label=>page.getByRole('button',{name:label,exact:true})
 await btn('Copy instructions').click()
 await page.waitForFunction(()=>window.pairLine?.includes('with code '))
 const data=await page.evaluate(()=>{
    const [,code,port]=window.pairLine.match(/with code ([a-f0-9-]+) and port (\d+)/)
    window.pairLine=''
    return {code,port:Number(port)}
 })
 if(!(await call('pair',data)).connected)throw Error('MCP pair failed')
 await page.getByText('Connected · Editor control',{exact:true}).waitFor()
 await page.locator('dialog.settings-window').getByRole('button',{name:'Cancel',exact:true}).click()
}
async function readFile(page,file,target){
 assert.ok(/^[A-Za-z0-9]+\.(humanoit|glb)$/.test(file))
 const size=await page.evaluate(async name=>{
   const folder=await (await navigator.storage.getDirectory()).getDirectoryHandle('Projects')
   return (await (await folder.getFileHandle(name)).getFile()).size
 },file)
 assert.ok(size>1000&&size<240e6)
 const fd=fs.openSync(target,'wx')
 try{
   for(let cursor=0;cursor<size;cursor+=2**20){
     const chunk=await page.evaluate(async({file,cursor})=>{
       const folder=await (await navigator.storage.getDirectory()).getDirectoryHandle('Projects')
       const part=(await (await folder.getFileHandle(file)).getFile()).slice(cursor,cursor+2**20)
       return new Promise((ok,err)=>{const reader=new FileReader()
         reader.onload=()=>ok(reader.result.split(',')[1]);reader.onerror=err;reader.readAsDataURL(part)})
     },{file,cursor})
     fs.writeSync(fd,Buffer.from(chunk,'base64'))
   }
 }finally{fs.closeSync(fd)}
 assert.equal(fs.statSync(target).size,size)
 return size
}
async function boot(page,call){
 const btn=name=>page.getByRole('button',{name,exact:true})
 const label=text=>page.getByText(text,{exact:true}).filter({visible:true}).first().click()
 const permission=name=>page.getByRole('checkbox',{name,exact:true})
 await setup(page)
 await page.goto(url,{timeout:60000})
 await btn('Connect').waitFor({timeout:60000})
 await permission('Remember this connection').uncheck()
 const opening=page.waitForEvent('popup')
 await btn('Connect').click()
 const t=await opening
 await t.waitForURL(u=>u.origin==='http://127.0.0.1:5868',{waitUntil:'domcontentloaded'})
 await t.getByRole('button',{name:'Allow connection',exact:true}).waitFor()
 assert.equal(new URL(t.url()).origin,'http://127.0.0.1:5868')
 assert.ok((await t.locator('body').innerText()).includes('http://localhost:5848'))
 await t.getByRole('button',{name:'Allow connection',exact:true}).click()
 await btn('Settings').waitFor({timeout:120000})
 await page.waitForFunction(()=>document.body.innerText.includes('Petite 01'),null,{timeout:150000})
 await label('Open')
 await label('Choose Projects folder')
 await page.getByText('Change Projects folder',{exact:true}).waitFor()
 await page.keyboard.press('Escape')
 await btn('Settings').click()
 await btn('AI assistant (MCP)').click()
 for(const name of ['Allow editor control','Allow project files'])if(!await permission(name).isChecked())await label(name)
 await btn('Enable MCP').click()
 await localPair(page,call)
 const state=await call('inspect')
 assert.ok(state.files&&state.access==='control'&&!state.busy)
 assert.equal((await call('list_projects')).files.length,0)
}
async function consent(page,request){
 let done=false
 const checked=request.finally(()=>{done=true})
 checked.catch(()=>{})
 const d=page.locator('dialog.license-dialog[open]')
 for(let i=0;i<2400&&!done;i++){
   if(await d.count()){
     assert.equal(await d.getAttribute('aria-label'),'Character package terms')
     const terms=await d.innerText()
     assert.ok(terms.includes('December 10, 2026')&&terms.includes('royalty'))
     await d.getByRole('button',{name:'I agree and download',exact:true}).click()
     break
   }
   await sleep(100)
 }
 return checked
}
async function make(page,call,p){
 const name=p.id,project=name+'.humanoit'
 console.log(name,'controls')
 let result=await call('set_controls',{changes:parameters(p)})
 assert.ok(result.applied.length>=35)
 const read=async()=> (await call('list_controls',{ids:parameters(p).map(v=>v.id)})).controls
 const controls=await read()
 ledger(name+'-params',controls)
 const styles=async()=>(await call('list_hairstyles')).current
 if(p.cut!=='none'){
   await call('apply_hairstyle',{id:'preset:'+p.cut,expected:(await styles()).revision})
   await call('groom_hair',{expected:(await styles()).revision,zone:'all',changes:{length:p.length}})
   await call('set_hair_color',{color:p.hair})
 }
 const hair=await styles()
 assert.equal(hair.cut,p.cut)
 assert.equal(hair.researchOnly,false)
 const saved=await call('save_project',{name})
 assert.equal(saved.file,project)
 await readFile(page,project,path.join(root,'projects',project))
 console.log(name,'export')
 const exported=await consent(page,call('export',{name,preset:'game',textureSize:1024}))
 assert.equal(exported.file,name+'.glb')
 const glb=path.join(root,'exports',exported.file)
 const size=await readFile(page,exported.file,glb)
 assert.equal(exported.bytes,size)
 const data=fs.readFileSync(glb)
 assert.equal(data.readUInt32LE(8),size)
 const g=JSON.parse(data.subarray(20,20+data.readUInt32LE(12)))
 const tris=g.meshes.map(m=>[m.name,m.primitives.reduce((a,t)=>a+g.accessors[t.indices].count/3,0)])
 assert.ok(g.skins.some(s=>s.joints.length===52)&&g.meshes.some(s=>s.extras?.targetNames?.length===51))
 const status={id:p.id,cut:hair.cut,settings:hair.settings,file:saved.file,size,tris,controls:controls.length}
 ledger(name+'-ready',status)
 console.log(name,'ready',size,JSON.stringify(tris))
}
async function runOne(p){
 if(fs.existsSync(path.join(logs,p.id+'-ready.json')))return
 for(const file of ['projects/'+p.id+'.humanoit','exports/'+p.id+'.glb'])assert.ok(!fs.existsSync(path.join(root,file)),file+' already present, inspect before retry')
 const h=fs.mkdtempSync(path.join(root,'tmp','session-'))
 const client=new Client({name:'TownKitLocal',version:'1.0.0'})
 const trans=new StdioClientTransport({command:process.execPath,args:[path.join(src,'mcp','server.mjs'),new URL(url).origin],env:{HOME:h,USERPROFILE:h,LOCALAPPDATA:h,XDG_CONFIG_HOME:h},stderr:'pipe'})
 const browser=await chromium.launch({executablePath:process.env.CHROME_EXE||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--use-angle=d3d11','--disable-background-timer-throttling','--disable-renderer-backgrounding']})
 const page=await browser.newPage({viewport:{width:1460,height:950},acceptDownloads:true})
 page.setDefaultTimeout(25000)
 const call=async(name,args={})=>{
   const r=await client.callTool({name:'humanoit_'+name,arguments:args},undefined,{timeout:240000})
   if(r.isError)throw Error(name+' '+r.content[0].text.slice(0,310))
   return r.structuredContent
 }
 try{
   console.log(p.id,'starting',new Date().toISOString())
   await client.connect(trans)
   await boot(page,call)
   await make(page,call,p)
 }catch(e){
   console.error(p.id,'failed',e.message.split('\n')[0].slice(0,200))
   throw e
 }finally{
   await client.close().catch(()=>{})
   await browser.close()
 }
}
async function main(){
 assert.equal(path.basename(root),'Humanoit02')
 const ids=process.argv.slice(3)
 assert.ok(ids.length)
 for(const id of ids){
    const p=people.find(p=>p.id===id)
    assert.ok(p)
    await runOne(p)
 }
}
main().catch(e=>{console.error(e.stack.split('\n').slice(-4).join('\n'));process.exitCode=1})

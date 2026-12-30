const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict'),{pathToFileURL}=require('node:url');
const [file,folder,mode]=process.argv.slice(2);
const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
(async()=>{
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1440,height:950}});
   const errors=[];
   p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
   p.on('console',m=>{if(['warning','error'].includes(m.type())&&!m.text().includes('GPU stall')){
     console.error(m.text().slice(0,1250));if(m.type()==='error')errors.push(m.text().slice(0,100))}});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:16000});
   const snap=name=>p.screenshot({path:path.join(folder,name+'.png')});
   if(mode==='quick'){
     await snap('Main');
     await p.click('[data-cam="front"]');await snap('Front');
     await p.click('[data-cam="back"]');await snap('Back');
   }else await require('./deliver.cjs')(p,snap,save,mode);
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

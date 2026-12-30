const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const [file,folder,mode]=process.argv.slice(2);
const save=(name,data)=>fs.writeFileSync(path.join(folder,name),data,{flag:'wx'});
async function quick(p,snap){
 await snap('Home');
 await p.evaluate(()=>studio.set({clip:'All',f:120,cam:'follow'}));await snap('Follow');
 await p.evaluate(()=>studio.set({clip:'Dive',f:35,cam:'wide',trail:true}));await snap('Wide');
 await p.evaluate(()=>studio.set({clip:'Dive',f:56,cam:'strike',trail:false}));await snap('Point');
 await p.evaluate(()=>studio.set({clip:'Hover',f:4,cam:'front'}));await snap('Down');
 await p.evaluate(()=>studio.set({clip:'Dive',f:37,cam:'side'}));await snap('Fold');
 await p.evaluate(()=>studio.set({clip:'Dive',f:20,cam:'tact16',plain:true}));await snap('Field');
}
(async()=>{
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1366,height:840}});
   const errors=[];
   p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
   p.on('console',m=>{if(['warning','error'].includes(m.type())&&!m.text().includes('GPU stall')){
     console.error(m.text().slice(0,200));if(m.type()==='error')errors.push(m.text().slice(0,100))}});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:16000});
   const snap=name=>p.screenshot({path:path.join(folder,name+'.png')});
   if(mode==='quick')await quick(p,snap);
   else if(mode==='check')await require('./controls.cjs')(p,snap,save);
   else await require('./film.cjs')(p,folder,mode);
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

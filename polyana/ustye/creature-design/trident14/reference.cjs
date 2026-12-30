// Source of mask, smooth shading direction and rest coordinates: the signed-off fitting.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const hash=data=>require('node:crypto').createHash('sha256').update(data).digest('hex');
const PIN='e585368a65d9f81987ed7171fc3cc5d52234de8605724a484eba357b602b4b01';
async function fitting(file,run){
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1280,height:840}}),errors=[];
   p.on('pageerror',e=>{errors.push(e.message);console.error(e)});
   p.on('console',m=>{if(m.type()==='error'){errors.push(m.text());console.error(m.text().slice(0,600))}});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
   const info=await p.evaluate(()=>{
     studio.set({skin:3,pose:0});
     return [RAW.sha,studio.setting.value,RAW.mineral.finish.includes('ragged')];
   });
   if(info.join('/')!==PIN+'/5/true')throw Error('Incorrect fitting');
   await run(p);
   if(errors.length)throw Error(errors[0]);
 }finally{await browser.close()}
}
async function extract(file,folder){
 await fitting(file,async p=>{
   const names=await p.evaluate(()=>studio.changed.map(m=>m.userData.label));
   for(const name of names){
     const result=await p.evaluate(name=>{
       const a=studio.parts[name].geometry.attributes;
       const buf=new Float32Array(9*a.position.count);
       for(const [k,key] of ['chitin','restCoords','softDir'].entries())buf.set(a[key].array,k*a.position.count*3);
       const bytes=new Uint8Array(buf.buffer);let s='';
       for(let i=0;i<bytes.length;i+=32768)s+=String.fromCharCode(...bytes.subarray(i,i+32768));
       return btoa(s);
     },name);
     const data=Buffer.from(result,'base64');fs.writeFileSync(path.join(folder,name+'.bin'),data,{flag:'wx'});
     console.log(name,data.length/36,hash(data).slice(0,12));
   }
 });
}
module.exports={fitting,hash};
if(require.main===module)extract(...process.argv.slice(2)).catch(err=>{console.error(err);process.exitCode=1});

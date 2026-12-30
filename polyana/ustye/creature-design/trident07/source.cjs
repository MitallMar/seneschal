// Capture the original procedural material and arc-length stations from Trident06.
// No intermediate model file or texture is fetched over a network.
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require('playwright-core'),assert=require('node:assert/strict');
const fan=require('../trident06/fan.cjs');
const [file,folder]=process.argv.slice(2);
const save=(name,data)=>fs.writeFileSync(path.join(folder,name),data,{flag:'wx'});
async function texture(){
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1366,height:840}});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.study,undefined,{timeout:16000});
   const png=await p.evaluate(()=>study.subjects.find(x=>x.d.length===368).wing.material.map.image.toDataURL('image/png'));
   assert(png.startsWith('data:image/png;base64,'));
   save('Amber.png',Buffer.from(png.split(',')[1],'base64'));
 }finally{await browser.close()}
}
function stations(){
 const d=fan.design(368),B=216;
 const info={len:368,steps:B,params:d.params,uv:d.uv,faces:d.f,rows:d.rows,cols:d.cols,motion:[]};
 // Continue seven construction lines past the scalloping for boundary weights.
 const rows=d.params.filter((q,j)=>j%16===0).map(q=>({...q,count:d.rows,reach:d.length}));
 const rig={...d,params:rows};
 const buf=new Float64Array(7*65*3);
 const states=[],ref=[];
 for(let side of [1,-1])for(let i=0;i<=B;i++){
   const t=i/B;
   const {lid,lift,press,free}=fan.sample(rig,t,side,buf);
   info.motion.push([lid,lift,press,free]);
   states.push(Buffer.from(buf.buffer.slice(0)));
   if(side===1&&i%3===0)ref.push(Buffer.from(fan.sample(d,t,1).p.buffer));
 }
 save('fan.json',JSON.stringify(info));
 save('stations.bin',Buffer.concat(states));save('reference.bin',Buffer.concat(ref));
}
texture().then(stations).catch(e=>{console.error(e);process.exitCode=1});

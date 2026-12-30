// Equal scene, renderer and sampling rate. Timings are local to this WebGL playback.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const [before,after,folder,mode]=process.argv.slice(2);
const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
const median=a=>{let b=a.slice().sort((x,y)=>x-y);return (b[Math.floor((a.length-1)/2)]+b[Math.floor(a.length/2)])/2};
const info=a=>({median:median(a),p95:a.slice().sort((x,y)=>x-y)[Math.floor(.95*a.length)],count:a.length});
async function benchmark(pages,brief){
 const outcome={};
 for(const cam of brief?['front']:['front','tact16']){
   const res=[];
   for(const p of pages){
     res.push(await p.evaluate(async cam=>{
       studio.set({cam,clip:'Hover',f:0,run:false,plain:true});
       const gl=studio.renderer.getContext(),e=gl.getExtension('EXT_disjoint_timer_query_webgl2');
       const vendor=gl.getExtension('WEBGL_debug_renderer_info');
       if(!e)throw Error('GPU timer unavailable');
       window.measure=async start=>{
         gl.getParameter(e.GPU_DISJOINT_EXT);
         const times=[],cpu=[],queries=[];
         for(let j=0;j<24;j++){
           const q=gl.createQuery();queries.push(q);
           gl.beginQuery(e.TIME_ELAPSED_EXT,q);
           const t=performance.now();studio.seek(start+j);
           cpu.push(performance.now()-t);
           gl.endQuery(e.TIME_ELAPSED_EXT);
         }
         gl.flush();
         for(let i=0;i<500;i++){
           if(gl.getQueryParameter(queries.at(-1),gl.QUERY_RESULT_AVAILABLE))break;
           await new Promise(done=>setTimeout(done,3));
         }
         const disjoint=gl.getParameter(e.GPU_DISJOINT_EXT);
         for(const q of queries){
           if(!gl.getQueryParameter(q,gl.QUERY_RESULT_AVAILABLE))throw Error('timer not ready');
           times.push(gl.getQueryParameter(q,gl.QUERY_RESULT)/1e6);gl.deleteQuery(q);
         }
         const {calls,triangles}=studio.renderer.info.render;
         return {start,cpu,times,disjoint,calls,triangles};
       };
       for(let i=0;i<3;i++)await window.measure(i*24);
       return {renderer:gl.getParameter(vendor.UNMASKED_RENDERER_WEBGL),width:gl.drawingBufferWidth,
         height:gl.drawingBufferHeight,runs:[]};
     },cam));
   }
   for(let j=0;j<(brief?2:12);j++){
     const order=(j%4===0||j%4===3)?[0,1]:[1,0];
     for(const i of order){
       const sample=await pages[i].evaluate(start=>window.measure(start),24*(j%6));
       assert(!sample.disjoint && sample.times.every(x=>x>0));
       res[i].runs.push(sample);
     }
   }
   const summary=res.map(r=>({renderer:r.renderer,size:[r.width,r.height],calls:[...new Set(r.runs.map(s=>s.calls))],
     triangles:[...new Set(r.runs.map(s=>s.triangles))],gpu:info(r.runs.flatMap(s=>s.times)),cpu:info(r.runs.flatMap(s=>s.cpu))}));
   assert.equal(res[0].renderer,res[1].renderer);assert.deepEqual(summary[0].calls,summary[1].calls);
   assert.deepEqual(summary[0].triangles,summary[1].triangles);
   console.log(cam,JSON.stringify(summary));outcome[cam]={summary,res};
 }
 save('timings.json',JSON.stringify(outcome));
}
(async()=>{
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--use-angle=d3d11','--disable-software-rasterizer']});
 try{
   const pages=[],errors=[];
   const [w,h]=mode==='film'?[960,860]:[1920,1080];
   for(const f of [before,after]){
     const p=await browser.newPage({viewport:{width:w,height:h}});
     p.on('pageerror',err=>errors.push(err.message));
     p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
     await p.goto(pathToFileURL(path.resolve(f)).href);
     await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:16000});
     await p.addStyleTag({content:'#field{position:fixed;inset:0;z-index:20;width:'+w+'px;height:'+h+'px}'});
     await p.waitForFunction(([w,h])=>studio.renderer.domElement.width===w&&studio.renderer.domElement.height===h,[w,h]);
     pages.push(p);
   }
   if(mode==='film')await require('./pair.cjs')(pages,save);else await benchmark(pages,mode==='brief');
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

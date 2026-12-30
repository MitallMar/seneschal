// Same alternating sample order as Trident11. Transparent panels may add passes.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
async function bench(before,after,folder){
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--use-angle=d3d11','--disable-software-rasterizer']});
 try{
   const pages=[],errors=[],data={};
   for(const file of [before,after]){
     const p=await browser.newPage({viewport:{width:1920,height:1080}});
     p.on('pageerror',err=>errors.push(err.message));
     await p.goto(pathToFileURL(path.resolve(file)).href);
     await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
     await p.addStyleTag({content:'#field{position:fixed;inset:0;z-index:20;width:1920px;height:1080px}'});
     await p.waitForFunction(()=>studio.renderer.domElement.width===1920&&studio.renderer.domElement.height===1080);
     pages.push(p);
   }
   for(const cam of ['front','tact16']){
     const result=data[cam]=[];
     for(const p of pages){
       result.push(await p.evaluate(async cam=>{
         studio.set({cam,clip:'Hover',f:0,run:false,plain:true});
         const r=studio.renderer,gl=r.getContext();
         const e=gl.getExtension('EXT_disjoint_timer_query_webgl2');
         const v=gl.getExtension('WEBGL_debug_renderer_info');
         if(!e)throw Error('GPU timer unavailable');
         window.series=async start=>{
           gl.getParameter(e.GPU_DISJOINT_EXT);
           const q=[];
           for(let j=0;j<24;j++){
             q.push(gl.createQuery());
             gl.beginQuery(e.TIME_ELAPSED_EXT,q.at(-1));studio.seek(start+j);gl.endQuery(e.TIME_ELAPSED_EXT);
           }
           gl.flush();
           let retries=500;
           while(!gl.getQueryParameter(q.at(-1),gl.QUERY_RESULT_AVAILABLE)&&--retries)await new Promise(r=>setTimeout(r,3));
           if(!retries||gl.getParameter(e.GPU_DISJOINT_EXT))throw Error('Timer invalid');
           const times=q.map(x=>gl.getQueryParameter(x,gl.QUERY_RESULT)/1e6);
           q.forEach(x=>gl.deleteQuery(x));
           return times;
         };
         for(let j=0;j<3;j++)await window.series(j*24);
         return {sha:RAW.sha,device:gl.getParameter(v.UNMASKED_RENDERER_WEBGL),
           calls:r.info.render.calls,triangles:r.info.render.triangles,times:[]};
       },cam));
     }
     assert.equal(result[0].device,result[1].device);
     for(let j=0;j<12;j++){
       for(const i of [0,3].includes(j%4)?[0,1]:[1,0]){
         const values=await pages[i].evaluate(start=>window.series(start),24*(j%6));
         assert(values.every(v=>v>0));result[i].times.push(...values);
       }
     }
     for(const row of result){
       const x=row.times.slice().sort((a,b)=>a-b);
       assert.equal(x.length,288);
       row.median=(x[143]+x[144])/2;row.p95=x[Math.floor(.95*x.length)];
       console.log(cam,row.sha.slice(0,12),row.device,row.calls,row.triangles,row.median,row.p95);
     }
   }
   assert.deepEqual(errors,[]);
   fs.writeFileSync(path.join(folder,'timings.json'),JSON.stringify(data),{flag:'wx'});
 }finally{await browser.close()}
}
bench(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});

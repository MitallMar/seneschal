// Browser round trip and orthographic plates from the delivered geometry, not painted inputs.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const [dst,out]=process.argv.slice(2);
const save=(name,data)=>fs.writeFileSync(path.join(out,name),data,{flag:'wx'});
(async()=>{
 fs.mkdirSync(out);
 const b=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
  const p=await b.newPage({viewport:{width:1366,height:768}});
  let errors=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('external')});
  await p.goto(pathToFileURL(path.resolve(dst,'index.html')).href);
  await p.waitForFunction(()=>window.trident!=null,undefined,{timeout:15000});
  const click=s=>p.locator(s).click();
  const state=()=>p.evaluate(()=>({...trident.state,zoom:trident.camera.zoom,position:trident.camera.position.toArray()}));
  await click('#refs');
  await p.evaluate(()=>Promise.all([...document.querySelectorAll('#strip img')].map(im=>im.decode())));
  assert.equal(await p.locator('#strip img:visible').count(),4);
  await click('#pair');
  for(const name of ['0','1','2','3']){
    await click('[data-v="'+name+'"]');
    const s=await state();
    assert.equal(s.layout,'pair');assert.equal(s.view,name);
    assert(await p.evaluate(n=>document.querySelector('#guide img').src.endsWith(INPUT.art[n]),name));
  }
  await click('[data-v="bottom"]');assert.equal((await state()).layout,'solo');
  for(const m of ['clay','wire','color']){
    await click('[data-m="'+m+'"]');assert.equal((await state()).mode,m)
  }
  await click('#reset');const before=await state();
  await p.mouse.move(600,280);await p.mouse.down();await p.mouse.move(715,325,{steps:5});await p.mouse.up();
  await p.mouse.wheel(0,-95);await p.waitForTimeout(100);
  const turned=await state();assert(turned.zoom>before.zoom);assert.notDeepEqual(turned.position,before.position);
  await click('#spin');await p.waitForTimeout(180);assert((await state()).spin);
  assert.notDeepEqual(turned.position,(await state()).position);
  await click('#spin');await click('#reset');
  await click('#light');await click('#light');
  for(const [width,height] of [[1366,768],[390,844]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(100);
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));
  }
  await p.setViewportSize({width:1024,height:1024});
  await p.addStyleTag({content:'header,footer,nav,.tag{display:none!important}main{min-height:0}section{border:0}'});
  await p.waitForTimeout(150);
  const meta={};
  for(const [i,name] of ['0','1','2','3','top','bottom','hero','jaw'].entries()){
    for(const mode of ['color','clay']){
     const r=await p.evaluate(([key,mode])=>{
       const u=trident;
       u.mode(mode);u.view(key);
       if(key!=='hero'&&key!=='jaw'){
         u.camera.left=u.camera.bottom=-.545;
         u.camera.right=u.camera.top=.545;
         u.camera.updateProjectionMatrix();u.render();
       }
       return {camera:u.camera.matrixWorld.toArray(),projection:u.camera.projectionMatrix.toArray(),
        sha:INPUT.sha,width:u.renderer.domElement.width,height:u.renderer.domElement.height,
        data:u.renderer.domElement.toDataURL('image/png').split(',')[1]};
     },[name,mode]);
     const file=(i+1)+'-'+mode+'.png';
     assert(r.width===1024&&r.height===1024);
     save(file,Buffer.from(r.data,'base64'));
     delete r.data;
     r.name=name;r.mode=mode;meta[file]=r;
     if(mode==='clay')assert.deepEqual(r.camera,meta[(i+1)+'-color.png'].camera);
    }
  }
  assert.deepEqual(errors,[]);
  save('cameras.json',JSON.stringify(meta,null,2));
  console.log('OK · 4 references, interactive controls, 8 angles x 2 materials');
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

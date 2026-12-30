const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const [folder,dest]=process.argv.slice(2);
const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1440,height:900}});
   const errors=[];
   p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(folder,'Compare.html')).href);
   await p.waitForFunction(()=>window.choose!=null,undefined,{timeout:16000});
   await p.screenshot({path:path.join(folder,dest+'View.png')});
   for(const i of [2,0,1]){
     await p.click('[data-form="'+i+'"]');
     assert.equal(await p.evaluate(()=>studio.state.form),i);
   }
   await p.click('#play');await p.waitForFunction(()=>studio.state.f>120);
   await p.click('#play');assert(!await p.evaluate(()=>studio.state.run));
   const samples=await p.evaluate(()=>{
     const result=[];
     for(const f of [0,37,52,60,82,116,146,156,171,184,199]){
       studio.set({clip:'Unfurl',f});
       for(const side of ['.L','.R']){
         const mesh=studio.parts['Membrane'+side],v=mesh.geometry.attributes.position,uv=mesh.geometry.attributes.uv;
         const verts=[];
         for(let i=0;i<v.count;i++)if(Math.abs(uv.getY(i)-1/3)<1e-6||Math.abs(uv.getY(i)-2/3)<1e-6)
           verts.push([i,...mesh.applyBoneTransform(i,mesh.position.clone().fromBufferAttribute(v,i)).toArray()]);
         result.push({side,f,verts});
       }
     }
     return result;
   });
   save(dest+'Sample.json',JSON.stringify(samples));
   await p.addStyleTag({content:'#field{width:1200px;height:930px;position:fixed;inset:0;z-index:10}'});
   await p.waitForFunction(()=>studio.renderer.domElement.width===1200);
   const result=await p.evaluate(()=>{
     const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
     c.width=1980;c.height=1270;
     g.fillStyle='#f9f4e7';g.fillRect(0,0,c.width,c.height);
     function text(t,x,y,size,color='#1d3938',align='center',family='Georgia'){
       g.font=size+'px '+family;g.fillStyle=color;g.textAlign=align;g.fillText(t,x,y);
     }
     text('Пикировщик  ·  глубина вырезов',50,68,46,'#173735','left');
     text('ОДИН МАСШТАБ   /   ПОЛОЖЕНИЕ ЗУБЦОВ СОХРАНЕНО',1930,63,21,'#95451d','right','Segoe UI');
     g.fillStyle='#cfc3aa';g.fillRect(50,96,1880,1);g.fillRect(50,737,1880,1);
     for(const x of [660,1320])g.fillRect(x,123,1,1074);
     for(const i of [0,1,2]){
       const x=330+660*i;choose(i);
       text(['А  ·  Сейчас','Б  ·  Вдвое мельче','В  ·  Почти цельное'][i],x,155,33);
       text(['376 см²','449 см²    /    +20%','499 см²    /    +33%'][i],x,193,23,'#9b481e','center','Segoe UI');
       function specimen(cam,f,lid,cy,k){
         studio.set({cam,clip:'Unfurl',lid,f,bones:'none',run:false});
         const w=k,h=k*930/1200;
         g.drawImage(studio.renderer.domElement,x-w/2,cy-h/2,w,h);
       }
       specimen('top',116,'off',466,717);
       specimen('front',82,'full',964,724);
     }
     text('Сверху надкрылья скрыты. Внизу вид спереди при взмахе. Указана площадь одного раскрытого крыла.',990,1242,24,'#514f46','center','Segoe UI');
     return c.toDataURL('image/png').split(',')[1];
   });
   save(dest+'.png',Buffer.from(result,'base64'));
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

// Two independent GLBs played at the same time. The macro shot follows the sheath socket.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const shots=[
 {cam:'body',a:0,b:128,speed:1,title:'Пикирование',note:'Обычный темп',lead:12},
 {cam:'macro',a:39,b:72,speed:.125,title:'Жало под брюшком',note:'Замедлено в 8 раз   /   камера у основания жала',pause:56},
 {cam:'contact',a:34,b:76,speed:.25,title:'Касание мишени',note:'Замедлено в 4 раза   /   касание на кадре 56',pause:56},
 {cam:'body',a:17,b:86,speed:1,title:'Повтор',note:'Обычный темп'}
];
async function run(before,after,folder,mode,version){
 const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const pages=[],errors=[],sha=[];
   for(const file of [before,after]){
     const p=await browser.newPage({viewport:{width:960,height:880}});
     p.on('pageerror',e=>errors.push(e.message));
     p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
     await p.goto(pathToFileURL(path.resolve(file)).href);
     await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
     await p.addStyleTag({content:'#field{position:fixed;inset:0;z-index:20;width:960px;height:880px}'});
     await p.waitForFunction(()=>studio.renderer.domElement.width===960&&studio.renderer.domElement.height===880);
     sha.push(await p.evaluate(version=>{
       const {renderer:r,joints,camera,asset,parts}=studio;
       const s=asset.scene.parent,origin=joints.Sting.position.clone();
       window.view=(shot,f,png,lock)=>{
         studio.seek(f);
         const macro=shot==='macro',close=shot==='contact';
         const socket=origin.clone().applyMatrix4(joints.Sheath.matrixWorld);
         const target=macro||close?socket.clone():joints.Thorax.getWorldPosition(origin.clone());
         if(macro){
           target.y-=version==='arch'?.022:.036;
           if(version==='arch')target.z+=.027;
         }
         else if(close)target.y-=.01;
         else {target.y+=.081;target.z-=.046;}
         if(lock&&!macro)target.fromArray(lock);
         const size=macro?(version==='arch'?.19:.165):close?.412:1.04;
         camera.left=-size*.5;camera.right=size*.5;
         camera.top=size*440/960;camera.bottom=-camera.top;
         camera.position.copy(target);camera.position.x-=3.;camera.position.z+=macro?.13:.39;
         camera.position.y+=macro?-.079:.23;
         camera.lookAt(target);camera.updateProjectionMatrix();camera.updateMatrixWorld(true);
         r.render(s,camera);
         const ob=parts.Body;
         const tip=ob.applyBoneTransform(RAW.tip??25099,origin.clone().fromBufferAttribute(ob.geometry.attributes.position,RAW.tip??25099)).applyMatrix4(ob.matrixWorld);
         const pixel=tip.clone().project(camera);
         return {src:r.domElement.toDataURL(png?'image/png':'image/jpeg',.987).split(',')[1],
                 center:target.toArray(),tip:tip.toArray(),xy:[480*(1+pixel.x),440*(1-pixel.y)]};
       };
       return RAW.sha;
     },version));
     pages.push(p);
   }
   assert.notEqual(sha[0],sha[1]);
   await pages[0].evaluate(version=>{
     const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
     c.width=1920;c.height=1080;
     window.compose=async (a,b,s,f,png)=>{
       const dark='#173634',paper='#faf5e8';
       g.fillStyle=paper;g.fillRect(0,0,1920,1080);
       g.fillStyle=dark;g.fillRect(0,0,1920,88);
       g.fillStyle='#fffaed';g.textAlign='left';g.font='41px Georgia';g.fillText(s.title,48,57);
       g.textAlign='right';g.font='23px Segoe UI';g.fillStyle='#f0c783';g.fillText(s.note,1870,55);
       g.fillStyle=dark;g.font='35px Georgia';g.textAlign='center';
       g.fillText(version==='arch'?'14   /   Прежний изгиб':'Поворот жала',480,139);
       g.fillText(version==='arch'?'15   /   Изгиб к жвалам':'Поворот и выдвижение на 22 мм',1440,139);
       for(const [i,pic] of [a,b].entries()){
         const im=new Image();im.src='data:image/'+(png?'png':'jpeg')+';base64,'+pic.src;
         await im.decode();g.drawImage(im,i*960,155);
       }
       g.fillStyle='#d2c8b4';g.fillRect(959,98,2,937);
       if(s.cam==='macro'&&version!=='arch'){
         for(const [i,q] of [a,b].entries()){
           g.strokeStyle='#a0461d';g.lineWidth=2;g.setLineDash([8,6]);
           g.beginPath();g.moveTo(960*i+q.xy[0]+12,155+q.xy[1]);
           g.lineTo(960*i+875,155+q.xy[1]);g.stroke();g.setLineDash([]);
         }
       }
       g.textAlign='left';g.font='20px Segoe UI';g.fillStyle='#85461d';
       g.fillText('ПИКИРОВЩИК    /    М4     •     ПРОБА ЖАЛА',48,1065);
       g.textAlign='right';g.fillText('Пике   /   кадр '+Math.round(f)+' из 128',1872,1065);
       return c.toDataURL(png?'image/png':'image/jpeg',.978).split(',')[1];
     };
   },version);
   let n=0;
   const samples=[];
   for(const [i,s] of shots.entries()){
     for(const p of pages)await p.evaluate(cam=>studio.set({clip:'Dive',f:0,run:false,plain:true,
           cam:cam==='macro'?'shell':'side'}),s.cam);
     const capture=async (f,png)=>{
       const a=await pages[0].evaluate(args=>window.view(...args),[s.cam,f,png]);
       const b=await pages[1].evaluate(args=>window.view(...args),[s.cam,f,png,a.center]);
       const jpeg=await pages[0].evaluate(args=>window.compose(...args),[a,b,s,f,png]);
       if(!png||mode==='sheet')samples.push({shot:i,f,tip:[a.tip,b.tip],xy:[a.xy,b.xy]});
       return Buffer.from(jpeg,'base64');
     };
     if(mode==='sheet'){
       if(i!==3)for(const f of [0,49,56,60])save(s.cam+f+'.png',await capture(f,true));
       continue;
     }
     if(i!==3)save(s.cam+'56.png',await capture(56,true));
     s.start=n;
     for(let j=0;j<=(s.b-s.a)/s.speed;j++){
       const f=s.a+j*s.speed,buf=await capture(f,false);
       const dup=1+(!j?(s.lead||0):0)+(f===s.pause?18:0);
       for(let q=0;q<dup;q++)save(String(n++).padStart(4,'0')+'.jpg',buf);
     }
     s.end=n-1;console.log(s.cam,n);
   }
   assert.deepEqual(errors,[]);
   save('cuts.json',JSON.stringify(shots,null,2));
   save('points.json',JSON.stringify({sha,samples}));
 }finally{await browser.close()}
}
run(...process.argv.slice(2)).catch(err=>{console.error(err);process.exitCode=1});

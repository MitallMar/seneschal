// Shoot native 60 Hz and fractional poses. Only the two explicitly labelled
// tactical crops enlarge rendered pixels. Other magnification is optical.
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const shots={
 attack:[
   {cam:'side',a:0,b:128,speed:1,title:'Пикирование',note:'Обычный темп',pick:48},
   {cam:'close',a:30,b:79,speed:.25,title:'Толчок брюшком',note:'Замедлено в 4 раза',pick:49},
   {cam:'shell',a:38,b:71,speed:.125,title:'Работа брюшка',note:'Замедлено в 8 раз   /   вид сбоку',kind:'belly',pick:53},
   {cam:'strike',a:28,b:82,speed:.5,title:'Укол и выход',note:'Замедлено в 2 раза',pick:56},
   {cam:'wide',a:0,b:128,speed:1,title:'',note:'',pick:45}],
 pair:[
   {cam:'side',a:0,b:128,speed:1,title:'Атака',note:'Обычный темп',pick:48},
   {cam:'shell',a:36,b:74,speed:.125,title:'Брюшко сбоку',note:'Замедлено в 8 раз',kind:'belly',pick:49},
   {cam:'close',a:35,b:75,speed:.25,title:'Подвод к мишени',note:'Замедлено в 4 раза',pick:52},
   {cam:'side',a:22,b:104,speed:1,title:'Повтор',note:'Обычный темп',pick:61}],
 tactic:[
   {cam:'tact16',a:0,b:128,speed:1,title:'Поле 16 м',note:'Обычный темп   /   исходный масштаб',pick:49},
   {cam:'tact32',a:0,b:128,speed:1,title:'Поле 32 м',note:'Обычный темп   /   исходный масштаб',pick:49},
   {cam:'tact16',a:32,b:76,speed:.25,title:'Поле 16 м',note:'Замедлено в 4 раза   /   фрагмент × 3',zoom:3,pick:49},
   {cam:'tact32',a:32,b:76,speed:.25,title:'Поле 32 м',note:'Замедлено в 4 раза   /   фрагмент × 6',zoom:6,pick:49},
   {cam:'tact16',a:0,b:128,speed:1,title:'',note:'',pick:56}]
};
function prepare(){
 const {renderer:r,asset,camera,joints,parts,world}=studio;
 const scene=asset.scene.parent;
 const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false,willReadFrequently:true});
 const source=r.domElement;c.width=1920;c.height=1080;
 const vec=()=>camera.position.clone();
 const paper='#fcf7e9',dark='#183735',bronze='#a34a24';
 const paint=(x,y,s,font,color=paper,align='left')=>{
   g.font=font;g.textAlign=align;g.fillStyle=color;g.fillText(s,x,y);
 };
 let last='';
 function pose(s,f,old,pair){
   const key=JSON.stringify([s.cam,s.kind,pair]);
   if(last!==key){
     studio.set({cam:s.cam,clip:'Dive',f,old,run:false,plain:true,angle:0,light:false,section:false});
     last=key;
   }else if(studio.state.old!==old)studio.set({old,f});
   else studio.seek(f);
   if(s.kind==='belly'||pair){
     const close=s.cam==='close',macro=s.kind==='belly';
     let target=joints.Thorax.localToWorld(vec().set(0,.15,-.119));
     let width=pair?.51:.83;
     if(macro){
       target=joints.Thorax.localToWorld(vec().set(0,.14,-.134));
       width=pair?.465:.69;
     }
     if(!macro&&!close){
       target=joints.Thorax.getWorldPosition(vec());target.y+=.074;target.z-=.03;
       width=1.04;
     }
     camera.left=-width/2;camera.right=width/2;
     camera.top=width*(pair?460/960:540/1920);camera.bottom=-camera.top;
     camera.position.copy(target).add(vec().set(-3.,macro?-.16:.25,macro?.025:.32));
     camera.lookAt(target);camera.updateProjectionMatrix();camera.updateMatrixWorld(true);
     r.render(scene,camera);
   }
   const obj=parts.Body;
   const tip=obj.applyBoneTransform(RAW.tip,vec().fromBufferAttribute(obj.geometry.attributes.position,RAW.tip))
     .applyMatrix4(obj.matrixWorld);
   const p=tip.clone().project(camera);
   const socket=joints.Sting.getWorldPosition(vec());
   return {tip:tip.toArray(),socket:socket.toArray(),uv:[(1+p.x)/2,(1-p.y)/2]};
 }
 function badge(s){
   if(!s.title)return;
   g.font='38px Georgia';const width=Math.ceil(g.measureText(s.title).width);
   g.font='500 21px Segoe UI';const w=Math.max(width,Math.ceil(g.measureText(s.note).width))+81;
   const plain=s.kind==='belly';
   g.save();
   if(plain)g.translate(0,875);
   g.fillStyle=plain?'rgba(250,245,232,.94)':'rgba(16,43,41,.93)';
   g.beginPath();g.roundRect(44,40,w,114,10);g.fill();
   g.fillStyle=plain?bronze:'#ecbb75';g.fillRect(66,62,4,68);
   paint(89,91,s.title,'38px Georgia',plain?dark:paper);
   paint(89,129,s.note,'500 21px Segoe UI',plain?bronze:'#edc585');
   g.restore();
 }
 window.shoot=(mode,s,f,png)=>{
   const pair=mode==='pair',poses=[];
   if(pair||s.zoom){
     g.fillStyle=paper;g.fillRect(0,0,1920,1080);
     g.fillStyle=dark;g.fillRect(0,0,1920,85);
     paint(48,56,s.title,'39px Georgia');
     paint(1872,54,s.note+'     /     кадр '+Number(f.toFixed(2)).toLocaleString('ru'),'24px Segoe UI','#f4ce91','right');
     paint(480,134,'15    /    Прежнее пике','35px Georgia',dark,'center');
     paint(1440,134,'16    /    Толчок брюшком','35px Georgia',dark,'center');
     for(let i=0;i<2;i++){
       poses.push(pose(s,f,!i,pair));
       if(s.zoom){
         const w=960/s.zoom,h=918/s.zoom;
         g.imageSmoothingEnabled=false;
         g.drawImage(source,960-w/2,540-Math.floor(h/2),w,h,i*960,155,960,918);
         g.imageSmoothingEnabled=true;
       }else g.drawImage(source,i*960,155,960,920);
     }
     g.fillStyle='#b9ac92';g.fillRect(959,98,2,977);
   }else{
     poses.push(pose(s,f,false,false));
     g.drawImage(source,0,0);
     badge(s);
   }
   return {poses,src:c.toDataURL(png?'image/png':'image/jpeg',.974).split(',')[1]};
 };
 window.visibility=(cam,f)=>{
   const get=old=>{
     const measured=pose({cam},f,old,false);
     world.group.visible=false;r.render(scene,camera);g.drawImage(source,0,0);
     const data=g.getImageData(700,300,520,480).data;
     world.group.visible=true;
     return {data,measured};
   };
   const a=get(true),b=get(false);
   let count=0,max=0;
   for(let i=0;i<a.data.length;i+=4){
     const delta=Math.max(...[0,1,2].map(k=>Math.abs(a.data[i+k]-b.data[i+k])));
     if(delta>=10)count++;
     max=Math.max(max,delta);
   }
   return {cam,f,count,max,displacement:Math.hypot((a.measured.uv[0]-b.measured.uv[0])*1920,(a.measured.uv[1]-b.measured.uv[1])*1080)};
 };
}
async function run(file,folder,mode){
 const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1920,height:1080}}),errors=[];
   p.on('pageerror',err=>{errors.push(err.message);console.error(err.message)});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
   await p.addStyleTag({content:'#field{position:fixed;inset:0;z-index:20;width:1920px;height:1080px}'});
   await p.waitForFunction(()=>studio.renderer.domElement.width===1920&&studio.renderer.domElement.height===1080);
   await p.evaluate(prepare);
   const sha=await p.evaluate(()=>RAW.sha);
   for(const kind of mode==='sheet'?Object.keys(shots):[mode]){
     const pair=kind==='pair';
     // For paired shots, render the actual 960 x 920 optical field in each panel.
     await p.evaluate(pair=>studio.renderer.setSize(pair?960:1920,pair?920:1080,false),pair);
     const rows=[];let n=0;
     for(const [index,s] of shots[kind].entries()){
       const next=async(f,png,name)=>{
         const result=await p.evaluate(a=>window.shoot(...a),[kind,s,f,png]);
         save(name,Buffer.from(result.src,'base64'));
         rows.push({f,index,poses:result.poses});
       };
       if(mode==='sheet'){
         await next(s.pick,true,kind+index+'.png');
         if(kind==='pair'&&index===1)for(const fr of [40,51,53,56,61,67])await next(fr,true,'phase'+fr+'.png');
         continue;
       }
       s.start=n;
       for(let j=0;j<=(s.b-s.a)/s.speed;j++)
         await next(s.a+j*s.speed,false,String(n++).padStart(4,'0')+'.jpg');
       s.end=n-1;console.log(kind,index,n);
     }
     if(mode!=='sheet')save('cuts.json',JSON.stringify(shots[kind],null,2));
     save(kind+'.json',JSON.stringify({sha,rows}));
   }
   if(mode==='sheet'){
     const measurements=[];
     for(const cam of ['tact16','tact32'])for(let f=32;f<=76;f++){
       const val=await p.evaluate(args=>window.visibility(...args),[cam,f]);
       measurements.push(val);
     }
     save('visibility.json',JSON.stringify(measurements,null,2));
     for(const cam of ['tact16','tact32']){
       const items=measurements.filter(v=>v.cam===cam);
       console.log(cam,'most changed',items.sort((a,b)=>b.count-a.count)[0],'49',items.find(s=>s.f===49));
       assert(items.find(s=>s.f===56).count===0);
     }
   }
   assert.deepEqual(errors,[]);
 }finally{await browser.close()}
}
run(...process.argv.slice(2)).catch(err=>{console.error(err);process.exitCode=1});

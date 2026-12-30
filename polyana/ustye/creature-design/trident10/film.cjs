// Capture the same offline WebGL scene at 60 fps. No retiming of video files.
const fs=require('node:fs'),path=require('node:path');
module.exports=async(p,folder,mode)=>{
 const save=(n,x)=>fs.writeFileSync(path.join(folder,n),x,{flag:'wx'});
 await p.setViewportSize({width:1920,height:1080});
 await p.addStyleTag({content:'#field{position:fixed;inset:0;z-index:20;width:1920px;height:1080px}'});
 await p.waitForFunction(()=>studio.renderer.domElement.width===1920&&studio.renderer.domElement.height===1080);
 const cuts=[
   {cam:'wide',clip:'All',a:0,b:356,speed:1,head:'',note:'',lead:12,tail:0},
   {cam:'follow',clip:'All',a:0,b:176,speed:1,head:'Отрыв и зависание',note:'Обычный темп'},
   {cam:'front',clip:'Hover',a:8,b:48,speed:.25,head:'Взмах крупно',note:'В 4 раза медленнее'},
   {cam:'attack',clip:'Dive',a:0,b:128,speed:.5,head:'Переход в пике',note:'Вдвое медленнее'},
   {cam:'strike',clip:'Dive',a:37,b:73,speed:.25,head:'Удар жалом',note:'В 4 раза медленнее',pause:56},
   {cam:'high',clip:'All',a:174,b:356,speed:1,head:'Выход в сторону',note:'Обычный темп',light:true},
   {cam:'wide',clip:'Dive',a:0,b:128,speed:1,head:'Возврат в зависание',note:'Обычный темп',trail:true}
 ];
 await p.evaluate(()=>{
   const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
   c.width=1920;c.height=1080;
   window.draw=(s,f,png)=>{
     studio.seek(f);
     g.drawImage(studio.renderer.domElement,0,0);
     if(s.head){
       g.font='36px Georgia';
       const w=Math.ceil(g.measureText(s.head).width)+54;
       g.fillStyle='rgba(16,44,43,.9)';
       g.beginPath();g.roundRect(42,40,w,108,10);g.fill();
       g.fillStyle='#fffbec';g.fillText(s.head,68,88);
       g.fillStyle='#efcf94';g.font='600 20px Segoe UI';g.fillText(s.note,68,126);
     }
     return c.toDataURL(png?'image/png':'image/jpeg',.962).split(',')[1];
   };
 });
 const init=s=>p.evaluate(s=>studio.set({cam:s.cam,clip:s.clip,f:s.a,angle:s.angle||0,run:false,plain:true,
     light:!!s.light,trail:!!s.trail}),s);
 const capture=async (s,f,png=false)=>{
   const data=await p.evaluate(args=>window.draw(...args),[s,f,png]);
   return Buffer.from(data,'base64');
 };
 if(mode==='sheet'){
   const frames=[262,80,40,38,56,271,72];
   for(const [i,s] of cuts.entries()){await init(s);save('Cut'+i+'.png',await capture(s,frames[i],true))}
   const s={cam:'follow',clip:'Hover',a:0};
   await init(s);save('Preview.png',await capture(s,32,true));
   return;
 }
 if(mode==='scale'){
   for(const span of [16,32])for(const angle of [0,90,180,270])for(const light of [false,true]){
     const s={cam:'tact'+span,clip:'Dive',a:0,angle,light};
     await init(s);
     for(const f of [0,35,56])save([span,angle,+light,f].join('-')+'.png',await capture(s,f,true));
   }
   return;
 }
 if(mode==='tactic'){
   cuts.splice(0,cuts.length,{cam:'tact16',clip:'All',a:0,b:356,speed:1,lead:8,tail:0},
                  {cam:'tact32',clip:'All',a:166,b:356,speed:1,lead:0,tail:6});
 }
 let count=0;
 for(const [i,s] of cuts.entries()){
   await init(s);s.start=count;
   if(s.trail)await p.evaluate(()=>studio.set({plain:false,trail:true}));
   for(let j=0;j<=(s.b-s.a)/s.speed;j++){
     const f=s.a+j*s.speed,buf=await capture(s,f);
     const copies=1+(j===0?(s.lead||0):0)+(f===s.b?(s.tail||0):0)+(f===s.pause?18:0);
     for(let q=0;q<copies;q++)save(String(count++).padStart(4,'0')+'.jpg',buf);
   }
   s.end=count-1;console.log(i,s.cam,count);
 }
 save('cuts.json',JSON.stringify(cuts,null,2));
};

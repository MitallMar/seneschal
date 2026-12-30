// Use the very GLB embedded in the delivered offline viewer for the reel and stills.
const fs=require('node:fs'),path=require('node:path');
module.exports=async(p,folder,mode)=>{
 const save=(n,data)=>fs.writeFileSync(path.join(folder,n),data,{flag:'wx'});
 await p.setViewportSize({width:1600,height:960});
 await p.addStyleTag({content:'#field{width:1280px;height:930px;position:fixed;inset:0;z-index:10}'});
 await p.waitForFunction(()=>studio.renderer.domElement.width===1280&&studio.renderer.domElement.height===930);
 await p.evaluate(()=>{
   const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
   c.width=1600;c.height=960;
   const bg=g.createRadialGradient(800,425,0,800,440,970);
   bg.addColorStop(0,'#fffdf4');bg.addColorStop(1,'#eae3d3');
   function title(text,x,y,font,color='#183c3b',align='left'){
     g.font=font;g.textAlign=align;g.fillStyle=color;g.fillText(text,x,y);
   }
   window.draw=(s,f,n,progress,savePng)=>{
     g.fillStyle=bg;g.fillRect(0,0,c.width,c.height);
     function model(cam,clip,mid,width,lid,bones){
       studio.set({cam,clip,lid,bones,f,run:false});
       if(cam==='head'){
         const q=studio.camera;q.position.set(.13,-.04,2.4);q.lookAt(0,0,.1);q.zoom=.74;q.updateProjectionMatrix();studio.seek(f);
       }
       const h=width*930/1280;
       g.drawImage(studio.renderer.domElement,mid-width/2,480-h/2,width,h);
     }
     if(s.pair){
       g.fillStyle='#cec4ae';g.fillRect(800,164,1,602);
       model(s.cam,s.clip,404,916,s.lid,s.bones);
       model(s.pairCam||s.cam,s.pair,1196,916,s.lid,s.bones);
       title(s.first,405,807,'29px Georgia','#21433e','center');
       title(s.second,1195,807,'29px Georgia','#21433e','center');
     }else{
       model(s.cam,s.clip,800,s.w||1270,s.lid,s.bones);
     }
     title('У С Т Ь Е     /     П И К И Р О В Щ И К    M 4',48,49,'600 18px Segoe UI','#99441f');
     title(s.head,46,109,'43px Georgia');
     title(String(n+1).padStart(2,'0')+'   /   07',1545,57,'25px Georgia','#775332','right');
     title(s.note,48,901,'25px Segoe UI','#334645');
     title(s.speed===1?'Обычный темп':'Вдвое медленнее',1549,901,'22px Segoe UI','#775332','right');
     g.fillStyle='#d5ccba';g.fillRect(48,929,1503,3);
     g.fillStyle='#ac5227';g.fillRect(48,929,1503*progress,3);
     return c.toDataURL(savePng?'image/png':'image/jpeg',.965).split(',')[1];
   };
 });
 const shots=[
 {head:'Трезубец',note:'Удлинённая форма. Пробный взмах и возвращение в покой.',cam:'home',clip:'Unfurl',a:0,b:216,speed:1,lid:'full',bones:'none',w:1270},
 {head:'Две складки',note:'Надкрылья скрыты. Три жилки сходятся, острия уходят назад.',cam:'top',clip:'Unfurl',a:103,b:188,speed:.5,lid:'off',bones:'vein',w:1200},
 {head:'Под надкрыльем',note:'Одна створка снята, чтобы показать укладку перепонки.',cam:'top',clip:'Unfurl',a:134,b:216,speed:.5,lid:'one',bones:'none',w:1200},
 {head:'Раздельное раскрытие',note:'Стороны указаны для самого Пикировщика.',cam:'front',clip:'Left',pair:'Right',first:'Левое крыло',second:'Правое крыло',a:0,b:216,speed:1,lid:'full',bones:'none'},
 {head:'Охрана',note:'Голова поворачивается, жвалы расходятся, брюшко выносит жало.',cam:'head',clip:'Guard',pair:'Guard',pairCam:'side',first:'Жвалы и глаза',second:'Жало и крючки',a:0,b:156,speed:.5,lid:'full',bones:'none'},
 {head:'Шесть крючков',note:'Вид снизу. Общая ось тела и отдельные цепи трёх пар лап.',cam:'belly',clip:'Guard',a:0,b:156,speed:1,lid:'full',bones:'body',w:1210},
 {head:'Парные цепи',note:'Прозрачные надкрылья. Бирюзовые линии ведут к остриям, розовые управляют складками и краями.',cam:'home',clip:'Unfurl',a:0,b:216,speed:1,lid:'ghost',bones:'wing',w:1270}];
 const capture=async (i,f,progress,png)=>Buffer.from(await p.evaluate(args=>window.draw(...args),[shots[i],f,i,progress,png]),'base64');
 if(mode==='sheet'){
   for(const [i,f] of [82,115,175,82,66,79,85].entries()){
     save('Shot'+(i+1)+'.png',await capture(i,f,.5,true));
   }
   return;
 }
 let count=0;
 for(const [index,s] of shots.entries()){
   const n=(s.b-s.a)/(s.speed*2);
   s.start=count;s.lead=index===0?10:4;s.tail=12;
   for(let j=0;j<=n;j++){
     const f=s.a+j*s.speed*2;
     const jpg=await capture(index,f,j/n,false);
     let times=1+(j===0?s.lead:0)+(j===n?s.tail:0);
     while(times-->0)save(String(count++).padStart(4,'0')+'.jpg',jpg);
   }
   s.end=count-1;console.log(s.head,count);
 }
 save('cuts.json',JSON.stringify(shots,null,2));
};

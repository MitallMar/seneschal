// Deliver one 60 Hz video so the two beats are always compared in sync.
module.exports=async(pages,save)=>{
 const [old,now]=pages;
 await now.evaluate(()=>{
   const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
   c.width=1920;c.height=1080;
   const title=(t,x,y,size,color,face='Georgia')=>{
     g.font=size+'px '+face;g.fillStyle=color;g.textAlign='center';g.fillText(t,x,y);
   };
   const img=new Image();
   window.two=async(frame,mode,left)=>{
     studio.seek(frame);
     img.src=left;await img.decode();
     g.fillStyle='#153633';g.fillRect(0,0,c.width,c.height);
     g.drawImage(img,0,124);g.drawImage(studio.renderer.domElement,960,124);
     g.fillStyle='#987e53';g.fillRect(959,0,2,984);
     for(const i of [0,1]){
       let x=480+i*960;
       title(i?'Н О В А Я    /    1 1':'П Р Е Ж Н Я Я    /    1 0',x,40,19,'#e5bf7d','Segoe UI');
       title(i?'10 взмахов в секунду':'7,5 взмаха в секунду',x,94,44,'#fff8e6');
     }
     title(mode===2?'Замедлено в 4 раза':'Обычный темп',320,1042,30,'#fff7e2');
     title(['Спереди','В три четверти','Спереди'][mode],960,1042,26,'#d7c498','Segoe UI');
     title('Цикл зависания  ·  2,4 с',1600,1042,26,'#fff8e6','Segoe UI');
     return c.toDataURL('image/jpeg',.962).split(',')[1];
   };
 });
 let count=0;const cuts=[];
 for(let mode=0;mode<3;mode++){
   const cam=mode===1?'follow':'front',start=count;
   for(const p of pages)await p.evaluate(cam=>studio.set({cam,clip:'Hover',f:0,run:false,plain:true}),cam);
   const speed=mode===2?.25:1;
   for(let i=0;i<144;i++){
     const f=i*speed;
     const a=await old.evaluate(q=>{studio.seek(q);return studio.renderer.domElement.toDataURL('image/jpeg',.989)},f);
     const jpg=Buffer.from(await now.evaluate(args=>window.two(...args),[f,mode,a]),'base64');
     save(String(count++).padStart(4,'0')+'.jpg',jpg);
   }
   cuts.push({cam,clip:'Hover',speed,start,end:count-1,a:0,b:143*speed});
   console.log(mode,cam,count);
 }
 save('cuts.json',JSON.stringify(cuts,null,2));
};

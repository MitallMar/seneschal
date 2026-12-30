// Capture the same offline study that the viewer can pause and rotate.
const fs=require('node:fs'),path=require('node:path');
module.exports=async(p,folder,mode)=>{
 await p.setViewportSize({width:900,height:750});
 await p.addStyleTag({content:'#field{width:900px;height:750px;position:fixed;inset:0;z-index:10}'});
 await p.waitForFunction(()=>study.renderer.domElement.width===900);
 await p.evaluate(()=>{
   const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
   c.width=1600;c.height=960;
   const bg=g.createRadialGradient(800,490,30,800,490,930);
   bg.addColorStop(0,'#fffdf4');bg.addColorStop(1,'#eee5d3');
   function title(text,x,y,font,color='#183c3b',align='left'){
     g.font=font;g.textAlign=align;g.fillStyle=color;g.fillText(text,x,y);
   }
   window.drawPair=(cam,lid,t,head,sub,zoom=1)=>{
     g.fillStyle=bg;g.fillRect(0,0,c.width,c.height);
     g.fillStyle='#d3c8b3';g.fillRect(800,137,1,689);
     title('У С Т Ь Е     /     П И К И Р О В Щ И К   M 4',48,45,'600 18px Segoe UI','#99441f');
     title(head,46,103,'43px Georgia');
     title(sub,1550,96,'24px Segoe UI','#635a4c','right');
     for(let i=0;i<2;i++){
       const len=i?368:308;
       study.seek({cam,lid,t,len});
       const w=790*zoom,h=w*750/900,mid=400+i*800;
       g.drawImage(study.renderer.domElement,mid-w/2,480-h/2,w,h);
       title(i?'Удлинённая спинка':'Исходный корпус',mid,866,'34px Georgia','#183c3b','center');
       title(i?'Тело 61 см   ·   Главная жилка 36,8 см':'Тело 55 см   ·   Главная жилка 30,8 см',mid,908,'23px Segoe UI','#775332','center');
     }
     g.fillStyle='#d6cbb6';g.fillRect(48,942,1504,3);
     g.fillStyle='#ad5124';g.fillRect(48,942,1504*t,3);
     return c.toDataURL('image/jpeg',.965).split(',')[1];
   };
 });
 const shots=[
   ['front','full',0,1,108,'Пробный взмах','Обычный темп',1.04],
   ['home','full',.055,.966,157,'Вынос и возврат','Замедлено в 1,6 раза',1.04],
   ['top','off',.35,.88,148,'Складывание без перегиба','Надкрылья скрыты  ·  Замедлено в 2,6 раза',1.05],
   ['top','one',.60,.986,102,'Укладка вдоль спины','Одно надкрылье скрыто  ·  Замедлено в 2,4 раза',1.05],
 ];
 const shot=async([cam,lid,a,b,n,head,sub,zoom],t)=>Buffer.from(await p.evaluate(args=>window.drawPair(...args),[cam,lid,t,head,sub,zoom]),'base64');
 const write=(file,b)=>fs.writeFileSync(path.join(folder,file),b,{flag:'wx'});
 if(mode==='sheet'){
   for(const [name,index,t] of [['Front',0,.394],['Rest',1,.02],['Span',2,.548],['Nest',3,.926]]){
     const s=shots[index].slice();s[5]={Front:'Пробный взмах',Rest:'Покой',Span:'Общая перепонка',Nest:'Крыло в пазу'}[name];
     s[6]=index<2?'Одинаковый масштаб':index===2?'Надкрылья скрыты':'Одно надкрылье скрыто';
     write(name+'.jpg',await shot(s,t));
   }
   return;
 }
 let count=0;const report=[];
 for(const s of shots){
   const [cam,lid,a,b,n,head]=s,start=count;
   for(let i=0;i<=n;i++){
     const t=a+(b-a)*i/n;
     const jpg=await shot(s,t);
     let hold=i===n?13:1;
     if(cam==='front'&&i===0)hold+=8;
     if(cam==='top'&&lid==='off'&&i===0)hold+=9;
     while(hold-->0)write(String(count++).padStart(4,'0')+'.jpg',jpg);
   }
   report.push({cam,lid,head,a,b,n,start,end:count-1});console.log(head,count);
 }
 write('cuts.json',JSON.stringify(report,null,2));
};

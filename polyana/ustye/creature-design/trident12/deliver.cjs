// Capture the shader comparison directly from one model and one camera.
const assert=require('node:assert/strict');
module.exports=async(p,snap,save,mode)=>{
 const still=async(file,opts,w,h,foot)=>{
   const data=await p.evaluate(({opts,w,h,foot})=>{
      const c=document.createElement('canvas');c.width=w;c.height=h;
      studio.set(opts);studio.compose(c,{page:true,...foot});
      return c.toDataURL('image/png').split(',')[1];
   },{opts,w,h,foot});
   save(file+'.png',Buffer.from(data,'base64'));
 };
 if(mode==='sheet'){
   const base={skin:-1,pose:-1,cam:'hero',zoom:1,cave:false};
   await still('Sheet',base,2160,1650,{});
   await still('Front',{...base,cam:'front'},2160,1650,{title:'Пикировщик   ·   вид спереди'});
   await still('Dusk',{...base,cave:true,cam:'',el:.59,az:-.65},2160,1650,{title:'Пикировщик   ·   в сумерках'});
   await still('Rest',{...base,pose:0,cam:'',az:.79,el:.72},2400,1050,
     {title:'Панцирь в покое',noLabel:true,footer:'Одинаковый ракурс и освещение. Положение надкрылий в покое.'});
   await still('Spread',{...base,pose:1,cam:'',az:.21,el:.29},2400,1050,
     {title:'Крылья раскрыты',noLabel:true,footer:'Один кадр зависания. Цвет перепонки у всех трёх вариантов одинаковый.'});
   return;
 }
 if(mode==='film'){
   await p.evaluate(()=>{
     const c=document.createElement('canvas');c.width=1920;c.height=1000;
     const c2=document.createElement('canvas');c2.width=1920;c2.height=1080;
     const g=c2.getContext('2d',{alpha:false});
     window.frame=(i,k)=>{
       const t=i/143;
       const opt=studio.state;
       opt.pose=k;opt.skin=-1;opt.cam='';
       opt.az=-1.24+2.48*(.5-.5*Math.cos(t*Math.PI));
       opt.el=(k?.22:.36)+(k?.32:.47)*Math.sin(t*Math.PI);
       opt.cave=false;opt.zoom=k?1.02:1.17;
       studio.compose(c,{page:true,spin:true,noLabel:true,title:k?'Крылья раскрыты':'Панцирь в покое',footer:''});
       g.fillStyle='#153633';g.fillRect(0,0,1920,1080);
       g.drawImage(c,0,0,1920,941,0,0,1920,941);
       g.fillStyle='#faf5e8';g.fillRect(0,940,1920,26);
       g.fillStyle='#f9ebce';g.font='32px Georgia';g.textAlign='center';
       g.fillText(k?'02    /    Раскрытые надкрылья':'01    /    Закрытые надкрылья',960,1035);
       return c2.toDataURL('image/jpeg',.965).split(',')[1];
     };
   });
   for(let k=0;k<2;k++){
     for(let i=0;i<144;i++){
       const jpg=await p.evaluate(([i,k])=>window.frame(i,k),[i,k]);
       save(String(144*k+i).padStart(4,'0')+'.jpg',Buffer.from(jpg,'base64'));
     }
     console.log('Pose',k,144);
   }
   return;
 }
 const get=k=>p.evaluate(k=>studio.state[k],k);
 for(const key of ['skin','pose','cam']){
   for(const b of await p.locator('[data-'+key+']').all()){
     await b.click();assert.equal(String(await get(key)),await b.getAttribute('data-'+key));
   }
 }
 await p.click('#reset');await p.click('#cave');assert(await get('cave'));await p.click('#cave');
 await p.click('#rotate');const az=await get('az');await p.waitForFunction(a=>studio.state.az>a+.04,az);await p.click('#rotate');
 assert(!await get('rotate'));await p.click('#reset');
 await p.mouse.move(400,370);await p.mouse.down();await p.mouse.move(520,319);await p.mouse.up();
 assert(Math.abs(await get('az')-.54)>.1);
 await p.mouse.wheel(0,-95);await p.waitForFunction(()=>studio.state.zoom>1);
 await p.click('#reset');
 const test=await p.evaluate(()=>{
   const {parts,changed,render,frame,pose,skeleton}=studio;
   const check={changed:changed.map(m=>m.userData.label),views:[]};
   for(const k of [0,1]){
     const view=frame(.54,.51);
     for(const skin of [0,1,2,3]){
       render(skin,k,720,720,view);
       const result={k,skin,points:{},mats:{}};
       for(const [label,m] of Object.entries(parts)){
         const a=m.geometry.attributes.position;
         result.points[label]=[0,Math.floor(a.count*.3),Math.floor(a.count*.65),a.count-1].map(i=>
           m.applyBoneTransform(i,m.position.clone().fromBufferAttribute(a,i)).toArray());
         result.mats[label]=m.material.id;
       }
       check.views.push(result);
     }
   }
   return check;
 });
 for(const q of test.views){
   const ref=test.views.find(a=>!a.skin&&a.k===q.k);
   assert.deepEqual(ref.points,q.points);
   const changed=Object.keys(q.mats).filter(k=>q.mats[k]!==ref.mats[k]);
   assert.deepEqual(changed.sort(),q.skin?test.changed.slice().sort():[]);
 }
 save('checks.json',JSON.stringify(test));
 await p.click('#reset');
 for(const [width,height] of [[1440,900],[1366,768],[390,844]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(300);
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await snap('size'+width)
 }
 console.log('Views, reset, light, zoom and 8 pose/material checks OK');
};

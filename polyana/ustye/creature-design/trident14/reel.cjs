// Film the portable model in the same viewer, including fractional poses for slow motion.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
const shots=[
 {cam:'shell',clip:'All',a:0,b:227,speed:1,lead:25,head:'В2  ·  Сколы',note:'Зависание   /   10 взмахов в секунду',pick:96},
 {cam:'wide',clip:'Dive',a:0,b:128,speed:1,head:'Пикирование',note:'Вся траектория   /   обычный темп',pick:42},
 {cam:'shell',clip:'Hover',a:22,b:76,speed:.25,angle:8,turn:-80,head:'Надкрылья',note:'Замедлено в 4 раза',pick:49},
 {cam:'follow',clip:'Dive',a:0,b:128,speed:.5,angle:5,head:'Бросок',note:'Замедлено в 2 раза',pick:35},
 {cam:'strike',clip:'Dive',a:29,b:80,speed:.25,pause:56,head:'Укол',note:'Замедлено в 4 раза   /   пауза при касании',pick:56},
 {cam:'shell',clip:'Dive',a:0,b:128,speed:.5,angle:23,light:true,head:'В сумерках',note:'Замедлено в 2 раза',pick:39},
 {cam:'wide',clip:'Dive',a:0,b:128,speed:1,tail:21,head:'',note:'',pick:77}
];
async function run(file,folder,mode){
 const save=(name,data)=>fs.writeFileSync(path.join(folder,name),data,{flag:'wx'});
 fs.mkdirSync(folder);
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
   args:['--disable-background-networking','--enable-unsafe-swiftshader']});
 try{
   const p=await browser.newPage({viewport:{width:1920,height:1080}}),errors=[];
   p.on('pageerror',e=>{errors.push(e.message);console.error(e)});
   p.on('console',m=>{if(m.type()==='error')errors.push(m.text())});
   p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
   await p.addStyleTag({content:'#field{position:fixed;inset:0;z-index:20;width:1920px;height:1080px}'});
   await p.waitForFunction(()=>studio.renderer.domElement.width===1920&&studio.renderer.domElement.height===1080);
   await p.evaluate(()=>{
     const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
     c.width=1920;c.height=1080;
     const view=studio.renderer.domElement;
     window.shoot=(s,f,png,label)=>{
       if(s.turn){
         const yaw=s.angle+s.turn*(.5-.5*Math.cos(Math.PI*(f-s.a)/(s.b-s.a)));
         studio.set({cam:s.cam,f,angle:yaw});
       }else studio.seek(f);
       g.drawImage(view,0,0);
       if(label&&s.head){
         g.save();
         if(s.cam==='strike'||s.cam==='wide')g.translate(0,875);
         const dark=s.cam!=='shell'||s.light;
         if(s.cam!=='shell'){
           g.fillStyle='rgba(16,39,39,.92)';
           g.font='500 20px Segoe UI';
           const width=Math.max(326,Math.ceil(g.measureText(s.note).width)+83);
           g.beginPath();g.roundRect(45,42,width,116,8);g.fill();
         }
         g.fillStyle=dark?'#edb573':'#b95325';g.fillRect(69,66,4,64);
         g.font='39px Georgia';g.fillStyle=dark?'#fff9ee':'#193938';
         g.fillText(s.head,93,94);
         g.font='500 20px Segoe UI';g.fillStyle=dark?'#efce9e':'#8c431d';
         g.fillText(s.note,93,131);
         g.restore();
       }
       return c.toDataURL(png?'image/png':'image/jpeg',.974).split(',')[1];
     };
     window.limits=()=>{
       const pos=studio.camera.position.clone(),bounds=[1,1,-1,-1];
       for(const mesh of Object.values(studio.parts)){
         const a=mesh.geometry.attributes.position;
         for(let i=0;i<a.count;i+=19){
           mesh.applyBoneTransform(i,pos.fromBufferAttribute(a,i)).applyMatrix4(mesh.matrixWorld).project(studio.camera);
           bounds[0]=Math.min(bounds[0],pos.x);bounds[1]=Math.min(bounds[1],pos.y);
           bounds[2]=Math.max(bounds[2],pos.x);bounds[3]=Math.max(bounds[3],pos.y);
         }
       }
       return bounds;
     };
   });
   const capture=async (s,f,png,label=true)=>Buffer.from(await p.evaluate(args=>window.shoot(...args),[s,f,png,label]),'base64');
   let count=0;
   for(const [i,s] of shots.entries()){
     await p.evaluate(s=>studio.set({cam:s.cam,clip:s.clip,f:s.a,angle:s.angle||0,run:false,plain:true,
                                    light:!!s.light,trail:false}),s);
     if(mode==='sheet'){
       save('Cut'+i+'.png',await capture(s,s.pick,true));
       if(i===0)save('Preview.png',await capture(s,120,true,false));
       if(i===4)save('Strike.png',await capture(s,56,true,false));
       let worst=[0],hits=0;
       for(let f=s.a;f<=s.b;f++){
         const lim=await p.evaluate(([s,f])=>{
           if(s.turn)studio.set({cam:s.cam,f,angle:s.angle+s.turn*(.5-.5*Math.cos(Math.PI*(f-s.a)/(s.b-s.a)))});
           else studio.seek(f);
           return window.limits();
         },[s,f]);
         const b=Math.max(...lim.map(Math.abs));
         const left=(lim[0]+1)*960,top=(1-lim[3])*540,bottom=(1-lim[1])*540;
         if(s.head&&left<(s.cam==='shell'?444:535)&&(['strike','wide'].includes(s.cam)?bottom>917:top<158))hits++;
         if(b>worst[0])worst=[b,f,lim];
       }
       console.log(i,'bounds',JSON.stringify(worst),'near label',hits);s.worst=worst;
       if(i===4)save('Entry.png',await capture(s,45,true));
       continue;
     }
     assert.equal(mode,'film');
     s.start=count;
     for(let j=0;j<=(s.b-s.a)/s.speed;j++){
       const f=s.a+j*s.speed,buf=await capture(s,f,false);
       const copies=1+(j===0?(s.lead||0):0)+(f===s.b?(s.tail||0):0)+(f===s.pause?18:0);
       for(let q=0;q<copies;q++)save(String(count++).padStart(4,'0')+'.jpg',buf);
     }
     s.end=count-1;console.log(i,s.cam,count);
   }
   assert.deepEqual(errors,[]);
   save('cuts.json',JSON.stringify(shots,null,2));
 }finally{await browser.close()}
}
run(...process.argv.slice(2)).catch(err=>{console.error(err);process.exitCode=1});

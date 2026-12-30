// The two arrows denote a geometric direction and a last-frame displacement, not forces.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
async function diagram(file,data,out){
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,args:['--disable-background-networking']});
 try{
   const p=await browser.newPage({viewport:{width:880,height:720}});
   await p.goto(pathToFileURL(path.resolve(file)).href);
   await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:35000});
   const png=await p.evaluate(report=>{
     if(report.sha!==RAW.sha)throw Error('Different model');
     const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
     c.width=1760;c.height=1060;
     const dark='#173634',paper='#faf5e8',warm='#ae421b',teal='#00726a',line='#cabea6';
     const text=(x,y,s,font,color=dark,align='left')=>{
       g.font=font;g.textAlign=align;g.fillStyle=color;g.fillText(s,x,y);
     };
     const {renderer:r,joints,camera,asset,parts}=studio;
     r.setSize(880,720,false);
     studio.set({cam:'shell',clip:'Dive',f:56,run:false,plain:true});
     const ob=parts.Body,s=asset.scene.parent;
     const tip=ob.applyBoneTransform(25099,ob.position.clone().fromBufferAttribute(ob.geometry.attributes.position,25099)).applyMatrix4(ob.matrixWorld);
     g.fillStyle=paper;g.fillRect(0,0,c.width,c.height);
     g.fillStyle=dark;g.fillRect(0,0,c.width,100);
     text(49,67,'Пикировщик   /   куда направлен укол','46px Georgia',paper);
     text(1710,62,'ТРЕЗУБЕЦ 14     •     КАДР 56     /     ГОЛОВА ВПРАВО  →','22px Segoe UI','#f3d09b','right');
     for(let i=0;i<2;i++){
       const target=tip.clone(),width=i?.191:1.027;
       target.y+=i?.024:.345;target.z-=i?.002:.124;
       camera.left=-width/2;camera.right=width/2;camera.top=width*360/880;camera.bottom=-camera.top;
       camera.position.copy(target);camera.position.x-=3;
       camera.lookAt(target);camera.updateProjectionMatrix();camera.updateMatrixWorld(true);
       r.render(s,camera);
       const pix=tip.clone().project(camera),x=440*(1+pix.x),y=360*(1-pix.y);
       g.save();g.translate(i*880,105);
       g.drawImage(r.domElement,0,0);
       g.strokeStyle=line;g.lineWidth=2;g.beginPath();g.moveTo(35,y+1);g.lineTo(845,y+1);g.stroke();
       if(!i){
         g.strokeStyle=warm;g.lineWidth=3;g.beginPath();g.arc(x,y-38,67,0,2*Math.PI);g.stroke();
         text(42,y+32,'поверхность мишени','20px Segoe UI','#726554');
       }else{
         const dir=report.Dive;
         g.strokeStyle='#756f64';g.setLineDash([6,8]);g.lineWidth=2;
         g.beginPath();g.moveTo(x,y);g.lineTo(x,y+212);g.stroke();g.setLineDash([]);
         function arrow(a,len,color){
           g.save();g.translate(x,y);g.rotate(-a*Math.PI/180);
           g.lineWidth=7;g.strokeStyle=color;g.fillStyle=color;g.beginPath();g.moveTo(0,0);g.lineTo(0,len-13);g.stroke();
           g.beginPath();g.moveTo(0,len);g.lineTo(-11,len-23);g.lineTo(11,len-23);g.fill();g.restore();
         }
         arrow(dir.tipAngles[1],206,warm);arrow(dir.motion,230,teal);
         g.fillStyle=dark;g.beginPath();g.arc(x,y,7,0,2*Math.PI);g.fill();
         text(303,y+139,'остриё','600 25px Segoe UI',warm,'right');
         text(614,y+118,'ход кончика','600 25px Segoe UI',teal,'center');
       }
       g.restore();
     }
     g.fillStyle=line;g.fillRect(879,119,2,690);g.fillRect(47,829,1666,2);
     text(49,889,'Ось жала почти вертикальна','35px Georgia');
     text(49,937,'В пике брюшко подано под голову.','26px Segoe UI');
     text(49,976,'Касание приходится на самый кончик.','26px Segoe UI');
     text(921,889,'Кончик смотрит назад, но идёт вперёд','35px Georgia');
     text(921,937,'Загиб у острия — около 36° назад от вертикали.','26px Segoe UI',warm);
     text(921,976,'За последний кадр — 6,2 мм вперёд и 2,3 мм вниз.','26px Segoe UI',teal);
     text(49,1031,'Вид сбоку   /   Стрелки показывают направления в проекции. Длина стрелок условна.','21px Segoe UI','#726554');
     return c.toDataURL('image/png').split(',')[1];
   },JSON.parse(fs.readFileSync(data,'utf8'))[0]);
   fs.writeFileSync(out,Buffer.from(png,'base64'),{flag:'wx'});
 }finally{await browser.close()}
}
diagram(...process.argv.slice(2)).catch(e=>{console.error(e);process.exitCode=1});

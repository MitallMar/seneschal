// Side by side at native resolution on the same plain background.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path');
async function plate(folder,dest){
 const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,args:['--disable-background-networking']});
 try{
   const p=await browser.newPage();
   const shots=['Rest0','Rest1','Spread0','Spread1'].map(name=>fs.readFileSync(path.join(folder,name+'.png')).toString('base64'));
   const url=await p.evaluate(async frames=>{
     const c=document.createElement('canvas'),g=c.getContext('2d',{alpha:false});
     c.width=2200;c.height=1980;
     g.fillStyle='#faf5e8';g.fillRect(0,0,c.width,c.height);
     g.fillStyle='#193938';g.font='46px Georgia';g.fillText('Пикировщик   /   В2 «Сколы»',56,70);
     g.textAlign='right';g.fillStyle='#94461b';g.font='25px Segoe UI';
     g.fillText('М4     •     ПОКОЙ И ЗАВИСАНИЕ',2140,65);
     g.fillStyle='#d3c5af';g.fillRect(54,101,2092,2);g.fillRect(1100,125,1,1816);g.fillRect(54,1051,2092,1);
     g.textAlign='center';g.fillStyle='#193938';g.font='36px Georgia';
     g.fillText('Примерка    /    Трезубец 13',550,157);
     g.fillText('Материал GLB    /    Трезубец 14',1650,157);
     for(const [i,src] of frames.entries()){
       const im=new Image();im.src='data:image/png;base64,'+src;await im.decode();
       g.drawImage(im,1100*(i%2),162+895*Math.floor(i/2));
     }
     return c.toDataURL('image/png').split(',')[1];
   },shots);
   fs.writeFileSync(dest,Buffer.from(url,'base64'),{flag:'wx'});
 }finally{await browser.close()}
}
plate(...process.argv.slice(2)).catch(err=>{console.error(err);process.exitCode=1});

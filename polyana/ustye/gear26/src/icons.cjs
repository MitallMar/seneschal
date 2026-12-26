// Resolutions of one transparent texture. Keep the master and the original aspect ratio.
const path=require('node:path'),fs=require('node:fs');
const {chromium}=require(process.env.PW_CORE||'C:/Polyana/_work/Ustye/Gear26/view/node_modules/playwright-core');
const root=process.argv[2]||'C:/Polyana/Dolya/art/Gear26/icons';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio']});
 try{
  const page=await browser.newPage();
  const totals={};
  for(const size of [64,128,256,512]){
   const dir=path.join(root,String(size));fs.mkdirSync(dir,{recursive:true});totals[size]=0;
   for(const name of ['E02','E11','E37','E21','EQ34']){
    const source=fs.readFileSync(path.join(root,name+'.png')).toString('base64');
    const data=await page.evaluate(async({source,size})=>{
     const image=new Image();image.src='data:image/png;base64,'+source;await image.decode();
     const canvas=document.createElement('canvas');canvas.width=canvas.height=size;
     const c=canvas.getContext('2d');c.imageSmoothingEnabled=true;c.imageSmoothingQuality='high';
     const k=size/Math.max(image.width,image.height);
     c.drawImage(image,(size-image.width*k)/2,(size-image.height*k)/2,image.width*k,image.height*k);
     return canvas.toDataURL('image/png').split(',')[1];
    },{source,size});
    const bytes=Buffer.from(data,'base64');fs.writeFileSync(path.join(dir,name+'.png'),bytes);totals[size]+=bytes.length
   }
  }
  console.log(totals)
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

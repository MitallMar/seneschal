// One CSS pixel per source pixel. No resampling.
const {chromium}=require(process.env.PW_CORE||'C:/Polyana/_work/Ustye/Gear26/view/node_modules/playwright-core');
const path=require('node:path'),{pathToFileURL}=require('node:url');
const root=process.argv[2]||'C:/Polyana/Dolya/art/Gear26';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio']});
 try{
  const p=await browser.newPage({viewport:{width:1380,height:890},deviceScaleFactor:1});
  await p.goto(pathToFileURL(path.resolve(root,'index.html')).href);
  await p.evaluate(()=>{
   document.body.innerHTML='<style>body{padding:42px 50px 32px}article{display:grid;grid-template-columns:1fr 1fr 1fr;gap:4px}h1{margin-top:8px;font-size:33px}h2{font-size:21px;padding:0 12px 10px 0;color:#dec99d}h3{font:18px Georgia;color:#e2c481;margin:16px 0 9px}figure{height:202px;position:relative;overflow:hidden;margin:0}figure img{max-width:none;position:absolute;left:50%;top:50%;transform:translate(-50%,-50%)}figure span{position:absolute;left:12px;bottom:10px;font-size:12px;color:#eddfc6;background:#0a1415d4;padding:3px 8px}article{margin-top:24px}footer{font-size:15px;margin-top:24px;color:#c2c6b7}</style><div class="over">Доля искателя　 /　 I ярус　 /　 Godot 4.8</div><h1>Что видно с походной камеры</h1><article></article><footer>В центре каждого фрагмента один и тот же искатель. Указана высота проекции человека ростом 1,75 м. Кадры 1920 × 1080 без увеличения.</footer>';
   let shell=document.querySelector('article');
   for(const name of ['Версия','Поле 16 м · 78 пикселей','Поле 32 м · 35 пикселей'])shell.innerHTML+='<h2>'+name+'</h2>';
   shell.style.gridTemplateColumns='1.02fr 1fr 1fr';
   const cells=[['front','', 'Подробная модель'],['front','_lod','Походная модель'],['back','_lod','С ранцем'],['back','_lod_drop','После сброса']];
   for(const [angle,suffix,name] of cells){
    shell.innerHTML+='<div style="padding:15px 20px 10px 0;align-self:center"><h2 style="font-size:25px;line-height:1.2;color:#f0e2c6">'+name+'</h2><div style="color:#b6b9aa">'+(angle==='front'?'Спереди':'Со спины')+' · '+(suffix===''?'87 644':suffix.endsWith('drop')?'9 919':'12 403')+' треуг.'+'</div></div>';
    for(let w of [16,32])shell.innerHTML+='<figure><img src="frames/'+angle+w+suffix+'.png"></figure>';
   }
  });
  await p.evaluate(()=>Promise.all(Array.from(document.images).map(i=>i.decode())));
  await p.screenshot({path:path.resolve(root,'Масштаб.png'),fullPage:true})
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

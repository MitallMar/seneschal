// Lay out the matched Blender frames as a still for the report. Contact counts
// are obtained independently from the imported Godot pose at the same time.
const {pathToFileURL}=require('node:url'),path=require('node:path')
const [dir,library,exe]=process.argv.slice(2)
const {chromium}=require(path.join(library,'playwright-core'))
async function run(){
 const browser=await chromium.launch({executablePath:exe,headless:true,args:['--disable-background-networking','--mute-audio']})
 try{
    const p=await browser.newPage({viewport:{width:1360,height:1140}})
    const shot=(sp,method)=>pathToFileURL(path.resolve(dir,"figures",sp,method,"contact.png")).href
    const row=(sp,title,n)=>'<section><h2>'+title+'</h2><div class="grid">'+
      ['original','momentum'].map((m,i)=>'<div><img src="'+shot(sp,m)+'"><b class="'+m+'">'+(i?'0 пересечений':n+' пар граней')+'</b></div>').join("")+'</div></section>'
    await p.goto(pathToFileURL(path.resolve(dir,'viewer','THREE-LICENSE.txt')).href)
    await p.setContent('<!DOCTYPE html><html lang="ru"><meta charset="UTF-8"><style>'+
    '*{box-sizing:border-box}body{margin:0;padding:34px 46px 26px;background:#111b23;color:#f8eed9;font:20px "Segoe UI",sans-serif}header{display:flex;justify-content:space-between;align-items:center;color:#8fd9d4;letter-spacing:2px;text-transform:uppercase;font-weight:600;font-size:16px;padding-bottom:24px}'+
    '.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}.grid>div{background:linear-gradient(180deg,#2c3c45,#1e2d38);position:relative;overflow:hidden;border-radius:10px}img{width:100%;display:block}h1{font:500 36px Georgia,serif;margin:0}h2{font-weight:500;letter-spacing:.25px;font-size:21px;color:#c5d6d9;margin:21px 0 12px}b{position:absolute;left:14px;bottom:14px;padding:8px 14px;font-size:18px;border-radius:6px;background:#0f171fea;color:#9be2d7}.original{color:#ffb098}p{color:#b4c6cf;font-size:17px;margin:20px 0 0}</style>'+
    '<header><span>Устье &nbsp; / &nbsp; Мастерская существ</span><span>Кинематика 2.0</span></header>'+
    '<div class="grid"><h1>Исходное движение</h1><h1>После коррекции · Momentum</h1></div>'+
    row('hound','Гончая &nbsp; · &nbsp; Переход с бега на рысь &nbsp; · &nbsp; Левая пара лап &nbsp; · &nbsp; Кадр 15,25','318')+
    row('crab','Перевозчик &nbsp; · &nbsp; Ранний поворот влево &nbsp; · &nbsp; Первая и вторая ноги слева &nbsp; · &nbsp; Кадр 5','158')+
    '<p>Числа относятся к выделенной паре в одной позе. Ракурсы сверены в Blender, пересечения измерены после импорта в Godot.</p></html>')
    await p.evaluate(()=>Promise.all([...document.images].map(x=>x.decode())))
    await p.screenshot({path:path.join(dir,'Comparison.png'),fullPage:true})
 } finally{await browser.close()}
}
run().catch(e=>{console.error(e);process.exitCode=1})

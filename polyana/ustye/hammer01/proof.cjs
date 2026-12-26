const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require(path.resolve(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'));
const url=require('node:url').pathToFileURL;
const dir=path.resolve(process.argv[2]),out=path.resolve(process.argv[3]),catalog=JSON.parse(fs.readFileSync(path.join(dir,'catalog.json'),'utf8'));
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio']});
 try{
  const p=await b.newPage({viewport:{width:1540,height:960},deviceScaleFactor:1});
  p.setDefaultTimeout(5000);const errors=[],seen=new Set();
  p.on('pageerror',e=>errors.push(e.message));p.on('request',q=>{if(/^https?:/.test(q.url()))errors.push(q.url())});
  const ready=async()=>p.evaluate(()=>Promise.all(Array.from(document.images).filter(i=>i.src).map(i=>i.decode())));
  const click=async q=>p.locator(q).click();
  await p.goto(url(path.join(dir,'field.html')).href);
  await ready();
  for(let i=0;i<catalog.items.length;i++){
    const it=catalog.items[i];
    await p.locator('#shelf button').nth(i).click();
    assert.equal(await p.locator('#lib').textContent(),it.di+'@'+it.rev+' ↗');
    for(let side of ['front','back']){
      await click('[data-p="'+side+'"]');
      for(let mat of ['steel','special']){
        await click('[data-m="'+mat+'"]');
        for(let ver of ['near','far']){
          await click('[data-q="'+ver+'"]');await ready();
          const files=await p.evaluate(()=>Array.from(document.querySelectorAll('figure img')).map(i=>i.src.split('/').pop()));
          for(const [j,w] of [3,16,32].entries()){
            assert.equal(files[j],[it.slug,mat,j?'far':ver,w,side].join('_')+'.png');
            seen.add(files[j])
          }
          if(it.slug==='wave'&&mat==='special'&&side==='front'&&ver==='near')await p.screenshot({path:path.join(out,'Ярус.png'),fullPage:true})
        }
      }
    }
  }
  assert.equal(seen.size,112);assert.deepEqual(errors,[]);
  for(let width of [390,1024,1366,1920]){
    await p.setViewportSize({width,height:900});
    assert.equal(await p.evaluate(()=>document.documentElement.scrollWidth),width)
  }
  console.log('FRAMES',seen.size,'tested');
  await p.setViewportSize({width:1720,height:1024});
  const rows=catalog.items.filter(i=>i.slug!=='svod').map(i=>{
    const f=JSON.parse(fs.readFileSync(path.join(dir,'items',i.slug,'recipe.json'),'utf8'));
    return {...i,tris:f.checks.raw.triangles,lod:f.checks.raw_lod.triangles}
  });
  await p.evaluate(rows=>{
   document.body.innerHTML='<style>body{padding:42px 60px 30px;background:radial-gradient(ellipse at 42% 42%,#233930,#0c1617);color:#ede2c9}header{justify-content:space-between;padding:0 0 24px}h1{font-size:45px}small{font-size:14px;letter-spacing:2.1px}.sheet{display:grid;grid-template-columns:repeat(3,1fr);gap:16px;margin-top:24px}article{background:linear-gradient(140deg,#273933,#121f1f);box-shadow:inset 0 0 0 1px #b8995a57;padding:24px}strong{font:30px Georgia;color:#f2dfbd}.align{display:flex;align-items:center;justify-content:space-between}.models{display:flex;align-items:center;justify-content:space-between;height:237px;margin:12px 0 8px}article img{width:49%;height:100%;object-fit:contain;filter:drop-shadow(3px 4px 5px #0008)}aside{border-top:1px solid #b8995a38;padding-top:12px;color:#c2b9a2}footer{font:17px Segoe UI;padding:21px 0 0}</style><header><div><small>Доля искателя　 /　 Оружейная мастерская</small><h1>Молоты Устья</h1></div><div style="text-align:right"><small>Одноручное оружие　 /　 I–III ярусы</small><h2>Одна форма, две отделки</h2></div></header><div class="sheet"></div><footer><div>Слева в каждой паре обычное железо, справа особая отделка. Кадры сняты с готовых трёхмерных моделей.</div><div>Sculta　 →　 Blender　 →　 Godot</div></footer>';
   for(const it of rows){
    const block=document.createElement('article');
    const base='items/'+it.slug+'/';
    block.innerHTML='<div class="align"><strong>'+it.title+'</strong><small>'+'I'.repeat(it.tier)+' ярус</small></div><div class="models"><img src="'+base+'steel.png"><img src="'+base+'special.png"></div><aside class="align"><span>'+it.di+' · '+it.rev+'</span><span>Треугольники　'+it.tris.toLocaleString('ru-RU')+'　→　'+it.lod.toLocaleString('ru-RU')+'</span></aside>';
    document.querySelector('.sheet').append(block)
   }
  },rows);
  await ready();await p.screenshot({path:path.join(out,'Молоты Устья.png'),fullPage:true});
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

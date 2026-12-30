// Usage: node proof.cjs <offline-page-dir> <new-proof-dir> check | film | preview | sheets
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {chromium}=require('playwright-core');
const {pathToFileURL}=require('node:url');
const [pageDir,proof,mode]=process.argv.slice(2);
const url=name=>pathToFileURL(path.resolve(pageDir,name)).href;
const file=name=>path.join(proof,name);
async function check(p){
  const read=()=>p.evaluate(()=>({...state,i:phase(),name:document.querySelector('#title').textContent}));
  const click=sel=>p.locator(sel).click();
  const initial=await read();
  assert(initial.dir===0&&initial.t===0&&!initial.run);
  for(const dir of [0,1]){
    await click(dir?'#open':'#close');
    for(let i=0;i<8;i++){
      await click('[data-k="'+i+'"]');
      const s=await read();assert.equal(s.i,i);assert.equal(s.dir,dir);
      assert(s.name.startsWith('0'+(i+1)));
      await p.evaluate(()=>{
        for(const q of ['#dorsal','#prof0','#prof1']){
          const el=document.querySelector(q),b=el.getBBox(),v=el.viewBox.baseVal;
          if(b.x<v.x||b.x+b.width>v.x+v.width||b.y<v.y||b.y+b.height>v.y+v.height)
            throw Error(q+' clipping');
        }
      });
    }
  }
  await p.keyboard.press('ArrowLeft');assert.equal((await read()).i,6);
  await p.keyboard.press('ArrowRight');assert.equal((await read()).i,7);
  await click('#close');await click('#ghost');await click('#marks');
  assert((await read()).ghost&&!(await read()).marks);
  await click('#marks');
  const box=await p.locator('#seek').boundingBox();
  await p.mouse.click(box.x+box.width*.433,box.y+box.height/2);
  assert.equal((await read()).i,3);
  await p.screenshot({path:file('fold-detail.png')});
  await click('#ghost');await click('#close');
  await p.selectOption('#speed','1');
  await p.keyboard.press('Space');await p.waitForFunction(()=>state.run&&state.t>.07);
  await p.keyboard.press('Space');
  const stop=await read();assert(!stop.run);await p.waitForTimeout(100);assert.deepEqual(await read(),stop);
  await click('#cycle');await click('#play');
  await p.waitForFunction(()=>state.dir===1&&state.t>.05);
  await p.waitForFunction(()=>state.dir===0&&state.t>.03);
  await click('#play');assert(!(await read()).run);
  await click('#cycle');await click('#open');await click('#play');
  await p.waitForFunction(()=>state.t===1&&!state.run);
  for(const [width,height] of [[1440,900],[1366,768],[980,850],[390,844]]){
    await p.setViewportSize({width,height});await click('[data-k="4"]');
    const layout=await p.evaluate(()=>[document.documentElement.scrollWidth,innerWidth]);
    assert.deepEqual(layout,[width,width]);
    await p.screenshot({path:file('view-'+width+'.png'),fullPage:true});
  }
  const links=await p.evaluate(()=>[...document.links].map(el=>el.href));
  for(const l of links)assert(fs.existsSync(require('node:url').fileURLToPath(l)));
  console.log('Controls, both directions, 16 poses, cycle, pause, slider and 4 viewports OK');
}
async function sheets(p){
  await p.setViewportSize({width:1800,height:1000});
  for(const dir of [0,1]){
    await p.goto(url('sheet.html')+(dir?'?dir=1#open':''));
    assert.equal(await p.locator('article').count(),8);
    await p.screenshot({path:file(dir?'Open.png':'Fold.png'),fullPage:true});
  }
}
async function film(p){
  await p.setViewportSize({width:1600,height:900});
  await p.addStyleTag({content:`
    main{max-width:none;padding:38px 55px}
    header button,.top button,#play,#caption+*,#phase,footer,#seek,#time,#controls,main>.row:not(header){display:none}
    .eyebrow{font-size:16px;margin-bottom:8px}h1{font-size:43px}
    .stage{margin:22px 0;grid-template-columns:1.75fr 1fr;height:548px}
    .top,.prof{padding:14px 22px}.prof svg{height:175px;max-height:175px}.prof .sub{font-size:17px}
    .prof b,.top strong{font-size:22px}.legend{font-size:18px}
    #dorsal{max-height:425px}
    .caption{margin:12px 0;height:92px;grid-template-columns:370px 1fr;gap:40px}
    #title{font-size:32px}#caption{font-size:26px;line-height:1.45}
    #stamp{color:#8e4a22;font-size:26px}
    #track{height:6px;background:#d9cdb5;border-radius:4px}#fill{height:100%;background:#165954}
  `});
  await p.evaluate(()=>{
    document.querySelector('header').insertAdjacentHTML('beforeend','<div id="stamp"></div>');
    document.querySelector('main').insertAdjacentHTML('beforeend','<div id="track"><div id="fill"></div></div>');
    window.animatePlate=(d,t,fast,ghost)=>{
      state.dir=d;state.t=t;state.ghost=ghost;state.marks=!fast;
      if(window.lastDir!==d){window.lastDir=d;previous=-1}
      show();
      $('fill').style.width=(t*100)+'%';
      document.querySelector('h1').textContent=d?'Раскрытие крыла':'Складывание крыла';
      $('stamp').textContent=fast?'Пробный темп   ·   '+fmt(dur())+' с':'Замедлено в 6 раз';
      if(fast){
        $('title').textContent='Целый жест';
        $('caption').textContent=d?'Створки поднимаются, крыло выходит вбок и расправляется.':'Сначала подгибаются кончики, затем крыло уходит под створку.';
        previous=-1;
      }
    };
  });
  const sequence=[];
  for(const fast of [false,true]){
    for(const dir of [0,1]){
      const hold=fast?12:28,frames=(dir?24:36)*(fast?1:6);
      for(let f=-hold;f<=frames+hold;f++){
        let t=Math.max(0,Math.min(f/frames,1));
        const s=dir?1-t:t;
        const ghost=fast?0:Math.min(1,Math.max(0,Math.min((s-.58)/.09,(.885-s)/.075)));
        sequence.push({dir,fast,t,ghost});
      }
    }
  }
  const snaps=[0,125,202,314,362,396,454,511,sequence.length-1];
  for(const [i,record] of sequence.entries()){
    if(mode==='preview'&&!snaps.includes(i))continue;
    await p.evaluate(v=>animatePlate(v.dir,v.t,v.fast,v.ghost),record);
    const name=String(i).padStart(4,'0')+'.jpg';
    await p.screenshot({type:'jpeg',quality:96,path:file(name)});
    if(i%100===0)console.log(i,sequence.length);
  }
  fs.writeFileSync(file('shots.json'),JSON.stringify(sequence));
  console.log(mode,sequence.length);
}
(async()=>{
  fs.mkdirSync(proof);
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
    args:['--disable-background-networking']});
  try{
    const p=await browser.newPage({viewport:{width:1440,height:900}});
    let errors=[];
    p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
    p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
    await p.goto(url('index.html'));
    if(mode==='check')await check(p);
    else if(mode==='sheets')await sheets(p);
    else if(['film','preview'].includes(mode))await film(p);
    else throw Error('unknown mode');
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

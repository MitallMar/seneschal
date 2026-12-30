// Review the shipped GLB via the offline viewer. Record the same evaluated scene.
const {chromium}=require('playwright-core');
const fs=require('node:fs'),path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const [pageDir,proof,mode]=process.argv.slice(2);
const save=(name,data)=>fs.writeFileSync(path.join(proof,name),data,{flag:'wx'});
const shot=(clip,start,end,speed,view,lid,title,note,hold=10,rig=false)=>({clip,start,end,speed,view,lid,title,note,hold,rig});
const cuts=[
 shot('Stow',0,72,1,'home','solid','Складывание','Подвижна только левая сторона зверя.',18),
 shot('Deploy',0,48,1,'home','solid','Раскрытие','Правая сторона оставлена в покое.',15),
 shot('Stow',0,42,.125,'top','hide','Три лопасти','Средняя сгибается первой, длинная следует за ней. Короткая остаётся прямой.',7),
 shot('Stow',16,40,.125,'tip','hide','Сгиб крупно','Кончик описывает дугу над своей лопастью. Плечо в это время неподвижно.',12),
 shot('Stow',39,72,.25,'top','ghost','Укладка под створку','Длинная лопасть укладывается ближе к продольному шву.',12),
 shot('Deploy',0,15,.125,'inside','hide','Внутри паза','Между средней и длинной лопастями остаётся около 1,8 мм в самой тесной позе.',10),
 shot('Deploy',0,48,.25,'home','solid','Обратный ход','Сначала поднимается надкрылье. Кончики раскрываются уже в стороне от корпуса.',16)
];
async function movie(p){
 await p.addStyleTag({content:'header,footer,aside,nav,.tag{display:none!important}main,section{height:900px!important;width:1600px!important}'});
 await p.evaluate(()=>{
  const c=document.createElement('canvas');c.width=1600;c.height=900;
  const g=c.getContext('2d',{alpha:false});
  const bg=g.createRadialGradient(840,410,80,840,410,970);
  bg.addColorStop(0,'#fffcf1');bg.addColorStop(1,'#e6dfd0');
  window.take=(cut,f)=>{
   studio.seek(f);
   const v=studio.renderer.domElement;
   g.fillStyle=bg;g.fillRect(0,0,1600,900);
   if(cut.view==='inside')g.drawImage(v,0,0);
   else g.drawImage(v,100,54,1400,788);
   if(cut.view==='tip'){g.fillStyle='#fff9edeb';g.fillRect(0,0,454,125)}
   g.textAlign='left';g.fillStyle='#965231';g.font='600 19px Segoe UI';
   g.fillText('У С Т Ь Е     /     Т Р Е З У Б Е Ц',52,48);
   g.font='42px Georgia';g.fillStyle='#203e42';g.fillText(cut.title,50,102);
   g.textAlign='right';g.font='24px Segoe UI';g.fillText(cut.speed===1?'Обычный темп':cut.speed===.125?'Замедлено в 8 раз':'Замедлено в 4 раза',1546,52);
   g.font='21px Segoe UI';g.fillStyle='#755b4c';g.fillText(cut.lid==='solid'?'':cut.lid==='hide'?'Надкрылье скрыто':'Надкрылье прозрачно',1546,89);
   g.fillStyle='#fff9edeb';g.fillRect(0,817,1600,83);
   g.textAlign='left';g.font='25px Segoe UI';g.fillStyle='#223d41';g.fillText(cut.note,51,868);
   g.textAlign='right';g.font='21px Segoe UI';g.fillText('Кадр '+Math.round(f)+' / '+(cut.clip==='Stow'?72:48),1545,868);
   g.fillStyle='#c9bda4';g.fillRect(0,814,1600,3);g.fillStyle='#a95a27';g.fillRect(0,814,1600*f/(cut.clip==='Stow'?72:48),3);
   return c.toDataURL('image/jpeg',.965).split(',')[1];
  };
 });
 let total=0;
 for(const cut of cuts){
   await p.evaluate(c=>studio.set({view:c.view,clip:c.clip,lid:c.lid,f:c.start,rig:c.rig,run:false}),cut);
   cut.offset=total;
   const frames=(cut.end-cut.start)/(cut.speed*2);
   cut.count=frames+cut.hold+1;
   for(let j=0;j<cut.count;j++){
     if(mode==='film'||[0,Math.round(frames/2),frames].includes(j)){
       const f=Math.min(cut.end,cut.start+j*cut.speed*2);
       const b=await p.evaluate(([c,f])=>take(c,f),[cut,f]);
       save(String(total).padStart(4,'0')+'.jpg',Buffer.from(b,'base64'));
     }
     total++;
   }
   console.log(cut.title,cut.offset,total);
 }
 save('cuts.json',JSON.stringify({total,cuts},null,2));
}
async function check(p){
 const snap=n=>p.screenshot({path:path.join(proof,n+'.png')});
 const get=()=>p.evaluate(()=>({...studio.state,zoom:studio.camera.zoom,pos:studio.camera.position.toArray()}));
 const click=sel=>p.locator(sel).click();
 const expect=async(sel,key,value)=>{await click(sel);assert.equal((await get())[key],value)};
 const samples=[];
 for(const clip of ['Stow','Deploy']){
  await expect('[data-dir="'+clip+'"]','clip',clip);
  for(let i=0;i<8;i++){
   await click('[data-k="'+i+'"]');
   const row=await p.evaluate(()=>{let a=studio;
    const xyz=(mesh,n)=>mesh.applyBoneTransform(n,a.camera.position.clone().fromBufferAttribute(mesh.geometry.attributes.position,n)).toArray();
    const d={};
    for(let k of ['Lid','Long','Mid','Short','Deck','Arm']){
     let m=a.parts[k],n=m.geometry.attributes.position.count;
     d[k]=[0,Math.floor(n/2),n-1].map(j=>xyz(m,j))
    }
    return {f:a.state.f,clip:a.state.clip,positions:d};
   });samples.push(row)
  }
 }
 save('sample.json',JSON.stringify(samples));
 await expect('[data-view="inside"]','lid','ghost');
 await snap('pocket');
 await expect('[data-lid="hide"]','lid','hide');
 assert(!await p.evaluate(()=>studio.parts.Lid.visible||studio.parts.LidLining.visible));
 await expect('#solo','solo',true);
 await expect('#rig','rig',true);
 await expect('[data-view="tip"]','view','tip');
 await snap('tip');
 await click('#reset');await click('[data-dir="Stow"]');
 await click('#next');assert.equal((await get()).f,1);
 await p.keyboard.press('ArrowLeft');assert.equal((await get()).f,0);
 const box=await p.locator('#slider').boundingBox();
 await p.mouse.click(box.x+.5*box.width,box.y+box.height/2);
 assert(Math.abs((await get()).f-36)<1);
 await p.keyboard.press('4');assert(Math.abs((await get()).f-31.176)<.01);
 const before=await get();
 await p.mouse.move(683,364);await p.mouse.down();await p.mouse.move(800,465,{steps:7});await p.mouse.up();
 await p.mouse.wheel(0,-95);await p.waitForTimeout(100);
 const turned=await get();assert(turned.zoom>before.zoom);assert.notDeepEqual(turned.pos,before.pos);
 await click('#reset');await click('[data-dir="Stow"]');await p.selectOption('#speed','1');
 await p.keyboard.press('Space');await p.waitForFunction(()=>studio.state.f>3);
 await p.keyboard.press('Space');const stop=await get();await p.waitForTimeout(120);
 assert(!stop.run);assert.equal((await get()).f,stop.f);
 await click('#run');await p.waitForFunction(()=>studio.state.clip==='Deploy'&&studio.state.f>2);
 await click('#repeat');await p.waitForFunction(()=>!studio.state.run&&studio.state.f===48);
 for(let m of ['wire','clay','color'])await p.selectOption('#material',m);
 for(let v of ['top','side','front','back','joint','home'])await expect('[data-view="'+v+'"]','view',v);
 for(const [width,height] of [[1440,900],[1366,768],[390,844]]){
   await p.setViewportSize({width,height});await p.waitForTimeout(100);
   assert(await p.evaluate(()=>document.documentElement.scrollWidth<=innerWidth));await snap('size'+width)
 }
 console.log('OK',samples.length,'poses; controls and loop');
}
(async()=>{
  fs.mkdirSync(proof);
  const browser=await chromium.launch({executablePath:process.env.CHROME_BIN,headless:true,
    args:['--disable-background-networking','--enable-unsafe-swiftshader']});
  try{
    const p=await browser.newPage({viewport:{width:1600,height:900}});
    const errors=[];
    p.on('pageerror',err=>{errors.push(err.message);console.error(err)});
    p.on('request',req=>{if(/^https?:/.test(req.url()))errors.push('External request')});
    await p.goto(pathToFileURL(path.resolve(pageDir,'index.html')).href);
    await p.waitForFunction(()=>window.studio!=null,undefined,{timeout:15000});
    if(mode==='check')await check(p);else await movie(p);
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

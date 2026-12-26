const assert=require('node:assert/strict'),fs=require('node:fs'),path=require('node:path');
const q='C:/Polyana/_work/Ustye/Gear26';
const {chromium}=require(process.env.PW_CORE||q+'/view/node_modules/playwright-core');
(async()=>{
 const b=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio','--enable-unsafe-swiftshader']});
 try{
  const p=await b.newPage({viewport:{width:1250,height:840}});
  p.setDefaultTimeout(10000);const errors=[];const log=[];
  p.on('pageerror',e=>errors.push(String(e)));
  p.on('request',r=>{if(/^https?:/.test(r.url()))errors.push(r.url())});
  const ids=['E02','E11','E37','E21','EQ34'],cards=['0083','0084','0052','0053','0085'];
  const lib='file:///C:/Polyana/Dolya/Library/index.html';
  await p.goto(lib);await p.waitForSelector('.card');
  for(const [i,id] of ids.entries())for(const rev of ['ink01','model01']){
    const ref='DI-'+cards[i]+'@'+id+'_'+rev;
    await p.goto(lib+'#'+ref);await p.waitForSelector('.inspector');
    await p.waitForFunction(ref=>document.querySelector('.version .id')?.textContent+'@'+document.querySelector('.version select')?.value===ref,ref);
    await p.evaluate(()=>Promise.all(Array.from(document.querySelectorAll('#detail img')).map(i=>i.decode())));
    log.push(ref);await p.click('#close')
  }
  console.log('CATALOG',log.length);
  await p.goto('file:///C:/Polyana/Dolya/art/Gear26/index.html');
  for(const [quality,base,counts] of [['full',31136,[2960,6456,17218,23918,5956]],['low',6529,[376,700,1434,2484,880]]]){
    await p.click('#reset');await p.click('[data-q='+quality+']');
    let previous=31;
    for(let i=0;i<32;i++){
     const mask=31^(i^(i>>1));const delta=previous^mask;
     if(delta){const n=Math.log2(delta);const selector='#rows [data-id="'+ids[n]+'"]';await p.click(selector);if(!(mask&delta))await p.click('#equip')}
     const sum=counts.reduce((s,n,j)=>s+((mask>>j)&1)*n,base);
     await p.waitForFunction(n=>Number(document.querySelector('#triangles').textContent.replace(/\D/g,''))===n,sum);
     const state=await p.evaluate(()=>[...document.querySelectorAll('#rows img, #slots img')].map(e=>[e.closest('[data-id]').dataset.id,!!e.closest('#rows')]));
     assert.equal(state.length,5);const got=Object.fromEntries(state);
     for(const [j,id] of ids.entries())assert.equal(got[id],!!(mask&(1<<j)));
     log.push([quality,mask,sum]);previous=mask
    }
    console.log(quality,32)
  }
  assert.deepEqual(errors,[]);fs.writeFileSync(path.join(q,'switches.json'),JSON.stringify(log,null,2))
 }finally{await b.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

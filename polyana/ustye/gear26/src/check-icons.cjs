const assert=require('node:assert/strict');
const path=require('node:path');
const {pathToFileURL}=require('node:url');
const {chromium}=require(process.env.PW_CORE||'C:/Polyana/_work/Ustye/Gear26/view/node_modules/playwright-core');
const root=process.argv[2]||'C:/Polyana/Dolya/art/Gear26';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio']});
 try{
  const p=await browser.newPage({viewport:{width:1480,height:910},deviceScaleFactor:1});
  const err=[];p.setDefaultTimeout(4500);p.on('pageerror',e=>err.push(e.message));
  p.on('request',r=>{if(/^https?:/.test(r.url()))err.push(r.url())});
  await p.goto(pathToFileURL(path.resolve(root,'Иконки.html')).href);
  const ready=async()=>p.evaluate(()=>Promise.all(Array.from(document.images).map(i=>i.decode())));
  for(let id of ['E02','E11','E37','E21','EQ34']){
    await p.click('#a [data-item="'+id+'"]');await ready();
    const [a,b]=await p.evaluate(()=>Array.from(document.querySelectorAll('.panel')).map(n=>['.focus img','.worn img','.bar [aria-pressed=true] img'].map(q=>n.querySelector(q).src)));
    assert(a[0].endsWith(id+'.png')&&b[0].endsWith(id+'.png')&&a[0]!==b[0]);
    assert(new Set(a).size===1&&new Set(b).size===1);
  }
  await p.click('[data-f=reverse]');await ready();await p.click('#a [data-item=E21]');
  for(let v of ['a','b','both']){await p.keyboard.press(v==='both'?'Space':v);assert.equal(await p.locator('.panel:visible').count(),v==='both'?2:1)}
  assert.equal(await p.locator('#a .ribbon .tag').textContent(),'');
  await p.click('#reveal');assert.equal(await p.locator('.ribbon').getByText('Снимок модели').count(),1);
  await ready();
  if(process.argv[3])await p.screenshot({path:process.argv[3],fullPage:true});
  for(let width of [390,1024,1366,1480]){
    await p.setViewportSize({width,height:width===1366?768:910});
    for(let n of [48,64,96]){
      await p.click('[data-s="'+n+'"]');const s=await p.evaluate(()=>[document.documentElement.scrollWidth,document.documentElement.scrollHeight,document.querySelector('.bar button').offsetWidth]);
      if(s[0]>width||s[2]!==n)throw Error([width,n,s].join(' '));
      if(n===64)console.log(width,s)
    }
  }
  assert.deepEqual(err,[]);console.log('ICONS OK')
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})

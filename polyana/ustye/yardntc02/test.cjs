const {chromium}=require(process.env.PW_CORE||'C:/Polyana/_work/Ustye/Gear26/view/node_modules/playwright-core');
const fs=require('node:fs'),path=require('node:path'),url=require('node:url'),assert=require('node:assert/strict');
const root=process.argv[2]||'C:/Polyana/Dolya/qa/YardNTC02';
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,args:['--disable-background-networking','--mute-audio']});
 try{
  const pg=await browser.newPage({viewport:{width:1370,height:940},deviceScaleFactor:1});
  let errors=[],paths=new Set();
  pg.on('pageerror',e=>errors.push(e.message));pg.on('request',e=>{if(!e.url().startsWith("file:"))errors.push(e.url())});pg.setDefaultTimeout(5000);
  await pg.goto(url.pathToFileURL(path.resolve(root,'index.html')).href);
  for(let width of [320,736,1480]){
    await pg.setViewportSize({width,height:960});
    for(let k of ['bc','hq','n4','n8','n8f','raw']){
     await pg.selectOption('#b',k);
     for(let i=0;i<9;i++){
      await pg.click('[data-k="'+i+'"]');
      const result=await pg.evaluate(async ()=>{await Promise.all([...document.images].map(x=>x.decode()));return [document.body.scrollWidth,document.querySelector('#b').value,...[...document.images].map(x=>x.src)]});
      assert(result[0]<=width,'width '+result[0]+' > '+width);assert.equal(result[1],k);assert(result[3].includes('/'+({n4:'n4q',n8:'n8q',n8f:'n8qf'}[k]||k)+'/'));paths.add(result[2]);paths.add(result[3]);
     }
    }
    await pg.click('[data-k="4"]');await pg.locator('#frame').scrollIntoViewIfNeeded();
    let r=await pg.locator('#frame').boundingBox();
    await pg.mouse.move(r.x+r.width*.5,r.y+r.height*.5);await pg.mouse.down();await pg.mouse.move(r.x+r.width*.77,r.y+r.height*.42);await pg.mouse.up();
    assert.equal(await pg.locator('#range').inputValue(),'77');
    for(let [b,v] of [['allbc',0],['allraw',100],['half',50]]){await pg.click('#'+b);assert.equal(await pg.locator('#range').inputValue(),String(v))}
    await pg.click('[data-z="4"]');assert.equal(await pg.locator('#left').evaluate(x=>x.width),7680);
    await pg.click('#diff');assert(await pg.locator('#frame').evaluate(x=>x.classList.contains('diff')));
    await pg.click('#diff');await pg.click('[data-z="0"]');console.log('PASS',width,paths.size)
  }
  assert.equal(errors.length,0);assert.equal(paths.size,54);
  for(let link of await pg.locator('a').evaluateAll(all=>all.map(x=>x.href)))assert(fs.existsSync(url.fileURLToPath(link)));
  await pg.setViewportSize({width:1540,height:960});await pg.goto(url.pathToFileURL(path.resolve(root,'index.html')).href);
  await pg.click('#swap');assert.equal(await pg.locator('#a').inputValue(),'n8');await pg.click('#swap')
  for(let [i,name] of [[4,'iron'],[1,'street'],[7,'grain'],[5,'arch'],[8,'metal']]){
   await pg.click('[data-k="'+i+'"]');
   await pg.evaluate(async ()=>{await Promise.all([...document.images].map(x=>x.decode()));await Promise.all([...document.querySelectorAll('.lens')].map(e=>{let im=new Image();im.src=getComputedStyle(e).backgroundImage.slice(5,-2);return im.decode()}))});
   await pg.locator('#tiny').screenshot({path:path.join(root,'review',name+'.png')})
   if(i===4)await pg.screenshot({path:path.join(root,'review','whole.png'),fullPage:true})
  }
  assert.equal(errors.length,0);
 }finally{await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1})

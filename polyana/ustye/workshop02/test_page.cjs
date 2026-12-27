const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict');
const {chromium}=require(path.join(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'));
const [dir,file]=process.argv.slice(2);
(async()=>{
 const b=await chromium.launch({executablePath:'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try {
  const page=await b.newPage({viewport:{width:1460,height:940}});
  const failures=[];page.on('pageerror',e=>failures.push(e.message));page.on('requestfailed',r=>failures.push(r.url()));
  await page.goto(require('node:url').pathToFileURL(path.resolve(dir,'index.html')).href);
  const check=async()=>page.evaluate(async()=>{
    await Promise.all([...document.querySelectorAll('article img')].map(im=>im.decode()));
    if(!document.images.length||document.body.scrollWidth>innerWidth)throw Error('illustrations/layout');
    return [...document.querySelectorAll('article a')].map(a=>a.href)
  }).then(links=>links.forEach(l=>assert(fs.existsSync(require('node:url').fileURLToPath(l)))));
  await check();
  if(file)await page.screenshot({path:file,fullPage:true});
  await page.click('#sample');
  for(const key of ['guard','rest','cover','inside','clay','hand','field16','field32']){
    await page.click('#show'+key);await check()
  }
  await page.click('#showguard');
  for(const name of ['orc_m','human_m','human_f','orc_f','saive_m','saive_f']){
    await page.selectOption('#body',name);
    for(const k of ['low','dye','low','dye']){await page.click('#'+k);await check()}
  }
  await page.setViewportSize({width:390,height:850});await check();
  assert.deepEqual(failures,[]);console.log('PASS 8 views 6 figures 2 LOD 2 finishes')
 }finally{await b.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

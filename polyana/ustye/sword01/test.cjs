const fs=require('fs'),p=require('path'),url=require('url'),assert=require('assert/strict');
const [out,deps,shots]=process.argv.slice(2);
const {chromium}=require(p.join(deps,'playwright-core'));
const errors=[];
(async()=>{
  fs.mkdirSync(shots,{recursive:false});
  const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true,
      args:['--enable-unsafe-swiftshader']});
  try{
    const page=await browser.newPage({viewport:{width:1280,height:760},offline:true});
    page.on('pageerror',e=>{errors.push(e.message);console.error(e.message)});
    page.on('requestfailed',r=>errors.push(r.url().slice(0,200)));
    await page.goto(url.pathToFileURL(p.join(out,'index.html')).href);
    const hashes=new Set();
    async function check(mode,skin='steel',lod='detail',key=''){
      let state=[mode,skin,lod].join('-');
      const el=page.locator('canvas[data-ready="'+state+'"]');
      await el.waitFor({timeout:11000});
      const name=key||state;
      const shot=await el.screenshot({path:p.join(shots,name+'.png')});
      const hash=require('crypto').createHash('sha256').update(shot).digest('hex');
      if(!key){assert(!hashes.has(hash));hashes.add(hash)}
      const src=await page.locator('#download').getAttribute('href');
      assert(fs.statSync(p.join(out,src)).size>50000);
      console.log(name,shot.length,src);
    }
    const show=m=>page.locator('[data-mode="'+m+'"]').click();
    await check('full');
    await page.screenshot({path:p.join(shots,'page.png')});
    await page.click('#blue');await check('full','special');
    await page.click('#lod');await check('full','special','lod');
    await page.click('#silver');await check('full','steel','lod');
    await page.click('#lod');await show('grip');await check('grip');
    await page.click('#flip');await check('grip','steel','detail','back');
    await page.click('#plus');await page.click('#home');
    await show('scale');await check('scale');
    await page.click('#far');await check('far-scale');
    await page.click('#lod');await check('far-scale','steel','lod');
    await page.click('#lod');
    await show('parts');await check('parts');
    await page.click('#lod');await check('parts','steel','lod');
    await page.click('#lod');await show('full');
    await page.setViewportSize({width:390,height:844});
    await check('full','steel','detail','phone');
    await page.screenshot({path:p.join(shots,'small.png')});
    assert.deepEqual(errors,[]);
  }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1});

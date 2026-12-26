const {chromium}=require(process.env.PW_CORE);
const {pathToFileURL}=require('node:url');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true});
 try {
  const page=await browser.newPage();
  const errors=[];
  page.on('pageerror',e=>errors.push(String(e)));
  await page.goto(pathToFileURL(process.argv[2]).href);
  for(const [width,height] of [[1440,900],[390,844]]){
   await page.setViewportSize({width,height});
   for(const id of ['rocks','phase','meters'])for(const b of await page.locator('#'+id+' button').all())await b.click();
   await page.locator('#alone').check();
   await page.locator('#divider').press('ArrowRight');
   assert(await page.evaluate(async()=>{
    await Promise.all([...document.images].map(img=>img.decode()));
    return document.getElementById('sample').src.endsWith('ore2_0.png') &&
      document.getElementById('fresh').src.endsWith('stone1_3.png') &&
      document.getElementById('open').href===document.getElementById('fresh').src &&
      document.documentElement.scrollWidth<=innerWidth;
   }));
   await page.reload();
  }
  assert.deepEqual(errors,[]);
  console.log("OK file gallery · 1440 and 390");
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1;});

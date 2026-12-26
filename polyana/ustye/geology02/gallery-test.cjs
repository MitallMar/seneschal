const {chromium}=require(process.env.PW_CORE);
const {pathToFileURL}=require('node:url');
const path=require('node:path');
const assert=require('node:assert/strict');
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true});
 try {
   const page=await browser.newPage();
   const errors=[];
   page.on('pageerror',err=>errors.push(String(err)));
   await page.goto(pathToFileURL(path.resolve(process.argv[2],'index.html')).href);
   const id=k=>page.locator('#'+k);
   for(const [width,height] of [[1440,1010],[390,844]]){
    await page.setViewportSize({width,height});
    await page.evaluate(()=>Promise.all(Array.from(document.images).map(i=>{i.loading='eager';return i.decode()})));
    if(process.argv[3] && width===1440)await page.screenshot({path:path.join(process.argv[3],'comparison.png')});
    for(const button of await id('pick').locator('button').all()){
      await button.click();
      await page.evaluate(()=>Promise.all(Array.from(document.images).map(img=>img.decode())));
      await id('divider').press('ArrowRight');
      assert(await page.evaluate(()=>document.documentElement.scrollWidth<=innerWidth &&
       document.getElementById('new').src===document.getElementById('open2').href &&
       document.getElementById('original').src===document.getElementById('open1').href &&
       document.getElementById('new').src!==document.getElementById('original').src &&
       document.querySelector('figure').style.getPropertyValue('--pos').length>0));
    }
   }
   assert.deepEqual(errors,[]);
   console.log("OK local comparisons, all images, 1440 and 390");
 }finally{await browser.close()}
})().catch(err=>{console.error(err);process.exitCode=1;});

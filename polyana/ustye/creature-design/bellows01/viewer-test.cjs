const {chromium}=require(process.env.PW_CORE||'playwright-core');
const path=require('node:path');
const assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
(async()=>{
 const dir=process.argv[2];
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true});
 try {
 const p=await browser.newPage({viewport:{width:1366,height:880}});
 const errors=[];
 p.on('pageerror',e=>errors.push(String(e)));
 p.setDefaultTimeout(7000);
 await p.goto(pathToFileURL(path.resolve(dir,'Compare.html')).href);
 await p.waitForFunction(()=>v.readyState>=2&&v.currentTime>0.1);
 const result=[];
 for(const detail of [false,true]){
 if(detail)await p.click('#detail');
 for(const f of [145,174]){
    await p.click('[data-frame="'+f+'"]');
    await p.waitForFunction(n=>v.paused&&!v.seeking&&Math.abs(v.currentTime*60-(n+.25))<.2,f);
    const data=await p.evaluate(()=>[...document.querySelectorAll('canvas')].slice(1).map(c=>{
       let a=c.getContext('2d').getImageData(0,0,c.width,c.height).data,n=0;
       for(let j=0;j<a.length;j+=4)if(a[j]>1.6*a[j+1]&&a[j]>55&&a[j+2]>.82*a[j+1])n++;
       return n;
    }));
    result.push(data);
 }
 if(!detail) {
  await p.screenshot({path:path.resolve(dir,'viewer-check.png')});
  for(const size of [150,200,250,300]){
   await p.getByRole('button',{name:String(size),exact:true}).click();
   assert.equal(await p.locator('#size').inputValue(),String(size));
  }
 }
 }
 for(const i of [0,2])for(const j of [0,1])assert(result[i][j]>1.40*result[i+1][j]);
 await p.click('#compact');
 await p.waitForFunction(()=>v.videoHeight===1484&&document.querySelector('#method').textContent.includes('4'));
 const test=await p.evaluate(()=>[...document.querySelectorAll('canvas')].slice(1).map(c=>{
   let a=c.getContext('2d').getImageData(0,0,c.width,c.height).data,n=0;
   for(let j=0;j<a.length;j+=4)if(a[j]>1.6*a[j+1]&&a[j]>55&&a[j+2]>.82*a[j+1])n++;
   return n;
 }));
 assert(test[1]>100&&Math.abs(test[0]/test[1]-1)<.06);
 await p.click('#compact');
 await p.click('#prev');assert.equal(await p.locator('#seek').inputValue(),'173');
 await p.selectOption('#speed','.25');await p.click('#play');await p.waitForFunction(()=>v.playbackRate===.25&&v.currentTime>3);
 await p.click('#native');
 await p.setViewportSize({width:1024,height:740});
 assert((await p.evaluate(()=>document.body.scrollWidth))<=1024);
 assert.equal(await p.locator('#msg').textContent(),'');
 assert.deepEqual(errors,[]);
 console.log({result,errors});
 } finally {await browser.close()}
})().catch(e=>{console.error(e.message);process.exitCode=1});

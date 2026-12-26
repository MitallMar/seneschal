// Offline comparison sheet. Exercise every displayed crop and save representative views.
const fs=require('node:fs'),path=require('node:path'),assert=require('node:assert/strict');
const {pathToFileURL}=require('node:url');
const {chromium}=require(path.join(process.env.HAMMER_DEPS||'C:/Polyana/_work/Ustye/Gear26/view/node_modules','playwright-core'));
const [dir,out]=process.argv.slice(2);
fs.mkdirSync(out,{recursive:true});
const rows=JSON.parse(fs.readFileSync(path.join(dir,'catalog.json'),'utf8').replace(/^\uFEFF/,'')).items;
assert.equal(rows.length,3);
const text=fs.readFileSync(path.join(__dirname,'field.html'),'utf8').replace('CATALOG_JSON',JSON.stringify({items:rows}).replaceAll('<','\\u003c'));
fs.writeFileSync(path.join(dir,'field.html'),text);
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN||'C:/Program Files/Google/Chrome/Application/chrome.exe',headless:true});
 try {
 const page=await browser.newPage({viewport:{width:1290,height:950}});
 const errors=[],seen=new Set();
 page.on('pageerror',e=>errors.push(String(e)));
 page.on('requestfailed',r=>errors.push(r.url()));
 await page.goto(pathToFileURL(path.resolve(dir,'field.html')).href);
 const click=s=>page.locator(s).click(), view=i=>click('#views button:nth-child('+i+')'), paint=i=>click('#paints button:nth-child('+i+')');
 async function check(name){
   const src=await page.locator('#row img').evaluateAll(async arr=>Promise.all(arr.map(async el=>{await el.decode();return el.src})));
   assert.equal(new Set(src).size,3);
   src.forEach(x=>seen.add(x));
   if(name)await page.locator('#row').screenshot({path:path.join(out,name+'.png')});
   return src;
 }
 await check('01-neutral');await paint(2);await check('02-native');
 await click('#shuffle');const hand=await check('03-blind');
 assert.equal(await page.locator('figcaption').first().textContent(),'№ 1');
 assert(!hand[0].includes('_solo'));
 await paint(1);await check('04-blind-clay');await paint(2);await click('#reveal');
 assert.deepEqual(hand,await check());await click('#reset');
 for(let i=1;i<=8;i++){
   await view(i);
   for(const t of i>=6?[2]:[1,2,3]){
     if(i!==8)await paint(t);else assert.equal(await page.locator('#paints button:disabled').count(),3);
     await check(t===2&&i>1?'native-'+i:null);
     if(i!==1&&i!==8){
       await click('#reverse');await check(t===2&&i===2?'reverse':null);await click('#reverse');
       if((i===4||i===5)&&t===2){
         await click('#turn');await check();await click('#turn');
         await click('#zoom');await check('zoom-'+i);await click('#zoom');
       }
     }
   }
 }
 assert.equal(seen.size,102);assert.deepEqual(errors,[]);
 console.log('FIELD_OK',seen.size,'captures');
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});

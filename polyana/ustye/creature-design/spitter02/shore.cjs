const fs=require('node:fs'),path=require('node:path'),{pathToFileURL}=require('node:url');
const {chromium}=require(process.env.PW_CORE||'playwright-core');
const root=process.argv[2],frame=process.argv[3];
const tag=process.argv[4]||'Shore';
let page=fs.readFileSync(path.join(__dirname,'shore.html'),'utf8');
for(const [id,file] of [['BANK',frame],['A',path.join(root,'A/movie/150-rest.png')],['B',path.join(root,'B/movie/150-rest.png')]]){
 page=page.replace('@@'+id+'@@','data:image/png;base64,'+fs.readFileSync(file).toString('base64'));
}
const dest=path.join(root,tag+'.html');
fs.writeFileSync(dest,page,{flag:'wx'});
(async()=>{
 const browser=await chromium.launch({executablePath:process.env.CHR_BIN,headless:true});
 try {
   const tab=await browser.newPage({viewport:{width:1600,height:603}});
   await tab.goto(pathToFileURL(dest).href);
   await tab.waitForLoadState('load');
   await tab.screenshot({path:path.join(root,tag+'.png')});
   await tab.locator('#light').press('ArrowRight');
   if(await tab.locator('output').textContent()!=='73 %')throw Error('Light control failed');
 } finally {await browser.close()}
})().catch(err=>{console.error(err.message);process.exitCode=1});

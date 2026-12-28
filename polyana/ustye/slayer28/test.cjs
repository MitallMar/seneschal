const {chromium}=require('playwright-core')
;(async()=>{
let browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
const root=process.argv[2]
let page=await browser.newPage({viewport:{width:430,height:860},isMobile:true,hasTouch:true,offline:true})
page.on('pageerror',e=>console.log(e.message));page.on('console',m=>{if(['warning','error'].includes(m.type()))console.log(m.text().slice(0,120))})
await page.goto('file:///'+root+'/Slayer.html')
await page.waitForFunction(()=>document.querySelector('aside').textContent==='',null,{timeout:16000})
for(let i=1;i<=4;i++){
 await page.tap('#part button:nth-child('+i+')')
 await page.screenshot({path:root+'/pair'+i+'.png'})
}
for(let id of ['#view button:first-child','#spin','#wire','#reset','#wire','#view button:last-child','#keys'])await page.tap(id)
await page.screenshot({path:root+'/keys.png'})
await page.tap('dialog button')
await page.setViewportSize({width:860,height:430})
await page.tap('#part button:first-child')
await page.screenshot({path:root+'/wide.png'})
}finally{await browser.close()}
})()

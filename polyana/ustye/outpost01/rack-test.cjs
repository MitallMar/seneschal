const {chromium}=require('playwright-core')
const [root,work]=process.argv.slice(2)
;(async()=>{
let browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
const p=await browser.newPage({viewport:{width:393,height:852},isMobile:true,hasTouch:true,offline:true})
const errors=[];p.on('pageerror',e=>errors.push(e.message))
p.on('console',m=>{if(['warning','error'].includes(m.type()))console.log(m.text().slice(0,200))})
await p.goto('file:///'+root+'/Kit/Quarry.html')
await p.waitForFunction(()=>document.querySelector('#msg').textContent==='',null,{timeout:8500})
for(let i=0;i<24;i++){
 await p.selectOption('#kit',{index:i})
 const str=await p.locator('#desc strong').textContent()
 if(str!=='Q'+String(i+1).padStart(2,'0'))throw Error(str)
}
await p.selectOption('#kit',{index:13})
const snap=n=>p.screenshot({path:work+'/qa/Kit'+n+'.png'})
await snap(1)
await p.tap('#spins button:last-child')
await p.waitForFunction(()=>document.querySelector('#note').textContent.includes('II '))
await p.tap('#modes button:nth-child(2)');await snap(2)
await p.tap('#modes button:nth-child(3)')
const frames=[]
for(let i=1;i<=3;i++){
 await p.tap('#swap button:nth-child('+i+')')
 let a=await p.locator('canvas').screenshot()
 for(let b of frames)if(b.equals(a))throw Error('identical arrangements')
 frames.push(a)
}
await snap(3)
await p.setViewportSize({width:852,height:393});await snap(4)
if(errors.length)throw Error(errors.join(','))
console.log('KIT_HTML_OK 24 models 3 arrangements')
}finally{await browser.close()}
})()

const {chromium}=require('playwright-core')
;(async()=>{
let browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
let p=await browser.newPage({viewport:{width:390,height:844},isMobile:true,hasTouch:true,offline:true})
p.on('pageerror',e=>console.log('ERROR',e.message));p.on('console',m=>{if(['warning','error'].includes(m.type()))console.log(m.text().slice(0,160))})
await p.goto('file:///C:/Polyana/Dolya/art/Phone01/Ustye.html')
let total=0
for(let i=0;i<16;i++){
 if(i)await p.selectOption('#models',{index:i})
 await p.waitForFunction(()=>document.querySelector('#msg').textContent==='',null,{timeout:8000})
 if(!i){
 const cd=await p.context().newCDPSession(p)
 const touch=(type,pts)=>cd.send('Input.dispatchTouchEvent',{type,touchPoints:pts.map(([x,y],id)=>({x,y,id}))})
 await p.screenshot({path:'../../../outputs/phone28/start.png'})
 for(const pts of [[[[90,300]],[[180,300]]],[[[120,300],[220,300]],[[85,300],[255,300]]]]){
 let before=await p.locator('canvas').screenshot()
 await touch('touchStart',pts[0]);await touch('touchMove',pts[1]);await touch('touchEnd',[])
 if(before.equals(await p.locator('canvas').screenshot()))throw Error('gesture')
 }
 await p.tap('#home')
 await p.tap('#play');await p.waitForFunction(()=>+document.querySelector('input').value>100);await p.tap('#play')}
 if([0,3,6,15].includes(i))await p.screenshot({path:'../../../outputs/phone28/'+i+'.png'})
 let n=await p.evaluate(()=>{
 const a=document.querySelector('#action'),bar=document.querySelector('input')
 if(a.disabled)return 0
 for(let k=0;k<a.length;k++){a.selectedIndex=k;a.onchange();for(let x of [125,500,980]){bar.value=x;bar.oninput()}}
 return a.length})
 total+=n;console.log(i,n)
}
await p.setViewportSize({width:844,height:390});await p.tap('#list button:nth-child(2)');await p.waitForFunction(()=>!document.querySelector('#play').disabled)
await p.screenshot({path:'../../../outputs/phone28/wide.png'})
console.log(total)
}finally{await browser.close()}
})()

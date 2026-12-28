const {chromium}=require('playwright-core')
;(async()=>{
let browser=await chromium.launch({channel:'chrome'})
try{
const p=await browser.newPage({offline:true})
await p.goto('file:///C:/Polyana/Dolya/Library/index.html')
for(let id of ['DI-0119','DI-0120']){
 await p.fill('#search',id)
 let card=p.locator('.card[data-id="'+id+'@v01"]')
 await card.waitFor()
 await card.scrollIntoViewIfNeeded()
 await card.locator('img').first().evaluate(i=>i.decode())
 console.log(id,await card.innerText())
}
}finally{await browser.close()}
})()

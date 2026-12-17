const assert=require('node:assert/strict')
const {visit,game}=require('./browser.cjs')
const {pathToFileURL}=require('node:url')
const {resolve,dirname,join}=require('node:path')
const root=dirname(resolve(process.argv[2]))
async function transfer(edition){
  // Fresh isolated contexts. No user's profile and no autosave shared between builds.
  const source=await visit(),target=await visit()
  try{
    await source.page.goto(pathToFileURL(join(root,'Версии',edition,'Устье.html')).href)
    for(const k of ['open:shorts','short:3','plan:2','route:4','order:light','assign','open:menu'])await source.click(k)
    const ready=source.page.waitForEvent('download')
    await source.click('download')
    const stream=await (await ready).createReadStream(),parts=[]
    for await(const part of stream)parts.push(part)
    const buffer=Buffer.concat(parts)
    await target.click('open:slots')
    await target.page.locator('#import').setInputFiles({name:'boat.json',mimeType:'application/json',buffer})
    await target.page.locator('dialog').waitFor({state:'hidden',timeout:4500})
    assert.equal(target.page.url(),game)
    const get=()=>target.page.evaluate(()=>JSON.parse(localStorage.getItem('ustye.autumn.3.slot.1')))
    assert.deepEqual(await get(),{...JSON.parse(buffer.toString('utf8')),version:3})
    await target.click('review')
    await target.click('seal')
    assert.match(await target.page.locator('dialog').innerText(),/212 \/ 212/)
    await target.click('open:ending')
    assert.match(await target.page.locator('dialog').innerText(),/Ключ остаётся дома/)
    await target.page.reload()
    await target.click('resume:1')
    assert.match(await target.page.locator('dialog').innerText(),/Ключ остаётся дома/)
    await target.check()
    console.log(edition+' → текущая · сохранение с приказом, взнос 212 и победа после перезапуска.')
  }finally{await source.browser.close();await target.browser.close()}
}
async function run(){
  for(const name of ['02','02a','02b'])await transfer(name)
}
run().catch(e=>{console.error(e);process.exitCode=1})

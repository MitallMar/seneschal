// Exercise the real packaged page over Chrome's local debugging pipe.
// No network port, existing browser, extension, or user's profile involved.
import {spawn} from 'node:child_process'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {mkdirSync,writeFileSync,readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const out=resolve(process.argv[2]||'../out'),frames=join(out,'frames')
const profile=resolve(process.argv[3]||join(out,'test-profile-'+Date.now()))
mkdirSync(frames,{recursive:true})
const chrome=spawn(process.env.CHART_BROWSER||'C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless','--remote-debugging-pipe','--no-first-run','--disable-sync','--disable-extensions',
  '--disable-background-networking','--disable-component-update','--disable-default-apps','--disable-gpu',
  '--disable-search-engine-choice-screen','--disable-features=Translate','--no-default-browser-check',
  '--user-data-dir='+profile,'about:blank'
],{stdio:['ignore','ignore','pipe','pipe','pipe'],windowsHide:true})
let seq=0,buf='',sessionId,errors=[],stderr=''
chrome.stderr.on('data',d=>stderr=(stderr+d).slice(-600))
const pending=new Map()
chrome.stdio[4].setEncoding('utf8')
chrome.stdio[4].on('data',chunk=>{
  buf+=chunk
  let i
  while((i=buf.indexOf('\0'))!==-1){
    const packet=JSON.parse(buf.slice(0,i));buf=buf.slice(i+1)
    if(packet.method==='Runtime.exceptionThrown') errors.push(packet.params.exceptionDetails.exception?.description||'page error')
    if(packet.method==='Network.requestWillBeSent'&&/^https?:/.test(packet.params.request.url))errors.push('network access')
    if(packet.id&&pending.has(packet.id))pending.get(packet.id)(packet)
  }
})
function call(method,params={},sid=sessionId) {
  const id=++seq
  return new Promise((ok,fail)=>{
    const timer=setTimeout(()=>fail(Error(method+' timeout '+stderr)),20000)
    pending.set(id,p=>{
      clearTimeout(timer);pending.delete(id)
      if(p.error)fail(Error(p.error.message))
      else ok(p.result)
    })
    chrome.stdio[3].write(JSON.stringify({id,method,params,sessionId:sid||undefined})+'\0')
  })
}
async function run(expression){
  const r=await call('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true})
  if(r.exceptionDetails)throw Error(r.exceptionDetails.exception?.description||'error')
  assert.deepEqual(errors,[])
  return r.result.value
}
const settle=()=>run('new Promise(ok=>requestAnimationFrame(()=>requestAnimationFrame(()=>ok(true))))')
const size=(width=1440,height=960)=>call('Emulation.setDeviceMetricsOverride',{width,height,deviceScaleFactor:1,mobile:false})
const sleep=ms=>new Promise(r=>setTimeout(r,ms))
async function open(){
  const url=pathToFileURL(join(out,'Atlas.html')).href
  const {targetId}=await call('Target.createTarget',{url:'about:blank'},null)
  ;({sessionId}=await call('Target.attachToTarget',{targetId,flatten:true},null))
  for(const name of ['Page','Runtime','Network'])await call(name+'.enable')
  await size()
  await call('Page.navigate',{url})
  for(let i=0;i<60;i++){
    if(await run("!!document.querySelector('#page canvas')"))return targetId
    await sleep(100)
  }
  throw Error('Atlas did not load')
}
const hash=data=>createHash('sha256').update(data).digest('hex')
const press=(...keys)=>run(`(()=>{for(const key of ${JSON.stringify(keys)}){
 const root=document.querySelector('dialog[open]')||document.getElementById('page')
 const el=[...root.querySelectorAll('button')].find(e=>e.dataset.a===key)
 if(!el||el.disabled||!el.getClientRects().length)throw Error('Unavailable '+key)
 el.click()
}document.activeElement?.blur();window.scrollTo(0,0)})()`)
const pageText=()=>run('document.getElementById("page").innerText')
async function shot(name){
  await settle()
  const data=Buffer.from((await call('Page.captureScreenshot',{format:'png'})).data,'base64')
  if(name)writeFileSync(join(frames,name+'.png'),data)
  return hash(data)
}
const select=(world,index=0)=>press('cases','world:'+world,'run:'+index)
try{
  let id=await open()
  console.log('Opened',await run('document.title'))
  await suite(id)
}finally{
  await call('Browser.close',{},null).catch(()=>chrome.kill())
}

async function suite(id){
  const results=[]
  async function snapshot(step,file){
    const png=await shot(file)
    const page=await run(`[document.title,document.querySelector('#page').outerHTML,document.querySelector('dialog').outerHTML,
      [...document.querySelectorAll('button')].map(b=>[b.title,b.ariaLabel,b.disabled]),
      document.querySelector('#notice').hidden?'':document.querySelector('#notice').textContent]`)
    const pair={step,png,dom:hash(JSON.stringify(page)),file:file||null}
    results.push(pair)
    return pair
  }
  async function reopenTab(){
    await call('Target.closeTarget',{targetId:id},null)
    id=await open()
    await press('load')
    assert.equal(await run("document.querySelector('#notice').textContent"),'Лист открыт')
  }
  async function blind(w){
    const f=w?'B':'A'
    await press('mode:map')
    await select(w)
    const states=[]
    const cmp=async(name,...keys)=>{
      if(keys.length)await press(...keys)
      states.push(await snapshot(name,['entry','plan','lost','opened','captain sight'].includes(name)?f+'-'+name.replace(' ','-'):null))
    }
    await cmp('entry')
    // Persist the erroneous interpretation itself before accepting a new sketch.
    await press('save')
    await reopenTab()
    await cmp('dead end reopened','lens:book')
    assert.match(await pageText(),/Тупик\?/)
    assert.equal(states[0].png,states.at(-1).png)
    await cmp('past I','v:1')
    await cmp('past II','v:2')
    await cmp('mage','v:3','lens:mage')
    await cmp('guide','lens:guide')
    await cmp('third party','lens:outside')
    await cmp('initial sight','lens:eyes')
    await cmp('west','lens:book','side:west')
    assert.match(await pageText(),/621 с/)
    await cmp('estimate','math')
    await cmp('conflict','close','side:east','mode:ledger')
    const pick=await run("document.querySelector('.sheet .foreign button').dataset.a")
    await cmp('selected sketch',pick)
    assert.match(await pageText(),/729 с/)
    await cmp('plan','mode:map')
    await cmp('zoom','plus','plus')
    await cmp('lost','reset','do:send/east','do:link')
    assert.equal(await run("document.querySelector('[data-a=\"do:signal\"]').disabled"),true)
    await cmp('papers','log')
    await press('close','save')
    assert.equal(await run("document.querySelector('#notice').textContent"),'Сохранено в этом браузере')
    const old=await run("document.querySelector('#page').outerHTML")
    await reopenTab()
    assert.equal(await run("document.querySelector('#page').outerHTML"),old)
    await cmp('opened')
    await cmp('disconnected book','mode:ledger')
    await press('mode:map','lens:eyes')
    const eyes=await snapshot('eyes-'+f,f+'-eyes')
    await cmp('captain sight','lens:rear')
    await cmp('no transfer','lens:book')
    await press('do:back','lens:book')
    const received=await snapshot('received-'+f,f+'-receipt')
    const text=await pageText()
    assert.match(text,w?/Завал/:/До поворота/)
    assert.equal(text.includes('320 с'),!w)
    await press('save')
    await reopenTab()
    await press('lens:book')
    const reloaded=await snapshot('reloaded-'+f)
    assert.equal(received.png,reloaded.png)
    assert.equal(received.dom,reloaded.dom)
    return {states,eyes,received}
  }
  const point=await run(`(()=>{const r=document.querySelector('canvas').getBoundingClientRect()
    return {x:r.x+r.width*393/960,y:r.y+r.height*445/570}})()`)
  for(const type of ['mousePressed','mouseReleased'])await call('Input.dispatchMouseEvent',{type,...point,button:'left',clickCount:1})
  assert.match(await pageText(),/621 с/)
  await call('Input.dispatchMouseEvent',{type:'mouseMoved',x:1,y:1})
  const a=await blind(0),b=await blind(1)
  for(const [i,p] of a.states.entries()) {
    assert.equal(p.dom,b.states[i].dom,p.step+' DOM')
    assert.equal(p.png,b.states[i].png,p.step+' pixels')
  }
  assert.notEqual(a.eyes.png,b.eyes.png)
  assert.notEqual(a.received.png,b.received.png)
  console.log('Equal screenshots and DOM including all hints:',a.states.length,'pairs. Observation and receipt diverged.')
  const controls=[]
  for(const world of [0,2]){
    await select(world)
    await press('do:send/east','do:signal','do:back','lens:book')
    const partial=await snapshot('bend-'+world)
    await press('do:deep/east','do:link')
    const pending=await snapshot('deep-'+world)
    await press('do:back','lens:book')
    const shore=await snapshot('shore-'+world,world?'C-far':'A-shore')
    assert.match(await pageText(),world?/Завал/:/33 с/)
    controls.push([partial,pending,shore])
  }
  for(const i of [0,1]){
    assert.equal(controls[0][i].png,controls[1][i].png)
    assert.equal(controls[0][i].dom,controls[1][i].dom)
  }
  assert.notEqual(controls[0][2].png,controls[1][2].png)
  console.log('Far obstacle: same bend and pending, different shore reports.')
  await select(0,2)
  await press('market','do:buy','market','do:meet')
  assert.match(await pageText(),/Мирон/)
  await press('do:send/west','do:back','lens:book')
  assert.match(await pageText(),/Завал/)
  await shot('05-drift')
  await select(1,1)
  await press('do:send/west','do:back','do:deep/west','do:back','do:order/west')
  assert.match(await pageText(),/2 мин 39 с/)
  await press('undo','do:order/home')
  assert.match(await pageText(),/3 мин 9 с/)
  await select(0,3)
  await press('lens:eyes','lens:book','do:link','do:signal','do:back')
  assert.match(await pageText(),/До поворота/)
  await select(0,4)
  await press('lens:guide','lens:book','do:send/east','do:back','do:deep/east','do:back','lens:book')
  assert.match(await pageText(),/[-−]47 с/)
  await shot('06-new-guide')
  await select(1,5)
  await press('team','do:replace')
  assert.match(await pageText(),/Яра/)
  console.log('Six presets, trade, split, signal, orders, handover OK')
  // Same starting situation and identical price + choice in both modes.
  for(const m of ['map','ledger']){
    await select(0)
    await press('mode:'+m)
    if(m==='map')await press('evidence')
    const pick=await run("document.querySelector('"+(m==='map'?'dialog':'.sheet')+" .foreign button').dataset.a")
    await press(pick)
    assert.match(await pageText(),/729 с/)
    await press('do:send/east','do:back','do:deep/east','do:back')
    assert.match(await pageText(),/747 с/)
    await press('do:order/east')
    assert.match(await pageText(),/0 мин 33 с/)
  }
  await select(0)
  await press('mode:map')
  for(const [w,h] of [[1440,960],[1280,720],[1024,768],[390,844]]){
    await size(w,h)
    await settle()
    const layout=await run(`[document.documentElement.clientWidth,document.documentElement.scrollWidth,
      Math.ceil(document.querySelector('button.strong').getBoundingClientRect().bottom),
      Math.ceil(document.querySelector('canvas').getBoundingClientRect().bottom)]`)
    assert.equal(layout[0],layout[1])
    console.log(w,h,'action bottom, map bottom',layout.slice(2))
    if(w>=1024)assert.ok(layout[2]<=h)
    await shot(w===1440?'01-chart':'view-'+w)
    await press('mode:ledger')
    assert.equal(await run('document.documentElement.scrollWidth-document.documentElement.clientWidth'),0)
    if(w===1440)await shot('02-sources')
    await press('mode:map')
  }
  await size()
  await press('lens:mage')
  await shot('03-mage')
  await press('lens:book','do:send/east','lens:eyes')
  await shot('04-eyes')
  assert.deepEqual(errors,[])
  writeFileSync(join(out,'screen-checks.json'),JSON.stringify(results,null,2))
  await gallery(results)
  console.log('Both layouts, 4 sizes, no script or HTTP errors. '+results.length+' snapshots.')
}

async function gallery(results){
  const framesData=[]
  function pair(name,text,left,right,label1='Мир А',label2='Мир Б',equal=null) {
    const read=n=>hash(readFileSync(join(frames,n+'.png')))
    const hashes=[read(left),read(right)]
    const same=hashes[0]===hashes[1]
    if(equal!==null) {
      assert.equal(same,equal)
      for(const [i,file] of [left,right].entries()){
        assert.equal(results.find(r=>r.file===file)?.png,hashes[i])
      }
    }
    const result=equal===null?'Сравнение вариантов':same?'Кадры совпадают побайтно':'Различие подтверждено'
    framesData.push({name,text,result,pair:[[left,label1],[right,label2]]})
  }
  const both=(name,desc,key,equal)=>pair(name,desc,'A-'+key,'B-'+key,'Мир А','Мир Б',equal)
  both('01 · Спор','Тихон записал тупик. По чертежу артели ход продолжается. Скрытые завалы в разных местах пока ничего не меняют.','entry',true)
  both('02 · Поправка','Принят чертёж. Оценка 729 с в обоих мирах. Идти к жиле по чужим словам группа пока не готова.','plan',true)
  both('03 · Вне связи','Передовой за плитой, капитан по-прежнему у зарубки. До получения доклада сведения не меняются.','lost',true)
  both('04 · Загрузка','Вкладка закрыта. В новой вкладке открыт сохранённый лист. Отряд ещё разделён.','opened',true)
  both('05 · Впереди','Игрок сменил взгляд. Слева видно продолжение, справа завал. В обоих случаях дальний берег остаётся за пределами обзора.','eyes',false)
  both('06 · В тылу','После переключения обратно глаза у зарубки видят один и тот же участок. Проводник ещё не вернулся.','captain-sight',true)
  both('07 · Доклад','Отряд собрался. В мире А можно проверить ход до воды. В мире Б пора искать другой вариант.','receipt',false)
  pair('08 · Дальше','В этих мирах первый поворот открыт одинаково. Лишь второй дозор обнаружил, что в одном из них за следующим изгибом завал.','A-shore','C-far','Мир А','Мир В',false)
  pair('Виды','Один спор. Схема показывает расположение, сверка позволяет выбрать источник с датами наблюдения и получения.','01-chart','02-sources','Схема','Сверка')
  pair('Проводники','Та же дорога и те же замеры. Время сверки меток у Яры оставило дефицит 47 с, у Тихона запас 33 с. Условные параметры пробы.','A-shore','06-new-guide','Тихон','Яра')
  const template=readFileSync(new URL('compare.html',import.meta.url),'utf8')
  const path=join(out,'Compare.html')
  writeFileSync(path,template.replace('/*pairs*/',JSON.stringify(framesData)))
  await call('Page.navigate',{url:pathToFileURL(path).href})
  for(let i=0;i<60&&!await run("!!document.querySelector('#frames img')");i++)await sleep(100)
  for(let i=0;i<framesData.length;i++){
    await run(`(async()=>{document.querySelector('[data-idx="${i}"]').click()
      await Promise.all([...document.images].map(x=>x.decode()))})()`)
    assert.equal(await run('document.images.length'),2)
  }
  await run("document.querySelector('[data-idx=\"6\"]').click()")
  await shot('07-compare')
  console.log('Comparison viewer: 10 pairs decoded.')
}

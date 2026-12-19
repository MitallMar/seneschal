// Exercise the real packaged page over Chrome's local debugging pipe.
// No network port, existing browser, extension, or user's profile involved.
import {spawn} from 'node:child_process'
import {resolve,join} from 'node:path'
import {pathToFileURL} from 'node:url'
import {existsSync,mkdirSync,writeFileSync,readFileSync} from 'node:fs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
const out=resolve(process.argv[2]||'../out/stage2'),frames=join(out,'frames')
const profile=resolve(process.argv[3]||join(out,'profile-'+Date.now()))
mkdirSync(frames,{recursive:true})
const chrome=spawn(process.env.CHART_BROWSER||'C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless','--mute-audio','--remote-debugging-pipe','--no-first-run','--disable-sync','--disable-extensions',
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
  const url=pathToFileURL(join(out,'Atlas2.html')).href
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
 const el=[...root.querySelectorAll('button')].find(e=>e.dataset.go===key)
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

try{
  let id=await open()
  console.log('Opened',await run('document.title'))
  await suite(id)
}finally{
  await call('Browser.close',{},null).catch(()=>chrome.kill())
}


async function suite(id){
  const pick=(key,value)=>run(`(()=>{
    const r=document.querySelector('dialog[open]')||document.getElementById('page')
    const el=r.querySelector('[data-pick="${key}"]')
    if(!el)throw Error('No control '+${JSON.stringify(key)})
    el.value=${JSON.stringify(String(value))}
    if(el.selectedIndex<0)throw Error('No choice '+${JSON.stringify(value)})
    el.dispatchEvent(new Event('change',{bubbles:true}))
  })()`)
  const start=async(world,scenario='default')=>{
    await press('cases')
    await pick('case.world',world)
    await pick('case.scenario',scenario)
    await press('new')
    assert.equal(await run('!!document.querySelector("dialog[open]")'),false)
  }
  async function checkLayout(){
    const r=await run(`[document.documentElement.clientWidth,document.documentElement.scrollWidth,
      [...document.querySelectorAll('main .panel')].filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>el.className),
      document.getElementById('notice').hidden?'':document.getElementById('notice').innerText]`)
    assert.equal(r[0],r[1])
    assert.deepEqual(r[2],[],'horizontal panel overflow')
    if(r[3])console.log('Notice',r[3])
  }
  const tabs=['chart','crew','review','archive','scout','market','passage','dara','years']
  for(const tab of tabs){
    await press('tab:'+tab)
    await checkLayout()
    await shot(tab)
    console.log(tab,(await run('document.querySelector("h2")?.textContent')))
  }
  if(process.argv.includes('--preview'))return
  const records=[]
  const clickPrefix=async prefix=>{
    const a=await run(`[...document.querySelectorAll('button[data-go]')].find(e=>!e.disabled&&e.dataset.go.startsWith('${prefix}'))?.dataset.go`)
    assert.ok(a,'Expected '+prefix)
    await press(a)
  }
  async function snapshot(step,key,save=false){
    await run("document.activeElement?.blur();window.scrollTo(0,0)")
    const png=await shot(save?key+'-'+step:null)
    const details=await run(`[document.title,document.getElementById('page').outerHTML,document.getElementById('dialog').outerHTML,document.getElementById('notice').hidden?'':document.getElementById('notice').textContent,[...document.querySelectorAll('button,select,input')].map(e=>[e.title,e.disabled,e.value,e.ariaLabel])]`)
    const pair={step,key,png,dom:hash(JSON.stringify(details)),saved:save}
    records.push(pair)
    return pair
  }
  const enabled=key=>run(`!![...document.querySelectorAll('button')].find(e=>e.dataset.go==='${key}'&&!e.disabled)`)
  const verifyText=async expr=>{
    const t=await pageText()
    assert.ok(expr.test(t),expr+' missing: '+t.slice(-300))
  }
  const checkpoint=async()=>{
    const old=await run('document.querySelector("#page").outerHTML')
    await press('save')
    assert.match(await run('document.querySelector("#notice").textContent'),/Сохранено/)
    await call('Target.closeTarget',{targetId:id},null)
    id=await open()
    await press('load')
    assert.equal(await run('document.querySelector("#notice").textContent'),'Поход открыт')
    const copied=await run('document.querySelector("#page").outerHTML')
    assert.equal(hash(old),hash(copied),'Save/load projection mismatch')
  }
  async function twins(world){
    const same=[],different=[]
    const cmp=async(name,keys=[],save=false)=>{
      if(keys.length)await press(...keys)
      same.push(await snapshot(name,world,save))
    }
    await start(world)
    await cmp('opening',[],true)
    await press('layer:layers','layer:alerts','layer:alternates')
    await pick('goal','Кострище')
    await cmp('knownOnly',[],true)
    await checkpoint()
    await cmp('layersSaved')
    await cmp('era',['tab:years'])
    await start(world)
    await cmp('dispute',['tab:review'])
    await cmp('journal',['logs'])
    await cmp('personal',['close','tab:crew'])
    await cmp('age',['tab:archive'])
    await cmp('price',['tab:market'])
    await cmp('resale',['bench:sale'])
    await cmp('sources',['bench:journal'])
    await cmp('proposals',['tab:passage'])
    await cmp('oldTimer',['tab:chart','zoom:1'])
    await cmp('sight',['lens:eyes'])
    await cmp('order',['tab:scout'])
    await pick('k','east');await pick('radio','0')
    await cmp('alone',['send'],true)
    assert.equal(await enabled('team:report'),false)
    await checkpoint()
    await cmp('reopened',[],true)
    await cmp('outgoing',['tab:market','bench:sale'])
    await cmp('pendingPrice',['bench:offers'])
    await cmp('pendingRoutes',['tab:passage'])
    await press('tab:scout','lens:eyes')
    different.push(await snapshot('eyes',world,true))
    await press('patrolSheet')
    different.push(await snapshot('private',world,true))
    await cmp('noTransfer',['lens:captain'],true)
    await cmp('noSignal',['tab:chart','lens:captain'])
    await press('team:return')
    different.push(await snapshot('delivered',world,true))
    await checkpoint()
    await press('tab:chart')
    different.push(await snapshot('afterLoad',world))
    await start(world,'fork')
    await press('tab:scout','job:evacuation')
    await pick('k','east');await pick('pair','1');await pick('radio','0')
    await cmp('unshared',['send','team:silent'])
    await cmp('leftPrivate',['tab:crew','guideMenu','guide:death','tab:chart'])
    await checkpoint()
    await cmp('later',['retreat','retreat','tab:archive','depart'])
    await start(world,'dead')
    await cmp('dead',[],true)
    await checkpoint()
    await cmp('deadReopened')
    await press('tab:scout');await pick('k','west');await pick('radio','0')
    await cmp('deadAway',['send'])
    await press('team:return')
    different.push(await snapshot('deadReport',world,true))
    assert.equal(await enabled('start:west'),false)
    await press('tab:passage')
    assert.equal(await enabled('start:west'),false)
    await start(world,'pass')
    await cmp('quick',[],true)
    await press('start:inner.neck.west')
    different.push(await snapshot('stopped',world,true))
    if(world==='A'){
      await checkpoint()
      await press('resume:manual')
    }
    await start(world,'dara')
    await cmp('messenger')
    await cmp('search',['dara:help'])
    await cmp('missing',['dara:scout:short'],true)
    await press('daraEyes')
    different.push(await snapshot('daraSight',world))
    await cmp('daraNoReport',['daraBook'])
    await checkpoint()
    await press('dara:receive')
    different.push(await snapshot('daraReport',world,true))
    return {same,different}
  }
  const a=await twins('A'),b=await twins('B')
  for(const [i,n] of a.same.entries()){
    assert.equal(n.dom,b.same[i].dom,n.step+' DOM')
    assert.equal(n.png,b.same[i].png,n.step+' screen')
  }
  for(const [i,n] of a.different.entries())assert.notEqual(n.png,b.different[i].png,n.step+' should differ')
  console.log('A/B',a.same.length,'identical PNG+DOM,',a.different.length,'different after observations')
  const far=[]
  for(const w of ['A','C']){
    await start(w,'fork');await press('tab:scout');await pick('k','east')
    await press('send','team:report','team:return')
    const first=await snapshot('turn',w,true)
    await press('tab:scout','job:mark','send','team:radio')
    const second=await snapshot('far-pending',w)
    await press('team:return')
    const last=await snapshot('far',w,true)
    far.push([first,second,last])
  }
  for(let i=0;i<2;i++)for(const key of ['png','dom'])assert.equal(far[0][i][key],far[1][i][key])
  assert.notEqual(far[0][2].png,far[1][2].png)
  console.log('A/C same after bend and once split; different after remote survey')
  await start('A','fork')
  await press('tab:scout','job:hazard');await pick('k','neck')
  await press('send','team:return','layer:layers','layer:alerts')
  await pick('goal','Кострище')
  await verifyText(/скрежет/)
  await shot('layers')
  await checkpoint()
  await start('A','fork')
  await press('tab:scout','job:bypass')
  await pick('k','west')
  await pick('alternate','east')
  await press('send','team:return','tab:market')
  await verifyText(/Место в тайне/)
  await press('bench:sale')
  await clickPrefix('exchange:')
  await verifyText(/Сделки|сделки/)
  await start('A','blank')
  await press('layer:layers','layer:alerts')
  assert.equal(await run('document.querySelector("[data-pick=goal]").options.length'),1)
  await press('layer:layers')
  await press('walk:inner','k:neck','walk:neck','tab:crew','writer:2','audit')
  await shot('crew-matrix')
  await press('close','pressure:dark','pressure:rush','pressure:tired','pressure:fight','pressure:poison','personal')
  await shot('mage')
  await press('tab:chart','retreat','retreat','tab:archive')
  await pick('ink','spell');await pick('days',3650)
  await press('depart','tab:archive')
  await pick('version','0')
  await checkpoint()
  await press('restore:0','age')
  await shot('ink-trials')
  await press('close')
  for(const f of ['bearing','length','loop','miss','merge','duplicate','position','lost']){
    await press('tab:review','exercises','error:'+f)
    if(['merge','loop','duplicate'].includes(f))await clickPrefix('decide:correct:')
    if(['lost','position'].includes(f))await press('tab:chart','locate:match')
    if(f==='bearing'){await clickPrefix('decide:expert:');await press('decide:doubt');await checkpoint()}
  }
  console.log('Exercise controls, edition restoration, ledger and ink OK')
  await start('A','fork')
  await press('tab:scout','job:missing')
  await pick('k','east');await pick('pair','1');await pick('problem','missing')
  await press('send','team:search','team:silent','tab:crew','guideMenu','guide:leave')
  await verifyText(/Яра/)
  await start('B','trade')
  await press('bench:journal')
  await clickPrefix('verify:charts-Перекупщик')
  await verifyText(/Подлог/)
  await press('bench:offers','buy:wardens','bench:sale')
  await clickPrefix('sell:')
  await checkpoint()
  await press('value')
  await shot('trade-trials')
  await press('close')
  await start('A','returning')
  await press('start:neck.inner')
  await verifyText(/уступе/)
  await checkpoint()
  await shot('wounded')
  await press('resume:assist')
  await verifyText(/Наняты носильщики/)
  await checkpoint()
  assert.equal(await enabled('resume:assist'),false)
  await start('A','dara')
  await press('dara:help','dara:scout:short','dara:receive','dara:travel:relay','dara:travel:relay')
  await verifyText(/Успели/)
  await shot('evacuated')
  await checkpoint()
  await press('contract')
  await shot('contract')
  await press('close','resetDara')
  await pick('limit','14400')
  await press('dara:help','dara:travel:oral','dara:travel:oral')
  await verifyText(/Срок выноса/)
  await press('resetDara','dara:ignore','resetDara','dara:decline','tab:years')
  await pick('hist.span',50);await pick('hist.map','amber');await pick('hist.count',24)
  await press('history:common')
  await checkpoint()
  console.log('Missing pair, departure, resale, wounded, Dara, 50 years OK')
  await start('A')
  for(const [width,height] of [[1280,720],[1024,768],[390,844]]){
    await size(width,height)
    for(const t of tabs){
      await press('tab:'+t);await settle()
      await checkLayout()
      if(t==='chart'||t==='market'&&width===390)await shot(t+'-'+width)
    }
  }
  await size()
  assert.deepEqual(errors,[])
  const long=join(out,'long-save.json')
  if(existsSync(long)){
    await call('Target.closeTarget',{targetId:id},null)
    id=await open()
    const saved=readFileSync(long,'utf8')
    const item=JSON.stringify({s:saved,ui:{tab:'archive',version:0}})
    await run('localStorage.setItem("ustye/charts/atlas2/version1",'+JSON.stringify(item)+')')
    await press('load')
    assert.equal(await run('document.querySelector("[data-pick=version]").options.length'),101)
    await pick('version','99')
    await checkpoint()
    const serialized=await run('JSON.parse(localStorage.getItem("ustye/charts/atlas2/version1")).s')
    assert.equal(hash(serialized),hash(saved))
    await pick('version','0')
    await shot('century')
    console.log('100 expedition slot after closing and reopening:',Buffer.byteLength(saved),'bytes match')
  }
  writeFileSync(join(out,'screen-checks.json'),JSON.stringify(records,null,2))
  await gallery(records)
  await regression()
  assert.deepEqual(errors,[])
  console.log('4 sizes, no script or HTTP errors. '+records.length+' signatures.')
}

async function regression(){
  const old=resolve(out,'..','Atlas.html')
  if(!existsSync(old)){console.log('For first-stage browser checks place stage2 under out alongside Atlas.html');return}
  const manifest=join(out,'stage1-manifest.json')
  if(existsSync(manifest)){
    const list=JSON.parse(readFileSync(manifest,'utf8').replace(/^\uFEFF/,''))
    for(const f of list)assert.equal(hash(readFileSync(resolve(out,'..',f.file))),f.Hash.toLowerCase(),f.file)
    console.log('Stage 1 intact:',list.length,'original hashes')
  }
  await call('Page.navigate',{url:pathToFileURL(old).href})
  for(let i=0;i<60&&!await run("!!document.querySelector('[data-a]')");i++)await sleep(100)
  const play=(...actions)=>run(`(()=>{for(const key of ${JSON.stringify(actions)}){
    const button=[...document.querySelectorAll('button[data-a]')].find(e=>e.dataset.a===key)
    if(!button||button.disabled)throw Error(key)
    button.click()
  }})()`)
  await play('do:send/east','do:link','save')
  await call('Page.reload',{ignoreCache:true})
  await sleep(220)
  for(let i=0;i<60&&!await run("!!document.querySelector('[data-a]')");i++)await sleep(100)
  await play('load')
  assert.match(await pageText(),/Связи нет/)
  await play('do:back','do:deep/east','do:back')
  assert.match(await pageText(),/747 с/)
  console.log('Stage 1 real file disconnected save, reload and passage OK')
}
async function gallery(records){
  const pairs=[]
  const match=(title,desc,first,second,expected=null,one='Мир А',two='Мир Б')=>{
    const names=[first,second]
    const hashes=names.map(n=>hash(readFileSync(join(frames,n+'.png'))))
    if(expected!==null){
      assert.equal(hashes[0]===hashes[1],expected,title)
      names.forEach((name,i)=>assert.equal(records.find(r=>r.key+'-'+r.step===name)?.png,hashes[i]))
    }
    const result=expected===null?'Сравнение опыта':expected?'Изображения совпали побайтно':'Различие подтверждено'
    pairs.push({name:title,text:desc,pair:[[first,one],[second,two]],result})
  }
  match('Карта','Одинаковые записи, разные скрытые препятствия. На листе виден и сомнительный чертёж.','A-opening','B-opening',true)
  match('Слои','Подсветка пути к кострищу и включённые сообщения об угрозах совпадают в обоих мирах.','A-knownOnly','B-knownOnly',true)
  match('Разделение','Одиночка отправлен за поворот. Связи нет, ожидание одинаково.','A-alone','B-alone',true)
  match('Загрузка','Вкладку закрыли, открыли новую и восстановили поход с разведчиком впереди.','A-reopened','B-reopened',true)
  match('Глазами дозора','В одном случае ход продолжается, во втором путь перекрыт. Берег ещё не проверен.','A-eyes','B-eyes',false)
  match('Личный лист','Проводник уже сделал свою запись. Только у него изменилась линия.','A-private','B-private',false)
  match('У капитана','Взгляд игрока вернулся к капитану. Копии ещё в пути.','A-noTransfer','B-noTransfer',true)
  match('После встречи','Полученные отметки впервые меняют выбор отряда.','A-delivered','B-delivered',false)
  match('Тупик в дневнике','Автор дневника назвал тупиком изгиб в 29 м. Исходную ошибку можно проверить, не раскрывая весь ход.','A-dead','B-dead',true)
  match('За отметкой','В первом мире обнаружен более дальний завал. Во втором дозор миновал изгиб, но до цели не дошёл.','A-deadReport','B-deadReport',false)
  match('Первый изгиб','В обоих случаях дозор прошёл первый поворот. Никаких гарантий за ним.','A-turn','C-turn',true,'Мир А','Мир В')
  match('У берега','После длинной вылазки только в одном мире отряд получил схему до воды.','A-far','C-far',false,'Мир А','Мир В')
  match('Переход','Предложения по купленному листу одинаковы до исполнения.','A-quick','B-quick',true)
  match('Прерывание','В одном случае произошла остановка, в другом дошли. Счета различаются только после события.','A-stopped','B-stopped',false)
  match('Дара','Поиск идёт после сообщения о пропаже. Ответ ещё не пришёл.','A-missing','B-missing',true)
  match('Дозор Дары','Новое сообщение позволяет выбрать дальнейшие действия.','A-daraReport','B-daraReport',false)
  match('Шесть листов','Те же шесть отрезков при смене условий. Оценку ошибки видит только испытатель.','crew','crew-matrix',null,'Отряд','Контрольный круг')
  match('Выгода','Цену покупки сравнивают с затратами на подтверждение и риском напрасного выхода.','market','trade-trials',null,'Продавцы','Контрольный опыт')
  match('Старение','Долговечность материала и пригодность сведений — независимые величины.','archive','ink-trials',null,'Архив','Контрольные листы')
  match('Возвращение с Дарой','По мере получения новых наблюдений схема различает проверенный обход, перекрытую арку и устное описание.','dara','evacuated',null,'До поиска','После выноса')
  const template=readFileSync(new URL('../compare.html',import.meta.url),'utf8')
  const file=join(out,'Compare2.html')
  writeFileSync(file,template.replaceAll('Atlas.html','Atlas2.html').replace('опыт 06','опыт 06 / II')
    .replace('Что узнал капитан','Как меняются сведения').replace('/*pairs*/',()=>JSON.stringify(pairs)))
  await call('Page.navigate',{url:pathToFileURL(file).href})
  for(let i=0;i<60&&!await run("!!document.querySelector('#frames img')");i++)await sleep(100)
  for(let i=0;i<pairs.length;i++){
    await run(`(async()=>{document.querySelector('[data-idx="${i}"]').click()
      await Promise.all([...document.images].map(x=>x.decode()))})()`)
    assert.equal(await run('document.images.length'),2)
  }
  console.log('Comparison gallery:',pairs.length,'pairs decoded')
}

// Изолированный браузерный профиль. Никаких внешних страниц и звука.
import {createRequire} from "node:module"
import {readFileSync,mkdirSync,writeFileSync,existsSync} from "node:fs"
import {resolve,dirname,join} from "node:path"
import {fileURLToPath,pathToFileURL} from "node:url"
import {createHash} from "node:crypto"
import assert from "node:assert/strict"
import {cases} from "./cases.mjs"
import {people,dararequest,clone} from "./world.mjs"
import {checkpoints} from "./checkpoints.mjs"
import {openSession,simulate,readIndividual,exchange} from "./session.mjs"
import {templates,schoolsOfPractice} from "./variants.mjs"

const src=dirname(fileURLToPath(import.meta.url))
const out=resolve(process.argv[2]||join(src,"../../../../out/stage2"))
const frames=join(out,"frames")
const html=join(out,"Classes04-stage2.html")
const executablePath=process.argv[3]||"C:/Program Files/Google/Chrome/Application/chrome.exe"
const requireQA=createRequire(join(out,"qa","browser.cjs"))
const {chromium}=requireQA("playwright-core")
const browser=await chromium.launch({executablePath,headless:true,args:["--mute-audio","--no-first-run"]})
const errors=[],requests=[],stats=[],shots=[],overflows=[]
const url=pathToFileURL(html).href
const viewports=[[1440,950],[1120,880],[830,970],[768,1024],[390,844],[320,760]]
let u,actionCount=0
const loc=query=>u.locator(query)
const button=(act,val=null)=>loc(`[data-act="${act}"]`+(val===null?"":`[data-val="${val}"]`)).first()
const key=k=>loc(`[data-key="${k}"]`).first()
const modalButton=act=>loc(`dialog[open] [data-act="${act}"]`).first()
async function ab(act,val=null){
 const el=button(act,val)
 await el.click()
 actionCount++
 await noError()
}
async function set(k,value){
 const l=key(k)
 const type=await l.evaluate(el=>el.type)
 if(type==="checkbox"){if(await l.isChecked()!==value)await l.click()}
 else if(type.startsWith("select"))await l.selectOption(String(value))
 else{
  await l.fill(String(value))
  await l.press("Tab")
  if(type==="number")await u.waitForTimeout(170)
 }
 actionCount++
 await noError()
}
const text=async q=>(await loc(q).innerText()).replace(/\s+/g," ").trim()
const read=async()=>openSession(await u.evaluate(()=>localStorage.getItem("classes.stage2.autosave")))
async function noError(){
 const problem=await loc(".error:visible").first().textContent({timeout:10}).catch(()=>null)
 assert(!problem,problem)
 assert(!errors.length,errors.join("\n"))
}
async function size(width,height){await u.setViewportSize({width,height})}
async function frame(name,w,h,top=true){
 if(w)await size(w,h)
 if(top)await u.evaluate(()=>window.scrollTo(0,0))
 await u.evaluate(()=>document.fonts.ready)
 await u.evaluate(()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r))))
 await u.screenshot({path:join(frames,name+".png"),animations:"disabled"})
 shots.push(name)
}
async function widthCheck(label){
 const probe=await u.evaluate(()=>{
  const body=document.documentElement
  const x=body.scrollWidth-body.clientWidth
  const beyond=[...document.querySelectorAll("main *:not(svg *),header *,nav *,dialog[open] *")].filter(el=>{
   if(el.closest(".table-wrap,textarea,svg")||!el.getClientRects().length)return false
   const rect=el.getBoundingClientRect()
   return rect.left<-1||rect.right>body.clientWidth+1
  }).map(el=>el.tagName+"."+el.className).slice(0,4)
  const containers=[...document.querySelectorAll("main .card,main .member,main .tab,main .classrow,main .heading,main .identity,dialog .pickrow")]
   .filter(el=>el.scrollWidth>el.clientWidth+2).map(el=>el.className).slice(0,3)
  return {x,beyond,containers,width:body.clientWidth}
 })
 if(probe.x>0||probe.beyond.length||probe.containers.length)overflows.push({label,...probe})
 const content=await text("main")
 assert(!content.includes("undefined")&&!content.includes("NaN"))
 stats.push([label,probe.width])
}
async function fold(id,open=true){
 const d=loc('[data-fold="'+id+'"]').first()
 if(await d.evaluate(el=>el.open)!==open)await d.locator("summary").first().click()
}
async function openPage(){
 const p=await browser.newPage({viewport:{width:1440,height:950},locale:"ru-RU",acceptDownloads:true})
 p.on("pageerror",err=>errors.push(err.message))
 p.on("console",m=>{if(m.type()==="error")errors.push(m.text())})
 p.on("request",r=>{if(!r.url().startsWith("file:")&&!r.url().startsWith("blob:"))requests.push(r.url().split(":")[0])})
 p.setDefaultTimeout(5200)
 await p.goto(url)
 await p.locator(".member").first().waitFor()
 return p
}
async function withDownload(el){
 const incoming=u.waitForEvent("download")
 await el.click()
 const download=await incoming
 const stream=await download.createReadStream(),parts=[]
 for await(const p of stream)parts.push(p)
 return Buffer.concat(parts)
}
async function upload(buf){
 await loc("#file").setInputFiles({name:"classes.json",mimeType:"application/json",buffer:buf})
 await u.waitForTimeout(80)
}
async function layouts(){
 u=await openPage()
 assert.equal(await loc(".member").count(),6)
 for(const [w,h] of viewports){
  await size(w,h)
  await ab("page","roster")
  await widthCheck("roster")
  await ab("create","add")
  await widthCheck("birth")
  for(const id of ["hero","training","trial","catalog","archive"]){
   await ab("page",id)
   await widthCheck(id)
  }
 }
 console.log("Проверены размеры",stats.length,"замечания",JSON.stringify(overflows))
 await ab("page","roster")
 await frame("01-roster",1440,950)
 await frame("02-roster-mobile",390,844)
 await ab("select","classes.member.3")
 assert((await text("#selected .identity")).includes("Мирен"))
 await set("h.line","right")
 await ab("page","trial")
 const nearby=simulate(await read())
 await ab("pinTrial")
 await ab("page","roster")
 await set("h.line","center")
 await ab("page","trial")
 const apart=simulate(await read())
 assert(nearby.mana>apart.mana||nearby.unprotected>apart.unprotected||nearby.stone>apart.stone)
 assert(await loc(".comparison").isVisible())
 assert((await text(".comparison")).includes("Мирен · место · Справа → В центре"))
 await loc(".comparison").evaluate(el=>el.scrollIntoView({block:"start"}))
 await frame("09-compare-mobile",390,844,false)
 await ab("unpinTrial")
 await frame("03-trial",1440,950)
 await ab("page","roster")
 await ab("create","start")
 await ab("folk","elf")
 await frame("04-birth",1280,950)
 await ab("page","training")
 await frame("05-school",1360,964)
 await ab("page","hero")
 await frame("06-hero",1120,965)
 await ab("page","catalog")
 await frame("07-arts",1440,1000)
 await ab("page","roster")
 await ab("picker")
 await size(390,844)
 await widthCheck("pick")
 await frame("08-hire-mobile",390,844)
 await ab("dismiss")
 await u.close()
}
async function createAndTrain(){
 u=await openPage()
 await ab("create","start")
 for(const [k,p] of Object.entries(people)){
  await ab("folk",k)
  assert((await text(".birth .notice")).includes(p.name))
  if(k==="tull")assert.equal(await loc('[data-key="d.talent"]').count(),0)
 }
 await ab("folk","human")
 await set("d.name","Яра")
 await set("d.talent",true)
 await set("d.career","T")
 await set("d.mentor","V")
 await set("d.past","I")
 await set("d.mark","night")
 await ab("method","points")
 await ab("subtract","0")
 assert(await button("birth").isDisabled())
 await ab("addpoint","4")
 assert(await button("birth").isEnabled())
 await ab("method","prologue")
 await set("answer.0",1)
 await set("answer.1",2)
 await ab("birth")
 let s=await read()
 assert.equal(s.team.phase,"service")
 assert.equal(s.team.roster[0].name,"Яра")
 assert.equal(s.team.roster[0].career,"T")
 assert.equal(s.team.roster[0].mark,"night")
 assert(await key("service.0").isDisabled())
 assert.equal(await key("service.0").inputValue(),"1")
 for(let n=0;n<4;n++)await ab("service")
 s=await read()
 assert.equal(s.team.phase,"captain")
 assert.equal(s.team.service.length,3)
 await ab("page","hero")
 await set("h.duty","ward")
 await set("h.line","left")
 await set("gear.crystal",true)
 await set("gear.relic",true)
 await ab("page","training")
 await set("h.plan","pair")
 await set("h.second","V")
 await set("u.deep",true)
 await ab("years",50)
 await ab("advance")
 s=await read()
 assert.equal(s.team.year,3315)
 const h=s.team.roster[0]
 assert(h.spells.length>=10&&h.equipment.includes("crystal"))
 await ab("undo")
 assert.equal((await read()).team.year,3265)
 await ab("advance")
 assert.equal((await read()).team.year,3315)
 await ab("rest")
 await ab("page","hero")
 await set("team.mode","one")
 await set("h.pin","T3")
 await set("enabled.T3",false)
 assert((await read()).team.roster[0].blocked.includes("T3"))
 await set("enabled.T3",true)
 await ab("page","catalog")
 await set("u.query","Сдвиг плиты")
 assert.equal(await loc(".ability").count(),1)
 await ab("witness","T1")
 assert((await text("dialog")).includes("Учебная проба".toUpperCase()))
 await ab("dismiss")
 await ab("page","archive")
 await ab("saveperson")
 await set("u.label","Яра после службы")
 await ab("store","person")
 await ab("save")
 await set("u.label","Пятьдесят лет")
 await ab("store","team")
 assert.equal(await loc(".saveentry").count(),2)
 const savedTeam=await withDownload(button("exportTeam")),savedHero=await withDownload(button("exportHero"))
 assert.equal(openSession(savedTeam.toString()).team.year,3315)
 assert.equal(readIndividual(savedHero.toString()).hero.name,"Яра")
 await u.reload()
 assert.equal((await read()).team.year,3315)
 await ab("page","archive")
 await ab("template","trio")
 assert.equal(await loc(".member").count(),3)
 await upload(savedTeam)
 assert.equal((await read()).team.year,3315)
 await upload(savedHero)
 await ab("install")
 assert.equal((await read()).team.roster[0].name,"Яра")
 await ab("page","archive")
 await ab("openRecord",0)
 assert.deepEqual((await read()).team,openSession(savedTeam.toString()).team)
 await upload(Buffer.from('{"version":"нет"}'))
 assert(await loc("#toast.error").isVisible())
 assert.equal((await read()).team.year,3315)
 await u.close()
 console.log("Герой, годы, архив, экспорт и импорт прошли")
}

async function verifyCheckpoints(){
 u=await openPage()
 await size(1120,880)
 for(const [name,expected] of Object.entries(checkpoints())){
  await upload(readFileSync(join(out,"saves",name+".json")))
  const session=await read()
  assert.deepEqual(session,expected,name+" · несовпадение после импорта")
  await ab("page","trial")
  await fold("receipt")
  const saved=JSON.parse((await withDownload(button("exportReceipt"))).toString())
  assert.deepEqual(saved,JSON.parse(JSON.stringify(exchange(expected))),name+" · различаются назначения и ответ браузера")
  if(name==="04-return")assert.equal(await button("settle").count(),0)
  await widthCheck("контрольный файл "+name)
 }
 await u.close()
 console.log("Проверены семь сохранений и соответствие ответов браузера расчёту из исходников")
}
async function testOrders(){
 u=await openPage()
 await ab("page","trial")
 const baseline=simulate(await read())
 assert.equal(baseline.status,"ready")
 await ab("pinTrial")
 await set("c.policy","save")
 await ab("daraOptions")
 assert.equal(await loc(".dara-row").count(),12)
 await ab("rescuers",0)
 assert.equal((await read()).team.roster.length,5)
 assert.equal((await read()).config.policy,"save")
 await fold("courier")
 const updated={...dararequest,event_id:"classes.receiver",level:7,report:"Получена новая отметка <проверить>"}
 await loc("#request").fill(JSON.stringify(updated))
 await ab("request")
 assert((await text(".letter")).includes(updated.report))
 assert((await text(".comparison")).includes("Разные события"))
 await ab("swapTrial")
 await ab("unpinTrial")
 assert.equal((await read()).request.event_id,dararequest.event_id)
 await fold("receipt")
 const download=JSON.parse((await withDownload(button("exportReceipt"))).toString())
 assert.equal(download.outcome.event_id,dararequest.event_id)
 assert.equal(download.outcome.contact_confirmed,false)
 await fold("settle")
 assert(await button("settle").isDisabled())
 await set("u.confirmed",true)
 await set("u.rescued",true)
 await ab("settle")
 assert.equal((await read()).team.fame.rescue,1)
 await u.reload()
 await ab("page","trial")
 assert.equal(await button("settle").count(),0)
 assert((await text("main")).includes("уже зачтена"))
 for(const kind of Object.keys(cases)){
  await set("s.kind",kind)
  assert((await text(".result h2")).includes(cases[kind][0]))
  const state=await read()
  assert.equal(await loc(".steps .step").count(),simulate(state).steps.length)
 }
 await set("s.kind","scout")
 await fold("orders")
 await set("c.tools",false)
 assert((await text(".result")).includes("инструмента"))
 await set("c.tools",true)
 await set("c.deadline",20)
 assert((await text(".result")).includes("Время истекло"))
 await ab("resetTrial")
 await fold("assignment")
 await set("c.against","vein")
 await set("c.prioritize","classes.member.0")
 assert.equal(simulate(await read()).steps.at(-1).who,"Радан")
 await fold("custom")
 const job=JSON.parse(await loc("#custom").inputValue())
 job.id="classes.external"
 job.title="Два осмотра"
 job.steps=[job.steps[1],job.steps[1]]
 await loc("#custom").fill(JSON.stringify(job))
 await ab("custom")
 assert.equal(await loc(".steps .step").count(),2)
 await ab("clearCustom")
 assert.equal(await loc(".steps .step").count(),4)
 await u.close()
 console.log("Пятёрки, подмена входа, занятость, исход и повтор пройдены")
}
async function groupSize(){
 u=await openPage()
 await size(390,844)
 for(const i of [6,7,8,9]){
  await ab("picker","")
  await ab("hire",i)
 }
 assert.equal(await loc(".member").count(),10)
 await ab("page","trial")
 assert((await text(".result")).includes("Остаётся на поверхности"))
 await set("s.kind","caravan")
 assert.equal(simulate(await read()).people.length,10)
 await ab("page","roster")
 for(let i=10;i>3;i--){
  await loc(".member").last().click()
  await ab("remove")
 }
 assert.equal(await loc(".member").count(),3)
 await loc(".member").last().click()
 assert(await button("remove").isDisabled())
 await ab("page","hero")
 await ab("leader")
 const changed=await read()
 assert.notEqual(changed.team.leader,"classes.member.0")
 await ab("page","roster")
 await ab("picker","")
 await set("u.sandbox",false)
 const check=await loc(".pickrow button:disabled").count()
 assert(check>1)
 await ab("dismiss")
 await ab("page","archive")
 for(const k of Object.keys(templates)){
  await ab("template",k)
  await widthCheck("template "+k)
  if(k==="relic"){
   await ab("page","trial")
   assert.equal(simulate(await read()).status,"ready")
   await fold("local")
   await set("p.liveWard",true)
   const result=simulate(await read())
   assert.equal(result.status,"unprotected")
   assert.equal(result.unprotected,9)
   await widthCheck("участок требует мага")
   await set("p.wardNeeded",false)
   assert.equal(simulate(await read()).status,"ready")
  }
  await ab("page","archive")
 }
 for(const [key,[name,kind,brief,codes]] of Object.entries(schoolsOfPractice)){
  await ab("practice",key)
  const r=simulate(await read())
  for(const code of codes)assert(r.steps.some(z=>z.code===code),code)
  await widthCheck("особое "+key)
  await ab("page","archive")
 }
 await u.close()
 console.log("Телефон · подбор 3–10, все шаблоны, передача командования")
}
try{
 mkdirSync(frames,{recursive:true})
 await layouts()
 await createAndTrain()
 await testOrders()
 await groupSize()
 await verifyCheckpoints()
 assert.deepEqual(errors,[])
 assert.deepEqual(requests,[])
 assert.deepEqual(overflows,[])
 const evidence={sha256:createHash("sha256").update(readFileSync(html)).digest("hex"),chrome:browser.version(),
  actions:actionCount,viewports,layoutChecks:stats.length,errors,requests,overflows,shots}
 writeFileSync(join(frames,"qa.json"),JSON.stringify(evidence,null,2)+"\n")
 console.log(JSON.stringify(evidence))
}catch(e){
 if(u&&!u.isClosed())console.error(u.url().slice(0,5),await u.title(),(await text("#toast")).slice(0,200))
 throw e
}finally{await browser.close()}

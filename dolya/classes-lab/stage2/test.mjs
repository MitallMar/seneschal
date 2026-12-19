import assert from "node:assert/strict"
import {readFileSync} from "node:fs"
import {test} from "node:test"
import {attrs,people,gear,tracks,marks,lessons,sum,dararequest,clone} from "./world.mjs"
import {arts,indexArts,trainingLabel,needLabel,priceLabel,yieldLabel} from "./arts.mjs"
import {makeHero,newTeam,graduate,service,study,passYears,grade,usableRank,knownArt,award,saveTeam,loadTeam,switchMember,condition,kinship,rehearse,capacity,recover,recruitment,preparation} from "./heroes.mjs"
import {findWitness,compareMethod} from "./witnesses.mjs"
import {eventInput,sampleTeam,recruit,cases,parseDara,generatedTeam} from "./cases.mjs"
import {setupField,runEvent,receipt,settle} from "./field.mjs"
import {intentMap,legacyDispatch,mapToKit} from "./bridge.mjs"

test("Одинаковый объём характеристик, разные основания выбора",()=>{
 const heroes=["biography","prologue","points"].map(method=>makeHero({method}))
 for(const h of heroes)assert.equal(sum(Object.values(h.stats)),28)
 assert.equal(new Set(heroes.map(h=>JSON.stringify(h.stats))).size,3)
 assert.throws(()=>makeHero({method:"points",points:[7,7,7,7,7,7]}))
 assert.throws(()=>makeHero({folk:"tull",mark:"night"}))
 assert.throws(()=>makeHero({folk:"orc",talent:true}))
 assert.throws(()=>makeHero({career:"V",talent:false}))
 assert.throws(()=>makeHero({career:"D"}))
})
test("Капитанство не заменяет службу, одного поручения нельзя засчитать дважды",()=>{
 const s=sampleTeam({years:0,history:0,starter:true})
 const job=s.roster[0].career
 assert.equal(service(s,3),false)
 assert(service(s,0))
 const total=saveTeam(s)
 assert.equal(service(s,0),false)
 assert.equal(total,saveTeam(s))
 graduate(s)
 assert.equal(s.phase,"captain")
 assert.equal(s.roster[0].career,job)
 assert(!service(s,3))
})
test("Пятьдесят лет, повтор идентичного года и восстановление",()=>{
 const a=sampleTeam({years:1}),b=loadTeam(saveTeam(a))
 passYears(a,50)
 for(let y=0;y<50;y++)passYears(b,1)
 assert.deepEqual(a.roster,b.roster)
 assert.deepEqual(a.links,b.links)
 assert.equal(a.year,3315)
 const h=a.roster[1],before=clone(h)
 assert.equal(study(h,a.year,{track:"P"}),0)
 assert.deepEqual(h,before)
 assert.equal(grade(h,h.focus),7)
 const mage=a.roster[3]
 mage.stock=1
 assert.equal(recover(mage,a.year,0),0)
 assert(recover(mage,a.year,30)>0)
 assert(mage.stock<=capacity(mage,a.year))
})
test("Книги не заменяют занятия, после перерыва навык остаётся",()=>{
 const h=makeHero({talent:true,career:"G"})
 for(let n=1;n<22;n++)study(h,3265+n,{track:"V",lesson:"book"})
 assert.equal(grade(h,"V"),0)
 assert.equal(h.theory.V,50)
 assert.equal(study(h,3288,{track:"V",lesson:"work"}),0)
 study(h,3289,{track:"V",lesson:"teacher"})
 assert(grade(h,"V")>0)
 const s=sampleTeam({years:22})
 const veteran=s.roster[0]
 const before=grade(veteran,"G")
 assert(usableRank(veteran,"G",s.year+20)<before)
 assert.equal(grade(veteran,"G"),before)
 study(veteran,s.year+20,{track:"G",lesson:"drill"})
 assert(usableRank(veteran,"G",s.year+20)>=before)
})
test("Облик народов не подменяет доступную выучку",()=>{
 const e=eventInput("trek")
 const body=(folk,opt={})=>condition(makeHero({folk,...opt}),3265,e)
 const h=body("human"),o=body("orc")
 assert(o.grams>h.grams&&o.effect<h.effect&&o.resistsDrain&&!o.spark&&o.pressure<h.pressure)
 assert(body("dwarf").resistsDrain&&!body("dwarf",{dry:false}).resistsDrain)
 assert(!body("tull").allowed&&body("tull").effect===0)
 assert(body("issar").step<body("issar",{native:false}).step)
 assert(body("issar").longing>h.longing&&body("issar",{native:false}).longing===3)
 assert(body("elf").burden>0)
 assert(body("half",{mark:"night"}).a.sense>body("human",{mark:"night"}).a.sense)
})
test("Все 112 карточек имеют законную пробу, отпускание условия меняет право",()=>{
 assert.equal(arts.length,112)
 assert.equal(new Set(arts.map(a=>a.name)).size,arts.length)
 assert.equal(Object.keys(indexArts).length,arts.length)
 for(const a of arts){
  assert(indexArts[a.combo]&&a.choice&&a.description&&trainingLabel(a)&&needLabel(a)&&priceLabel(a)&&yieldLabel(a))
  const w=findWitness(a,true)
  assert(w.kind,a.code)
  assert(knownArt(w.team.roster[0],a))
  assert.equal(w.hit.code,a.code)
  const h=w.team.roster[0]
  if(a.item)h.equipment=h.equipment.filter(k=>k!==a.item)
  else if(a.born)h.xp={}
  else h.xp[a.branch]=0
  assert(preparation(h,a,w.team.year,w.team.mode),a.code)
  const denied=runEvent(w.team,w.event,w.control)
  assert(!denied.steps.some(z=>z.code===a.code&&z.hero===h.id),a.code)
 }
})
test("Найден выбор метода без его принуждения и положительное отличие",()=>{
 const rows=arts.map(a=>compareMethod(a))
 assert.deepEqual(rows.filter(r=>!r.picked||!r.reason).map(r=>r.code),[])
 assert(rows.some(r=>r.manual))
 assert(rows.some(r=>!r.manual))
})
test("Совместимость со всеми 11 заявками classes.kit.v1 и каждым отказом",()=>{
 const kit=JSON.parse(readFileSync(new URL("../kit.json",import.meta.url)))
 assert.deepEqual(Object.keys(intentMap).sort(),Object.keys(kit.actions).sort())
 const hero=makeHero({career:"V",talent:true,mentor:"G",past:"R"})
 for(const [code,x] of Object.entries(kit.actions)){
  const facts=Object.fromEntries(["active",...x.requires].map(k=>[k,true]))
  const result=legacyDispatch(code,hero,facts,{free:4})
  assert.deepEqual(result,{intent:x.intent,spend:x.spend||0,reason:"ready"})
  assert.equal(intentMap[code].skill,x.skill)
  for(const k of x.requires)assert.equal(legacyDispatch(code,hero,{...facts,[k]:false},{free:4}).reason,k)
  assert.equal(legacyDispatch(code,hero,facts,{free:4,automatic:true,allowed:true}).reason,"order")
  assert.equal(legacyDispatch(code,hero,{...facts,busy:true}).reason,"busy")
  if(x.spend)assert.equal(legacyDispatch(code,hero,facts,{free:x.spend-1}).reason,"reserve")
 }
})
test("Внешнее событие Дары, время и границы передачи",()=>{
 const m=parseDara(dararequest)
 assert.deepEqual([m.late,m.age,m.received],[21600,18000,108000])
 assert.throws(()=>parseDara({...dararequest,delivered_at_s:1}))
 const s=sampleTeam(),e=eventInput("dara")
 const r=runEvent(s,e)
 assert.equal(r.finish_s,108000+r.seconds)
 assert.equal(r.status,"ready")
 const out=receipt(r)
 assert.equal(out.contact_confirmed,false)
 assert.equal(out.observed_at_s,90000)
 assert(out.intents.length>=1)
 assert.equal(out.last_known_place,"fork-8")
 for(const z of r.steps)assert(mapToKit(z).requires_review)
 const w=findWitness(indexArts.P7,true)
 w.event.daraMarks=false
 assert(!runEvent(w.team,w.event,w.control).steps.some(z=>z.code==="P7"))
})
test("Опыт за спасение выдаётся только после подтверждения и однократно",()=>{
 const s=sampleTeam(), e=eventInput("dara"),r=runEvent(s,e)
 const empty=saveTeam(s)
 assert.throws(()=>settle(s,r))
 assert.equal(saveTeam(s),empty)
 const opts={confirmed:true,rescued:true}
 assert(settle(s,r,opts))
 const copy=loadTeam(saveTeam(s))
 assert(!settle(copy,r,opts))
 assert.deepEqual(s,copy)
 assert.equal(s.fame.rescue,1)
 assert(s.roster[3].stock<r.initialPower)
 assert(s.contacts.includes("Товарищи Дары"))
})
test("Порядок, поручения и потеря заместителя",()=>{
 const fresh=sampleTeam({history:0}),vets=sampleTeam({history:10})
 assert.deepEqual(fresh.roster,vets.roster)
 const e=eventInput("dara"), a=runEvent(fresh,e), b=runEvent(vets,e)
 assert(a.orders>b.orders&&a.seconds>b.seconds)
 const noOne=runEvent(vets,e,{lost:vets.leader})
 assert(!noOne.leader)
 switchMember(vets,2,recruit(11))
 assert.equal(kinship(vets,vets.roster[0],vets.roster[2]),0)
 assert.equal(kinship(vets,vets.roster[0],vets.roster[3]),10)
 assert.equal(runEvent(vets,e,{lost:vets.leader}).leader,vets.roster[2].id)
 assert(!recruitment(fresh,recruit(1),false).ok)
})
test("Велис занят и ослаблен, Тектум сохраняет результат",()=>{
 const s=sampleTeam({ids:[0,1,2,3,4,5,6]}), e=eventInput("trek")
 const r=runEvent(s,e)
 for(const z of r.steps){
  const who=s.roster.find(h=>h.name===z.holding)
  if(who&&z.job!=="ward")assert(z.hero!==who.id&&z.partner!==who.id)
 }
 s.roster[5].line="center"
 const weak=runEvent(s,e)
 assert(weak.unprotected>r.unprotected||weak.mana>r.mana)
 const t=findWitness(indexArts.T1,true)
 const dry=recruit(5);dry.line="right";t.team.roster.push(dry)
 const t2=runEvent(t.team,t.event,t.control)
 assert.equal(t2.steps.find(z=>z.code==="T1").mana,t.hit.mana)
 assert(t2.extras.length)
 const h=findWitness(indexArts.H5,true)
 h.team.roster.push(dry)
 assert(!runEvent(h.team,h.event,h.control).steps.some(z=>z.code==="H5"))
})
test("Снаряжение и остатки, простая добыча у всех, запрет спуска для тулла",()=>{
 for(const folk of Object.keys(people)){
  const s=sampleTeam()
  const h=makeHero({folk,id:"classes.miner"})
  switchMember(s,1,h)
  const e=eventInput("vein")
  const r=runEvent(s,e,{against:"vein",prioritize:h.id})
  assert.equal(r.steps.find(z=>z.job==="vein").hero===h.id,folk!=="tull")
  if(folk==="tull")assert(r.absent.some(v=>v.id===h.id))
  assert.equal(runEvent(s,e,{tools:false}).status,"blocked")
  e.stock=1;assert.equal(runEvent(s,e).units,1)
  e.stock=0;assert.equal(runEvent(s,e).status,"blocked")
 }
})
test("16 проб, группы от 3 до 10. Независимые суммы и неизменность входа",()=>{
 for(let n=3;n<=10;n++){
  const t=generatedTeam(n,n+127,{shuffle:true}), before=saveTeam(t)
  for(const kind of Object.keys(cases)){
   const event=eventInput(kind,n)
   const r=runEvent(t,event),q=runEvent(t,event,{},false)
   assert.equal(q.seconds,r.seconds)
   assert.equal(r.mana,sum(r.people,p=>p.spent))
   assert.equal(r.initialPower-r.mana,sum(r.people,p=>p.power))
   assert(r.people.every(p=>p.power>=0))
   assert(r.crystals>=0&&r.remaining>=0&&r.units<=event.stock&&r.risk>=0)
   assert(r.steps.every(z=>z.hero!==z.partner&&z.seconds>0&&z.risk>=0&&z.orders>=0))
   assert.equal(r.seconds,sum(r.steps,z=>z.seconds)+sum(r.people,p=>p.body.step)*3+
     (event.message?45:0)+35*r.activation)
   assert.equal(saveTeam(t),before)
  }
 }
})

test("Раздельные уроки и восстановление без потери долей при округлении",()=>{
 const h=makeHero({career:"V",talent:true,mentor:"H",past:"C"})
 assert.deepEqual(h.spells,["V1"])
 assert.equal(h.wardLesson,false)
 study(h,3266,{track:"V",lesson:"work"})
 assert(grade(h,"V")>=2)
 assert(!knownArt(h,indexArts.V2))
 assert(!h.wardLesson)
 study(h,3267,{track:"V",lesson:"teacher"})
 assert(h.wardLesson&&knownArt(h,indexArts.V2))
 h.stock=0
 const a=clone(h)
 for(let d=0;d<32;d++)recover(h,3267,1)
 recover(a,3267,32)
 assert.deepEqual(h,a)
 assert(h.stock>0)
 const s=sampleTeam()
 s.roster[3].allowWard=false
 const un=runEvent(s,eventInput("trek"),{protection:"mage"})
 assert.equal(un.status,"unprotected")
 assert(un.people.every(p=>!p.held))
})
test("Оберег без мага даёт дорогую замену. Один камень не становится тремя",()=>{
 const s=sampleTeam({ids:[0,2,4,5,11],years:17})
 const e=eventInput("trek")
 const was=runEvent(s,e,{revision:"early"})
 const r=runEvent(s,e)
 assert(was.unprotected>0)
 assert.equal(r.status,"ready")
 assert.equal(r.mana,0)
 assert.equal(r.stone,3)
 assert.equal(r.activation,3)
 assert.equal(runEvent(s,e,{crystals:2}).status,"unprotected")
 const noItem=clone(s)
 noItem.roster.forEach(h=>h.equipment=h.equipment.filter(k=>k!=="relic"))
 assert.equal(runEvent(noItem,e).status,"unprotected")
})
test("Кристалл только дополняет сдвиг. Мерная свеча питается камнем",()=>{
 for(const id of ["T1","V2"]){
  const w=findWitness(indexArts[id],true)
  const h=w.team.roster[0]
  if(!h.equipment.includes("crystal"))h.equipment[h.equipment.indexOf("shield")]="crystal"
  const z=runEvent(w.team,w.event,{...w.control,boost:true}).steps.find(z=>z.code===id&&z.hero===h.id)
  assert.equal(z.stone,1)
  if(id==="T1"){assert.equal(z.mana,w.hit.mana-1);assert(z.mana>=1)}
  else assert.equal(z.mana,0)
 }
})
test("Сухость в начале и конце смены, резерв пациента и подтверждение намерения",()=>{
 const s=sampleTeam()
 const e=eventInput("trek")
 e.prior_s=7200
 const r=runEvent(s,e)
 assert(r.notes.some(n=>n.includes("уже насыщен")))
 assert(!r.people.find(p=>p.name==="Барек").dry)
 const w=findWitness(indexArts.H5,true)
 assert(receipt(w.result).patient_power_requested)
 w.event.patientReserve=false
 assert(!receipt(runEvent(w.team,w.event,w.control)).patient_power_requested)
})
test("Знакомый почерк меняет распоряжение только с подтверждённой пометой",()=>{
 const s=sampleTeam({ids:[0,3,2,4,5],history:10,years:23})
 const e=eventInput("dara")
 const r=runEvent(s,e,{policy:"save"})
 assert(r.steps.some(z=>z.code==="P7"))
 assert(r.steps.some(z=>z.tags.includes("muster")))
 for(const q of [{...e,daraMarks:false},eventInput("dara",1847,null,{...dararequest,captain_id:"other"})])
  assert(!runEvent(s,q,{policy:"save"}).steps.some(z=>z.code==="P7"))
})
test("Работа резцом в одиночку, правило ноши в паре",()=>{
 const t=sampleTeam({ids:[0,9,14]})
 const e=eventInput("vein")
 e.steps=e.steps.filter(z=>z.job==="vein")
 assert.equal(runEvent(t,e).status,"blocked") // Всё место уже занято.
 e.load=0;e.size=0
 const r=runEvent(t,e)
 assert(r.units>0)
 assert(!r.steps[0].partner)
 assert.equal(runEvent(t,eventInput("rescue")).status,"blocked")
})
test("Нельзя подписать устаревший расчёт и получить выучку повторной загрузкой",()=>{
 const s=sampleTeam(),e=eventInput("dara",84,null,{...dararequest,event_id:"e".repeat(72)})
 const r=runEvent(s,e)
 const stale=clone(s)
 stale.roster[3].line="right"
 assert.throws(()=>settle(stale,r,{confirmed:true,rescued:true}))
 assert(settle(s,r,{confirmed:true,rescued:true}))
 const after=loadTeam(saveTeam(s))
 assert(!settle(after,r,{confirmed:true,rescued:true}))
 assert.deepEqual(after,s)
})

test("На поверхности собственное поручение и опыт. Тулл не становится носильщиком внизу",()=>{
 const s=sampleTeam({ids:[0,1,2,3,4,5,9],years:8})
 const h=s.roster.at(-1),start=h.xp.P
 const r=runEvent(s,eventInput("dara"))
 assert.equal(r.status,"ready")
 assert.equal(r.support.length,1)
 assert.equal(r.support[0].actor_id,h.id)
 assert(!r.people.some(p=>p.id===h.id))
 assert(!r.steps.some(z=>z.hero===h.id||z.partner===h.id))
 assert.equal(receipt(r).surface_only.length,1)
 settle(s,r,{confirmed:true})
 assert.equal(s.roster.at(-1).xp.P,start+2)
 const home=runEvent(s,eventInput("caravan"))
 assert(home.people.some(p=>p.id===h.id))
 assert.equal(home.support.length,0)
})
test("Разбор только нового наблюдения, перерыв и наставник рядом",()=>{
 const h=makeHero()
 const a=study(h,3266,{lesson:"review",observation:"classes.sighting"})
 const b=study(h,3267,{lesson:"review",observation:"classes.sighting"})
 const c=study(h,3268,{lesson:"review",observation:"classes.other"})
 assert(a>0&&b===0&&c>0)
 const s=sampleTeam({years:0,history:0})
 for(const p of s.roster)p.lesson="review"
 const before=clone(s.roster.map(p=>p.xp))
 passYears(s,4,{novel:false})
 assert.deepEqual(s.roster.map(p=>p.xp),before)
})
test("Пересмотр только при нужде и с показом цены. Груз остаётся без разрешения",()=>{
 const s=generatedTeam(9,27183),e=eventInput("overload",27183,6)
 const r=runEvent(s,e),b=runEvent(s,e,{replan:false})
 assert.equal(b.status,"overload")
 assert.equal(r.status,"ready")
 assert.equal(r.replan.first_risk,b.risk)
 assert(r.risk>b.risk)
 const w=findWitness(indexArts.K7,true)
 const denied=runEvent(w.team,w.event,{...w.control,allowDrop:false})
 assert.equal(denied.left_g,0)
 assert(w.result.left_g>0)
 const manual=runEvent(s,eventInput("alarm"),{manual:["guard","signal","drill"]})
 assert(manual.steps.every(z=>z.orders>=1))
})
test("Все на подмене проигрывают выученным поручениям по рутинным приказам",()=>{
 const a=sampleTeam(),b=clone(a)
 b.roster.forEach(h=>h.duty="auto")
 const orders=(team,revision)=>sum(Object.keys(cases),k=>runEvent(team,eventInput(k),{policy:"trust",revision},false).orders)
 assert(orders(a,"current")<orders(b,"current"))
 assert(orders(a,"early")>orders(b,"early"))
})

test("Передача нити меняет занятого. Закрытая школа и распавшаяся пара запрещают переход",()=>{
 const w=findWitness(indexArts.V6,true)
 const {team,event,control}=w
 const hand=w.result.steps.findIndex(z=>z.code==="V6")
 const from=w.result.steps[hand].holder_id
 const to=w.result.steps[hand].transfer_id
 assert(from&&to&&to!==from)
 assert.equal(w.result.steps[hand+1].holder_id,to)
 assert(w.result.steps[hand+1].alternatives.some(z=>z.hero===from&&z.code==="basic"))
 assert(!w.result.steps[hand+1].alternatives.some(z=>z.hero===to))
 const exchange=receipt(w.result)
 assert.equal(exchange.tasks[hand].handover_to,to)
 assert.equal(exchange.tasks[hand+1].ward_holder,to)
 assert.equal(sum(exchange.participants,p=>p.held_steps),w.result.steps.length)
 assert(exchange.participants.some(p=>p.held_steps>p.paid_steps))
 for(const o of [{formation:false},{protection:"relic"}]){
  const r=runEvent(team,event,{...control,...o})
  assert(!r.steps.some(z=>z.transfer_id))
 }
 const single=clone(team)
 const idx=single.roster.findIndex(h=>h.id===from)
 single.roster[idx]=recruit(6,{years:17,id:from})
 assert(grade(single.roster[idx],"T")>0)
 assert.equal(grade(single.roster[idx],"V"),0)
 assert(!runEvent(single,event,control).steps.some(z=>z.code==="V6"))
})

test("Местное требование непрерывной защиты нельзя снять запасом кристаллов",()=>{
 const e=eventInput("trek"),deep={...e,liveWard:true}
 for(const index of [3,6,11]){
  const t=sampleTeam({ids:[0,1,2,index,4,5],years:17})
  const normal=runEvent(t,e),strict=runEvent(t,deep,{crystals:30})
  assert.equal(normal.status,"ready")
  assert.equal(strict.status,index===3?"ready":"unprotected")
  assert.equal(strict.unprotected,index===3?0:e.steps.length)
  assert.equal(strict.activation,0)
  assert.equal(receipt(strict).continuous_ward,true)
 }
 const weak=sampleTeam({years:17})
 weak.roster[3].stock=5
 const short=runEvent(weak,deep,{crystals:20})
 assert(short.unprotected>0&&short.protected>0)
 assert(short.steps.every(z=>z.code!=="I3"&&z.code!=="I7"))
})

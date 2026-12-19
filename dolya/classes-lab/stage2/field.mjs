import {fieldjobs,gear,tracks,policyNames,schools,clip,clone,sum,hash} from "./world.mjs"
import {indexArts,byJob,outputs,requirements} from "./arts.mjs"
import {condition,capacity,grade,usableRank,rankTop,knownArt,preparation,kinship,leadHero,hasMagic,award,requireThat,idOK} from "./heroes.mjs"
import {defaultRules} from "./cases.mjs"

// Лабораторный диспетчер. Эпизоды и их очередность приходят снаружи.
const adjacent=(a,b)=>a===b||a.line===b.line
const canHear=(board)=>board.rules.signal&&board.event.channel
const byBest=(items,score)=>items.reduce((best,p)=>!best||score(p)>score(best)?p:best,null)
const freeCharge=(b,p)=>Math.max(0,p.power-b.rules.reserve)
const closeToDry=(b,p)=>b.members.some(m=>m.body.dry&&adjacent(p.h,m.h))
const damp=(b,p)=>closeToDry(b,p)||b.members.some(m=>m.h.mark==="scatter"&&adjacent(p.h,m.h))
const knows=(p,k)=>grade(p.h,k)
const slots=(b,job)=>b.members.filter(p=>p!==b.holder||job==="ward")
const codes={scout:"classes.look",signal:"classes.call",guard:"classes.watch",rock:"classes.shift",ward:"classes.ward",
 carry:"classes.carry",hunt:"classes.observe",guide:"classes.look",narrow:"classes.withdraw",vein:"classes.extract",
 anomaly:"classes.test",camp:"classes.shelter",cargo:"classes.pack",triage:"classes.aid",road:"classes.escort",supply:"classes.supply",drill:"classes.swap",craft:"classes.repair"}
const namedIntent={V1:"classes.light",V3:"classes.screen",G1:"classes.cover",W3:"classes.brace",R1:"classes.inspect",R6:"classes.rally"}
export function setupField(s,event,options={}){
 const rules={...defaultRules,standing:s.standing,signal:s.signal,...options}
 requireThat(idOK(event.id)&&Object.hasOwn(policyNames,rules.policy)&&Array.isArray(event.steps)&&event.steps.length>0&&event.steps.length<=128&&event.steps.every(step=>Object.hasOwn(fieldjobs,step.job)&&Number.isSafeInteger(step.seconds)&&step.seconds>0&&Number.isSafeInteger(step.risk)&&step.risk>=0),"Некорректная серия поручений")
 requireThat([event.level,event.seconds,event.stock,event.load,event.size,event.prior_s??0,rules.crystals,rules.reserve,rules.pack,rules.deadline].every(n=>Number.isSafeInteger(n)&&n>=0&&n<=1e9)&&event.level<=15&&event.seconds>0&&rules.deadline>=1&&rules.deadline<=500&&Array.isArray(event.flags),"Неверные единицы поручения")
 requireThat(["auto","mage","relic","none"].includes(rules.protection)&&Array.isArray(rules.manual)&&rules.manual.every(k=>Object.hasOwn(fieldjobs,k)),"Проверьте приказы")
 const b={s,event,rules,members:[],notes:[],steps:[],time:0,risk:0,orders:0,crystals:rules.crystals,spent:0,
  stock:rules.pack,packed:new Set(),reclaimed:new Set(),activation:0,secured:0,unprotected:0,charges:0,buffer:0,food:0,cargo:event.load,volume:event.size,
  left:0,ore:0,grade:0,marks:{},owner:null,holder:null,patient:null,absent:[],support:[],blocked:[],extras:[],trace:[],exp:[],powerStart:0}
 for(const h of s.roster){
  const body=condition(h,s.year,event)
  if(body.dry&&event.level>=4&&event.prior_s>=Math.ceil(57600/event.level)){
   body.dry=false;body.resistsDrain=false;body.burden+=2
   b.notes.push(h.name+" уже насыщен к началу проверки")
  }
  const p={h,body,power:h.stock,fatigue:body.burden,spent:0,holds:0,occupied:0}
  if(!body.allowed||h.duty==="surface"&&event.level>0){
   b.absent.push({id:h.id,name:h.name,why:body.allowed?"Принимает наверху":"Остаётся на поверхности"})
   if(h.duty==="surface"&&event.flags.includes("load")&&h.equipment.includes("notes")&&grade(h,"P")>=1){
    b.stock++;b.notes.push(h.name+" · подготовка припасов у входа до выхода")
    b.support.push({actor_id:h.id,place:"outpost",kind:"classes.supply",units:1})
    b.exp.push({hero:h.id,skill:"P",points:2})
   }
   continue
  }
  b.members.push(p)
 }
 const exclude=(who,why)=>{
  if(!who)return
  b.members=b.members.filter(v=>v!==who)
  b.absent.push({id:who.h.id,name:who.h.name,why})
 }
 const chosen=b.members.find(p=>p.h.id===rules.lost)
 if(rules.lost&&!chosen)b.notes.push("Выбранного участника нет на участке. Подставлено штатное условие пробы")
 if(event.casualty==="member"){
  b.patient=chosen||b.members.at(-1)
  exclude(b.patient,"Ранен, не может выполнять поручения")
 }else if(chosen||event.missing){
  const who=chosen||byBest(b.members.filter(p=>knows(p,event.missing)>0),p=>knows(p,event.missing))
  if(!who)b.notes.push("Потери нет. В исходном составе такой выучки нет")
  exclude(who,chosen?"Исключён для сравнения":event.missing==="V"?"Выбыл носитель защиты":"Выбыл ведущий")
 }
 if(event.casualty==="outside")b.patient={h:{folk:"human",name:"Чужой раненый",line:"center",mark:"none"},body:{effect:1}}
 b.owner=b.members.find(p=>p.h.id===s.leader)||b.members.find(p=>p.h.duty==="deputy"&&knows(p,"K")>0)||null
 if(!b.owner){b.notes.push("Капитан выбыл, нет подготовленного заместителя. Назначения вручную");b.orders+=2}
 else if(b.owner.h.id!==s.leader)b.notes.push("Командование принимает "+b.owner.h.name)
 if(!canHear(b))b.notes.push("Нет канала. Доклад придётся доставить лично")
 const dry=b.members.some(p=>p.body.dry)
 if(dry){
  for(const p of b.members)if(p.h.folk==="elf"&&closeToDry(b,p)){p.fatigue+=2;b.notes.push(p.h.name+" оказывается слишком близко к сухому гному")}
 }
 b.powerStart=sum(b.members,p=>p.power)
 b.space=sum(b.members,p=>p.body.grams)
 b.room=sum(b.members,p=>p.body.ml)
 b.rescueWeight=b.patient?24500:0
 b.depth=!!event.liveWard||(event.wardNeeded??(event.level>=6))
 if(event.liveWard)b.notes.push("На этом участке маг должен непрерывно держать защиту. Один оберег не заменит его.")
 b.travelLoad=sum(b.members,p=>p.body.pressure)
 b.backPull=sum(b.members,p=>p.body.longing)
 b.time+=sum(b.members,p=>p.body.step)*3
 if(event.long){
  const need=sum(b.members,p=>p.h.mark==="hunger"?p.body.burden:0)
  b.food=Math.min(need,b.stock);b.stock-=b.food
  b.risk+=need-b.food
  if(need)b.notes.push("Дополнительный паёк из-за метки · "+b.food+" из "+need)
 }
 if(b.depth){
  const mage=byBest(b.members.filter(p=>hasMagic(p.h)&&p.h.wardLesson&&p.h.allowWard&&freeCharge(b,p)>=(damp(b,p)?3:2)&&p.h.equipment.includes("focus")),
    p=>knows(p,"V")*3+freeCharge(b,p)+(p.h.duty==="ward"?15:0)-(damp(b,p)?10:0))
  if(mage&&["auto","mage"].includes(rules.protection)){
   b.holder=mage;b.notes.push("Защиту держит "+mage.h.name+" до конца смены или передачи нити")
  }else if(!activateRelic(b))b.notes.push("Нет постоянной защиты. Спуск без пересмотра не рекомендован")
 }
 return b
}
function activateRelic(b){
 if(b.event.liveWard||!["auto","relic"].includes(b.rules.protection)||!b.crystals)return false
 const item=b.members.find(p=>p.body.spark&&p.h.equipment.includes("relic")&&!closeToDry(b,p))
 if(!item)return false
 b.crystals--;b.charges=3;b.time+=35;b.activation++
 if(b.activation>1||b.steps.length>0)b.orders++
 b.notes.push(item.h.name+" разбудил оберег за кристалл на три работы · "+b.activation)
 return true
}
function protect(b){
 if(!b.depth)return
 if(b.charges&&(!b.event.liveWard||b.holder)){b.charges--;b.secured++;return}
 if(b.holder){
  const p=b.holder, cost=(p.holds===0?2:1)+(damp(b,p)?1:0)
  if(freeCharge(b,p)>=cost){
   p.holds++;p.power-=cost;p.spent+=cost;b.spent+=cost;b.secured++
   if(damp(b,p))b.notes.push("Велис ослаблен возле "+p.h.name+" · на удержание нужна лишняя единица")
   return
  }
  b.notes.push("Достигнут резерв. "+p.h.name+" прекращает поддержание")
  b.holder=null
 }
 if(b.rules.fallback&&b.rules.revision!=="early"&&b.steps.length&&activateRelic(b)){
  b.charges--;b.secured++
  return
 }
 b.unprotected++
 b.risk+=2+Math.floor(b.event.level/5)
}
function helpers(b,p,job,art){
 const pair=slots(b,job).filter(q=>q!==p)
 const has=r=>art?.req.includes(r)
 return pair.filter(q=>(!has("other")||hasMagic(q.h)&&q.h.equipment.includes("focus")&&
   (art.code!=="G6"||q.h.wardLesson&&q.h.allowWard&&freeCharge(b,q)>=1))&&(!has("together")||b.rules.formation&&kinship(b.s,p.h,q.h)>=2)
  &&(art?.code!=="V6"||b.holder&&[p,q].includes(b.holder)&&p.h.wardLesson&&p.h.allowWard&&q.h.wardLesson&&q.h.allowWard)
  &&(!has("novice")||rankTop(q.h)<=2)&&(!has("skill")||rankTop(q.h)>=5))
}
export function cause(b,p,art,job){
 if(!p||p===b.holder&&(job!=="ward"||art&&art.branch!=="V"))return "Исполнитель занят защитой"
 const h=p.h,env=b.event,flags=env.flags
 if(art&&art.code===b.rules.omit)return "Исключено при пересмотре плана"
 if(art?.job&&art.job!==job)return "Другая работа"
 if(job==="vein"&&(!b.rules.tools||!h.equipment.includes("pick")))return "Нет подходящего инструмента"
 if(job==="vein"&&(!flags.includes("ore")||env.stock<=b.ore))return "Нет доступной осмотренной жилы"
 if(job==="vein"&&((b.space+b.buffer-b.cargo-b.rescueWeight)<500||b.room-b.volume<300))return "Нет места для образца"
 if(job==="carry"&&(!b.patient||!env.returnOK))return "Не подтверждён путь с носилками"
 if(job==="rock"&&!env.rockOK)return "Нет доступной опоры"
 if(!art)return ""
 const no=preparation(h,art,b.s.year,b.rules.mode||b.s.mode)
 if(no)return no
 const cost=art.pay
 if(art.gain.h&&b.reclaimed.has(art.code))return "Этот запас уже разобран"
 if((cost.u||0)-Number(!!b.marks.kit&&outputs.kit[1].split(" ").includes(job))>b.stock)return "Не хватает расходников"
 if((cost.x||0)>b.crystals)return "Нет свободного кристалла"
 if(cost.g&&!b.rules.allowDrop)return "Нет разрешения оставить груз"
 if((cost.g||0)*1000>b.cargo)return "Нет такого груза"
 if(cost.m&&(!hasMagic(h)||freeCharge(b,p)<manaPrice(b,p,art)))return "Не хватает силы сверх резерва"
 if(cost.m&&p===b.holder&&job!=="ward")return "Нужна свободная концентрация"
 if(art.code==="V6"&&!b.holder)return "Нет поддерживаемой нити для передачи"
 if(art.gain.w&&env.liveWard&&!b.holder)return "Для непрерывной защиты нужен действующий маг"
 if(art.code==="A4"&&!b.members.some(m=>m.h.folk!=="tull"))return "Зелью нужен доступ к запасу получателя"
 if((art.item==="relic"||art.code==="I2")&&closeToDry(b,p))return "Светец не прошёл пробу сухости рядом с вещью"
 const available=helpers(b,p,job,art)
 for(const r of art.req){
  let ok=flags.includes(r)
  switch(r){
   case "pair":case "other":case "together":case "skill":case "novice":ok=available.length>0;break
   case "lead":ok=h.id===b.s.leader&&b.s.phase==="captain"||knows(p,"K")>=2;break
   case "wounded":ok=!!b.patient;break
   case "living":ok=!!b.patient&&env.patientReserve&&b.patient.body.effect>0&&!b.patient.body.dry&&!closeToDry(b,p)&&!closeToDry(b,b.patient);break
   case "body":ok=b.patient?.h.folk==="human";break
   case "signal":case "voice":ok=canHear(b)||!!b.marks.echo;break
   case "loss":ok=ok||!!b.rules.lost||env.casualty==="member";break
   case "tired":ok=ok||b.members.some(q=>q.fatigue>=2);break
   case "orders":ok=b.rules.standing&&!!b.owner;break
   case "dara":ok=h.oldFriend&&env.daraMarks&&env.message?.captain==="dara";break
   case "dry":ok=p.body.dry;break
   case "soaked":ok=h.folk==="dwarf"&&!p.body.dry;break
   case "native":ok=h.native;break
   case "foreign":ok=!h.native;break
   case "marked":ok=h.mark!=="none";break
   case "darkmark":ok=h.mark==="night";break
   case "magic":ok=hasMagic(h);break
   case "spark":ok=p.body.spark;break
   case "crystal":ok=b.crystals>0;break
   case "space":ok=ok||!!b.marks.note;break
  }
  if(!ok)return "Требуется · "+requirements[r]
 }
 return ""
}
function activeMarks(b,job){
 return Object.keys(b.marks).filter(k=>outputs[k][1].split(" ").includes(job))
}
function basePrice(b,p,art){
 if(!art?.pay.m)return 0
 const penalty=art.branch==="V"&&damp(b,p)?1:0
 const ready=!!b.marks.focus&&outputs.focus[1].split(" ").includes(art.job)
 return Math.max(1,art.pay.m+penalty-Number(ready))
}
function supplement(b,p,art){
 if(!art||!b.rules.boost||b.crystals<1||!schools.includes(art.branch)||grade(p.h,art.branch)<3||!p.h.equipment.includes("crystal"))return 0
 return basePrice(b,p,art)>=2?1:0
}
function manaPrice(b,p,art){return basePrice(b,p,art)-supplement(b,p,art)}
function methods(b,p,step,art){
 const job=step.job
 const reason=cause(b,p,art,job)
 if(reason)return {reason,code:art?.code,who:p.h.name}
 const h=p.h,ev=b.event,hero=h.id
 const [,skill,stat,duty]=fieldjobs[job], used=art&&!art.born?art.branch:job==="ward"&&!hasMagic(h)?"I":skill
 const pay=art?.pay||{}, gain=art?.gain||{}
 const tags=activeMarks(b,job).filter(k=>!(k==="focus"&&!pay.m||k==="kit"&&!pay.u))
 const together=art?.req.includes("together")
 const code=art?.code||"basic",verb=art?.name||normalName(job)
 const simple=job==="carry"
 const needed=simple||job==="rock"&&!pay.m&&!tags.includes("knot")||pay.p&&!tags.includes("knot")||
  art?.req.some(k=>["together","other","novice","skill","pair"].includes(k))
 const aid=needed?byBest(helpers(b,p,job,art),q=>2*knows(q,job==="vein"?"G":job==="carry"?"W":"P")+
  q.body.a.power+Math.min(3,kinship(b.s,h,q.h))-q.fatigue):null
 if(needed&&!aid)return {reason:"Нужен свободный напарник",code,who:h.name}
 const yes=k=>tags.includes(k)
 const signal=canHear(b)||yes("echo")||art?.code==="K4"
 const paired=kinship(b.s,h,aid?.h||b.owner?.h||h)
 const practiced=paired>=2&&signal&&b.rules.formation
 const certain=!!b.owner&&b.rules.standing&&signal&&!b.rules.manual.includes(job)
 const trained=certain&&grade(h,skill)>0
 const substituting=h.duty==="auto"&&practiced&&b.absent.some(person=>person.why!=="Остаётся на поверхности"&&person.why!=="Принимает наверху")
 const role=h.duty===duty||substituting||b.rules.revision==="early"&&h.duty==="auto"
 const current=usableRank(h,used,b.s.year)
 const actual=art&&art.born?Math.max(current,Math.min(4,rankTop(h))):current
 const hasShield=h.equipment.includes("shield")
 const covers=job==="guard"&&hasShield
 const weak=art?.branch==="V"&&damp(b,p)
 const patient=job==="triage"||job==="carry"
 const elfNear=h.folk==="elf"&&closeToDry(b,p)
 const slow=pay.t||0
 const mana=manaPrice(b,p,art),stone=(pay.x||0)+supplement(b,p,art)
 const aidMana=Number(art?.code==="G6")
 const lift=job==="carry"||job==="cargo"||job==="rock"
 const wardProblem=job==="ward"&&b.depth&&!b.covered&&!gain.w
 const skilled=job==="ward"&&!art?0:actual
 let seconds=Math.round(step.seconds*clip(1.34-.036*p.body.a[stat]-.055*skilled,.56,1.35))
 seconds+=p.fatigue*7+slow-(gain.s||0)+(weak?35:0)+(elfNear?30:0)
 if(aid)seconds+=Math.max(-25,25-3*aid.body.a.power-2*knows(aid,"P")-3*knows(aid,"W"))+aid.fatigue*3
 if(b.rules.formation&&practiced)seconds-=Math.min(34,8+2*paired)
 if(!signal&&["scout","guard","guide","signal"].includes(job))seconds+=50
 if(job==="guide"&&h.folk==="issar")seconds-=h.native?28:8
 if(job==="guard"&&ev.flags.includes("spirit")&&p.body.resistsDrain)seconds-=25
 if(wardProblem)seconds+=45
 if(job==="guard"&&!art&&!hasShield)seconds+=20
 if(job==="anomaly"&&h.folk==="issar")seconds-=25
 if(mana&&ev.level>=4&&schools.includes(art?.branch))seconds-=Math.min(18,ev.level*2)
 if(job==="narrow"&&h.build==="broad")seconds+=25
 if(patient&&b.patient?.h.mark==="hunger")seconds-=20
 if(art?.code==="H5"&&b.patient.body.effect<1)seconds+=42
 let risk=step.risk+Math.floor(ev.level/6)+Math.floor(p.fatigue/4)-(gain.r||0)+(pay.n||0)
 risk-=Math.floor(skilled/3)+Number(covers)+Number(practiced&&paired>=6)
 if(wardProblem)risk+=4
 if(job==="guard"&&ev.flags.includes("spirit")&&p.body.resistsDrain)risk-=3
 if(job==="anomaly"&&ev.flags.includes("spirit")&&(p.body.dry||h.mark==="scatter"))risk-=2
 if(job==="anomaly"&&h.folk==="issar")risk-=h.native?2:1
 if(job==="guard"&&(!covers&&!art))risk++
 if(weak)risk++
 if(job==="triage"&&b.patient?.h.folk==="orc"&&art?.code==="H5")risk++
 let orders=2+Number(!!aid)+Number(!role)+Number(!signal)
 orders-=Number(trained)+Number(certain&&role&&grade(b.owner.h,"K")>=2)+Number(practiced)
 if(certain)orders-=gain.o||0
 if(together&&practiced)orders--
 const added=gain.l&&!b.packed.has(code)?gain.l*1000:0
 const save=added+Number(yes("pack")&&!b.packed.has("pack"))*4000
 seconds-=Number(yes("note"))*35+Number(yes("track")||yes("lit"))*25+Number(yes("brace"))*45+Number(yes("safe"))*30+Number(yes("echo"))*20+Number(yes("muster"))*45
 risk-=Number(yes("cover"))*2+Number(yes("track"))+Number(yes("veil"))*2+Number(yes("lit"))+Number(yes("safe"))
 orders-=Number(yes("echo"))+Number(yes("proof"))*2+Number(yes("muster"))*2
 seconds=Math.max(15,seconds);risk=Math.max(0,risk);orders=Math.max(certain?0:1,orders)
 const units=job==="vein"?Math.max(0,Math.min(ev.stock-b.ore,2+Math.floor(grade(h,"D")/2)+(gain.d||0),
   Math.floor((b.space+b.buffer+save-b.cargo-b.rescueWeight)/500),Math.floor((b.room-b.volume)/300))):0
 const quality=job==="vein"?Math.min(b.rules.revision==="early"?4:5,1+Math.floor(grade(h,"D")/3)+(gain.q||0)):0
 const supplies=Math.max(0,(pay.u||0)-Number(yes("kit")))
 const effort=Number(lift)+(pay.e||0)
 const charge=mana+aidMana+stone*3+supplies*1.5+(pay.g||0)+effort*.5
 const ahead=ev.steps.length-b.steps.length-1
 const required=Math.max(0,ahead-b.charges)
 const needProtection=b.depth&&!ev.liveWard&&!b.holder&&b.rules.fallback&&["auto","relic"].includes(b.rules.protection)
 const losesCover=needProtection&&b.crystals*3>=required&&(b.crystals-stone)*3+(gain.w||0)<required
 const consequence=losesCover&&b.rules.revision!=="early"?-1200:
  b.depth&&gain.w&&required>0&&(!b.holder&&!needProtection||b.holder&&freeCharge(b,b.holder)<4)?75:0
 const insight=Object.keys(gain).filter(k=>outputs[k].length>1)
 const useful=insight.filter(k=>ev.steps.slice(b.steps.length+1).some(x=>outputs[k][1].split(" ").includes(x.job)))
 const future=18*(b.rules.revision==="early"?Math.min(1,useful.length):useful.length)+Number(useful.includes("muster")&&b.rules.revision!=="early")*27
 const weights={caution:[1,65,13,9,13],time:[1,7,5,4,3],save:[1,20,7,42,4],value:[1,16,6,6,60],trust:[1,18,60,8,7],teach:[1,12,8,4,8]}[b.rules.policy]
 const score=seconds*weights[0]+risk*weights[1]+orders*weights[2]+charge*weights[3]-
  (units+quality*(b.rules.policy==="value"&&b.rules.revision!=="early"?1.5:1)+save/4000)*weights[4]-consequence-future-(gain.z||0)*9-(gain.h||0)*10-(gain.b||0)*6
 const learnValue=b.rules.policy==="teach"?50*((gain.b||0)+Number(insight.includes("lesson"))):0
 const priority=hero===b.rules.prioritize&&(!b.rules.against||b.rules.against===job)
 const forced=art&&b.rules.force===art.code&&(!b.rules.prioritize||priority)
 return {job,hero,who:h.name,partner:aid?.h.id||"",helper:aid?.h.name||"",code,verb,skill:used,
  seconds,risk,orders,mana,aidMana,supplies,effort,autonomous:certain&&trained&&role,score:score-learnValue-(priority?10000:0)-(forced?20000:0),tags,insight,
  save,units,quality,stone,leave:(pay.g||0)*1000,source:namedIntent[code]||codes[job],
  reason:"",why:[substituting?"знакомая подмена":role?"по поручению":"новое поручение",actual?"выучка "+actual:"обычное действие",practiced?"знакомая пара":"",certain&&trained&&role?"доверено по условию":"",b.rules.manual.includes(job)?"только вручную":"",stone>0&&pay.m?"добавлен кристалл":"",losesCover?"камня не хватит на все смены":"",weak?"Велис слабее":"",!signal?"нет сигнала":"",wardProblem?"проверка без защиты":"",...tags.map(t=>outputs[t][0])].filter(Boolean)}
}
function normalName(job){
 return {ward:"Проверить защиту",guide:"Сверить ориентир",guard:"Занять дозор",narrow:"След в след",
  carry:"Нести вдвоём",triage:"Помочь руками",vein:"Работать резцом",rock:"Обычный рычаг",signal:"Передать доклад",
  road:"Сопроводить обоз",cargo:"Переложить тюки",craft:"Осмотреть инструмент",drill:"Распределить вручную",
  anomaly:"Наблюдать с края",camp:"Остановиться",scout:"Осмотреть на месте",hunt:"Сопоставить следы",supply:"Проверить припасы"}[job]
}
export function propose(b,step,full=true){
 const choices=[],refusals=[]
 for(const p of b.members){
  for(const a of [null,...byJob[step.job]]){
   if(!full&&a&&!knownArt(p.h,a))continue
   const plan=methods(b,p,step,a)
   if(plan.reason){if(full||!a)refusals.push(plan)}
   else choices.push(plan)
  }
 }
 choices.sort((x,y)=>x.score-y.score||x.orders-y.orders||x.seconds-y.seconds||(x.hero<y.hero?-1:x.hero>y.hero?1:0))
 return {choices,refusals}
}

function execute(b,z,chosen){
 const art=indexArts[z.code],gain=art?.gain||{}
 const p=b.members.find(m=>m.h.id===z.hero)
 const aid=b.members.find(m=>m.h.id===z.partner)
 const rest=(z.tags.includes("rest")?2:0)+Number(p.potion>0)
 if(p.potion>0)p.potion--
 p.fatigue=Math.max(0,p.fatigue+z.effort-rest)
 if(aid){aid.fatigue++;aid.power-=z.aidMana;aid.spent+=z.aidMana;b.spent+=z.aidMana}
 p.spent+=z.mana;p.power-=z.mana;b.spent+=z.mana
 b.crystals-=z.stone;b.stock=b.stock-z.supplies+(gain.h||0)
 b.time+=z.seconds;b.risk+=z.risk;b.orders+=z.orders;b.charges+=gain.w||0
 if(gain.l)b.packed.add(z.code)
 if(z.tags.includes("pack"))b.packed.add("pack")
 if(gain.h)b.reclaimed.add(z.code)
 if(z.leave)b.volume=Math.ceil(b.volume*(b.cargo-z.leave)/Math.max(1,b.cargo))
 b.buffer+=z.save;b.left+=z.leave;b.cargo+=500*z.units-z.leave;b.volume+=300*z.units
 b.ore+=z.units;b.grade=Math.max(b.grade,z.quality)
 if(gain.z){
  const tired=byBest(b.members.filter(m=>art.code!=="A4"||m.h.folk!=="tull"),x=>x.fatigue)
  const reduced=art.code==="A4"&&tired.h.folk==="orc"
  tired.fatigue=Math.max(0,tired.fatigue-Math.ceil(gain.z*(reduced?.5:1)))
  if(reduced){tired.potion=2;b.notes.push("Орк получает меньшую помощь сейчас и продолжение действия на смене")}
 }
 const used=z.tags.map(k=>[k,b.marks[k]])
 for(const key of z.tags)delete b.marks[key]
 for(const key of z.insight)b.marks[key]=z.code
 const bonus=(gain.b||0)+Number(z.tags.includes("lesson"))*2
 b.exp.push({hero:z.hero,skill:z.skill,points:3+(aid?1:0)+(aid&&art?.code==="K5"?0:bonus)})
 if(aid){
  const helpSkill=art?.code==="K5"?aid.h.focus:z.job==="ward"?(knows(aid,"V")?"V":knows(aid,"T")?"T":"I"):fieldjobs[z.job][1]
  b.exp.push({hero:aid.h.id,skill:helpSkill,points:2+(art?.code==="K5"?bonus:0)})
 }
 if(z.job==="cargo"&&gain.q&&b.ore)b.grade=Math.max(b.grade,Math.min(4,b.grade+gain.q))
 if(z.job==="rock"&&gain.brace)b.extras.push("Опора остаётся после работы")
 if(z.job==="triage"&&art?.code==="H5")b.extras.push("Требуется расход запаса пациента")
 if(z.job==="guard"||z.job==="hunt")b.trace.push({event_id:b.event.id,actor_id:z.hero,job:z.job,action:z.source,ability:art?.id||"",duration_s:z.seconds,partner_id:z.partner})
 b.steps.push({...z,used,holding:b.holder?.h.name||"",...chosen})
 if(b.holder){
  b.holder.occupied++
  const current=b.steps.at(-1)
  current.holder_id=b.holder.h.id
  if(z.code==="V6"){
   const receiver=b.holder===p?aid:p
   current.transfer=receiver.h.name
   current.transfer_id=receiver.h.id
   b.notes.push(b.holder.h.name+" передаёт нить. Дальше защиту держит "+receiver.h.name)
   b.holder=receiver
  }
 }
 if(b.event.long&&b.steps.length%3===0)for(const m of b.members)m.fatigue+=1+Number(m.body.pressure>=6&&b.unprotected>0)
 if(b.event.level>=4)for(const m of b.members){
  if(m.body.dry&&b.time+(b.event.prior_s||0)>=Math.ceil(57600/b.event.level)){
   m.body.dry=false;m.body.resistsDrain=false;m.fatigue+=2
   b.notes.push(m.h.name+" насытился · ослабление Велиса ушло, нужна смена")
  }
 }
}
function design(s,event,options,full){
 const b=setupField(s,event,options)
 const deadline=Math.round(event.seconds*b.rules.deadline/100)
 const message=event.message
 if(message){
  b.notes.push("От сообщения прошло "+message.age+" с. Опоздание к сроку "+message.late+" с")
  if(message.age>=14400){b.risk++;b.time+=45}
 }
 if(b.members.length<2&&!(b.members.length&&event.steps.every(z=>z.job==="vein")))b.blocked.push("Осталось меньше двух действующих участников")
 for(const step of event.steps){
  if(b.blocked.length)break
  const lastCover=b.secured
  protect(b)
  b.covered=b.secured>lastCover
  const {choices,refusals}=propose(b,step,full)
  if(!choices.length){
   b.blocked.push(fieldjobs[step.job][0]+" · "+[...new Set(refusals.map(r=>r.reason))].slice(0,3).join(", "))
   break
  }
  const picked=choices[0]
  if(b.rules.prioritize&&b.rules.against===step.job&&b.rules.prioritize!==picked.hero)
   b.notes.push("Поручение недоступно · "+fieldjobs[step.job][0]+", выбрана подмена")
  if(full&&b.rules.force&&indexArts[b.rules.force]?.job===step.job&&picked.code!==b.rules.force){
   const prefer=b.members.find(p=>p.h.id===b.rules.prioritize)?.h.name
   const denied=refusals.find(x=>(!prefer||x.who===prefer)&&x.code===b.rules.force)
   b.notes.push(indexArts[b.rules.force].name+" · "+(denied?.reason||"назначение недоступно"))
  }
  execute(b,picked,full?{alternatives:choices.slice(1),refusals:refusals.filter(r=>r.code==="basic"||r.code===b.rules.force||!r.code)}:{})
 }
 const overflow=Math.max(0,b.cargo+b.rescueWeight-b.buffer-b.space)
 const bulky=Math.max(0,b.volume-b.room)
 const abandoned=Math.max(overflow,Math.ceil(bulky*b.cargo/Math.max(1,b.volume)))
 if(abandoned){b.notes.push("Не вмещается "+abandoned+" г. Нужна выгрузка или смена плана");b.orders++}
 const status=b.blocked.length?"blocked":b.unprotected?"unprotected":abandoned?"overload":b.time>deadline?"late":"ready"
 for(const p of b.members)if(p.occupied)b.exp.push({hero:p.h.id,skill:"V",points:Math.min(5,2+p.occupied)})
 const observed=message?.received??0
 const result={state:full?stateKey(s):"",activation:b.activation,overhead_s:b.time-sum(b.steps,z=>z.seconds),id:event.id,title:event.title,kind:event.kind,level:event.level,seed:event.seed,clock_s:observed,
  deadline_s:deadline,finish_s:observed+b.time,seconds:b.time,status,margin:deadline-b.time,orders:b.orders,risk:b.risk,
  protected:b.secured,liveWard:!!event.liveWard,unprotected:b.unprotected,remaining:b.stock,crystals:b.crystals,stone:b.rules.crystals-b.crystals,
  mana:b.spent,initialPower:b.powerStart,load_g:b.cargo,room_ml:b.room,capacity_g:b.space+b.buffer,volume_ml:b.volume,
  patient_g:b.rescueWeight,patient_id:b.patient?.h.id||null,overflow_g:abandoned,left_g:b.left,units:b.ore,quality:b.grade,absent:b.absent,support:b.support,
  leader:b.owner?.h.id||"",burden:b.travelLoad,pull:b.backPull,exp:b.exp,intentions:b.trace,
  steps:b.steps,notes:[...new Set(b.notes)],errors:b.blocked,extras:b.extras,
  people:b.members.map(p=>({id:p.h.id,name:p.h.name,power:p.power,spent:p.spent,held:p.occupied,fed:p.holds,fatigue:p.fatigue,
   dry:p.body.dry,body:p.body,position:p.h.line,duty:p.h.duty})),message}
 return result
}
// Проверяем тот же набор людей и работ при тех же запретах. Никакого времени за поиск в интерфейсе.
export function runEvent(s,event,options={},full=true){
 const first=design(s,event,options,full)
 if(options.revision==="early"||options.replan===false||options.force||!["overload","late"].includes(first.status))return first
 const strategy=first.status==="late"?"time":"value"
 const previous=options.policy||defaultRules.policy
 const choices=[]
 if(previous!==strategy)choices.push({policy:strategy})
 if(first.status==="overload"&&first.overflow_g<=18000)
  for(const key of new Set(first.steps.map(z=>z.code))){
   if(key==="basic"||choices.length>=12)continue
   choices.push({omit:key})
   if(previous!==strategy&&choices.length<12)choices.push({omit:key,policy:strategy})
  }
 for(const change of choices){
  const next=design(s,event,{...options,...change},full)
  if(next.status!=="ready")continue
  const reason=[change.omit?"без «"+indexArts[change.omit].name+"»":"",change.policy?"приоритет «"+policyNames[strategy]+"»":""].filter(Boolean).join(" · ")
  next.replan={reason,first_status:first.status,first_seconds:first.seconds,first_risk:first.risk,first_orders:first.orders,first_overflow_g:first.overflow_g}
  const obstacle=first.status==="late"?"опоздание "+(-first.margin)+" с":"перегруз "+first.overflow_g+" г"
  next.notes.unshift("Пересмотр · "+obstacle+", "+reason+". Риск "+first.risk+" → "+next.risk+", приказы "+first.orders+" → "+next.orders)
  return next
 }
 return first
}
function stateKey(s){return hash(JSON.stringify(s))+"."+s.year+"."+s.events.length}
export function receipt(result){
 return {version:"classes.outcome.2",event_id:result.id,observed_at_s:result.message?result.clock_s-result.message.age:result.clock_s,delivered_at_s:result.clock_s,work_s:result.seconds,
  intent:result.status==="ready"?"request_resolution":"reconsider",intents:result.intentions,
  continuous_ward:result.liveWard,uncovered_steps:result.unprotected,manual_orders:result.orders,
  surface_only:result.support,
  participants:result.people.map(p=>({actor_id:p.id,effort:p.fatigue,pressure_hint:p.body.pressure,
   pull_hint:p.body.longing,position:p.position,remaining_power:p.power,spent_power:p.spent,held_steps:p.held,paid_steps:p.fed})),
  tasks:result.steps.map(z=>({worker:z.hero,assistant:z.partner,kind:z.job,duration_s:z.seconds,ward_holder:z.holder_id||null,handover_to:z.transfer_id||null,ability:z.code==="basic"?"":indexArts[z.code].id})),
  cargo_g:result.load_g,surplus_g:result.overflow_g,units:result.units,quality:result.quality,
  known_from:result.message?.source||null,last_known_place:result.message?.last||null,
  patient_id:result.patient_id,patient_power_requested:result.steps.some(z=>z.code==="H5"),
  contact_confirmed:false}
}
// Запись только после внешнего подтверждения. Прогон и сравнение сами ничего не начисляют.
export function settle(s,result,{confirmed=false,rescued=false,paid=false}={}){
 requireThat(idOK(result.id)&&confirmed&&result.status==="ready","Сначала подтвердите завершённую работу")
 if(s.events.includes(result.id))return false
 requireThat(result.state===stateKey(s),"Изменились состав или назначения. Повторите расчёт")
 requireThat(result.people.every(p=>s.roster.some(h=>h.id===p.id&&h.stock>=p.spent)),"Расчёт устарел, повторите")
 const next=clone(s)
 const best=new Map()
 for(const xp of result.exp){
  const k=xp.hero+"|"+xp.skill
  if(xp.points>(best.get(k)?.points||0))best.set(k,xp)
 }
 for(const p of result.people){
  const h=next.roster.find(h=>h.id===p.id)
  h.stock-=p.spent
  if(h.folk==="dwarf")h.dry=p.dry
  for(const xp of best.values()){
   if(xp.hero===h.id&&(!schools.includes(xp.skill)||hasMagic(h)))
    award(h,xp.skill,xp.points,next.year,"done."+result.id+"."+xp.skill)
  }
 }
 for(const entry of result.support){
  const h=next.roster.find(p=>p.id===entry.actor_id)
  award(h,"P",2,next.year,"done."+result.id+".P")
 }
 for(const z of result.steps){
  if(!z.partner)continue
  const link=[z.hero,z.partner].sort().join("~")
  if(!next.links[link])next.links[link]=.25
 }
 if(rescued&&result.steps.some(z=>z.job==="carry")){
  next.fame.rescue++
  if(result.leader)award(next.roster.find(p=>p.id===result.leader),"K",6,next.year,"rescue."+result.id)
  if(result.kind==="dara"&&result.message?.captain==="dara"&&!next.contacts.includes("Товарищи Дары"))next.contacts.push("Товарищи Дары")
 }
 next.fame.returns++
 if(paid)next.fame.contracts++
 next.events.push(result.id)
 next.log.push(result.title+" · "+result.id+" · подтверждено")
 Object.assign(s,next)
 return true
}

import {attrs,people,origins,marks,talentModes,builds,families,tracks,schools,lessons,modes,assignments,lines,gear,limits,episodes,clip,clone,hash,sum} from "./world.mjs"
import {arts,indexArts} from "./arts.mjs"

export const initialYear=3265
export const folkKeys=Object.keys(people), professions=Object.keys(tracks)
export const plans={focus:"Специализация",pair:"Два дела",range:"Разные обязанности",cycle:"Менять профессию раз в десятилетие"}
export const idOK=s=>typeof s==="string"&&/^[a-zA-Z0-9._-]{1,72}$/.test(s)&&!(s in Object.prototype)&&s!=="prototype"
const recordOK=s=>typeof s==="string"&&/^[a-zA-Z0-9._-]{1,96}$/.test(s)
export function requireThat(ok,why){if(!ok)throw Error(why)}
export const usesMagic=(h)=>!!(people[h.folk]?.magic && h.talent && h.mark!=="scatter")
export const canStudy=(h,track)=>professions.includes(track)&&(!schools.includes(track)||usesMagic(h))
export const rankByXP=x=>limits.reduce((n,k,i)=>x>=k?i:n,0)
export const grade=(h,k)=>rankByXP(h.xp[k]||0)
export const ageOf=(h,y)=>y-h.birth
export const rankTop=h=>Math.max(0,...Object.values(h.xp).map(rankByXP))
export const pairKey=(a,b)=>[a.id,b.id].sort().join("~")
export const kinship=(state,a,b)=>a===b?0:state.links[pairKey(a,b)]||0
export const leadHero=state=>state.roster.find(h=>h.id===state.leader)
export const schoolAccess=(h,k)=>canStudy(h,k)&&h.coached.includes(k)
export const hasMagic=h=>usesMagic(h)&&schools.some(k=>grade(h,k)>0&&schoolAccess(h,k))
export function baseDraft(id="classes.hero"){
 return {id,name:"Радан",folk:"human",age:24,build:"balanced",origin:"crossing",family:"kin",past:"C",career:"G",mentor:"H",talent:false,mark:"none",native:true,dry:true,oldFriend:false,method:"biography",points:[5,5,4,4,5,5],answers:[0,1,1]}
}
export function innateStats(draft){
 const base=Object.fromEntries(Object.keys(attrs).map(k=>[k,4]))
 if(draft.method==="points"){
  requireThat(draft.points.length===6&&draft.points.every(x=>Number.isInteger(x)&&x>=2&&x<=7)&&sum(draft.points)===28,"Распределите 28 очков между шестью характеристиками, от 2 до 7")
  Object.keys(attrs).forEach((k,i)=>base[k]=draft.points[i])
 }else if(draft.method==="prologue"){
  for(const [i,answer] of draft.answers.entries())base[episodes[i][answer][2]]++
  base[origins[draft.origin][1]]++
 }else{
  base[origins[draft.origin][1]]++
  base[tracks[draft.past][3]]++
  base[tracks[draft.mentor][3]]++
  base[tracks[draft.career][3]]++
 }
 return base
}
export function makeHero(options={},year=initialYear){
 const d={...baseDraft(),...options}
 const folk=people[d.folk]
 requireThat(folkKeys.includes(d.folk)&&idOK(d.id)&&d.id.length<=48&&typeof d.name==="string"&&d.name.trim(),"Нужны имя и допустимый народ")
 requireThat(Object.hasOwn(talentModes,d.method)&&Object.hasOwn(origins,d.origin)&&Object.hasOwn(builds,d.build)&&Object.hasOwn(families,d.family),"Проверьте биографию")
 requireThat(Number.isInteger(d.age)&&d.age>=18&&d.age<=(d.folk==="elf"?460:85),"Возраст за пределами пробы")
 requireThat(!d.talent||folk.magic,"Человеческая школа этому герою в пробе недоступна")
 requireThat(Object.hasOwn(marks,d.mark)&&(d.mark==="none"||(folk.mark&&year-d.age>3200)),"Проверьте народ и время рождения для метки")
 requireThat([d.career,d.past,d.mentor].every(k=>canStudy(d,k)),"Для выбранного обучения нужны талант и доступная школа")
 requireThat(d.career!=="K"&&d.career!=="D","Командование и добыча изучаются поверх первой службы")
 requireThat(d.answers.length===3&&d.answers.every((x,i)=>episodes[i][x]),"Выберите три поручения")
 const h={id:d.id,name:String(d.name).trim().slice(0,42),folk:d.folk,build:d.build,origin:d.origin,family:d.family,
  birth:year-d.age,began:year,talent:!!d.talent,mark:d.mark,native:!!d.native,dry:!!d.dry,oldFriend:!!d.oldFriend,method:d.method,
  answers:[...d.answers],past:d.past,career:d.career,mentor:d.mentor,stats:innateStats(d),xp:{},last:{},theory:{},coached:[],
  equipment:[...new Set([tracks[d.career][4],tracks[d.mentor][4],"pick","rope"])],line:"center",duty:"auto",
  focus:d.career,second:d.mentor,lesson:"mixed",plan:"focus",pin:"",blocked:[],merit:0,
  stock:0,base:clip(Math.round((year-d.age-3200)/10),1,7),deepYears:0,records:[],years:0,spells:[],wardLesson:false,allowWard:true,restClock:0,tutorDays:0,studyDays:0,cases:0}
 const initial=d.method==="prologue"?[9,11,21]:[14,16,26]
 for(const [k,n] of [[d.past,initial[0]],[d.mentor,initial[1]],[d.career,initial[2]]]){
  h.xp[k]=(h.xp[k]||0)+n;h.last[k]=year
  if(!h.coached.includes(k))h.coached.push(k)
 }
 if(d.method==="prologue"){
  d.answers.forEach((v,i)=>{const k=episodes[i][v][1];h.xp[k]=(h.xp[k]||0)+5;h.last[k]=year})
 }
 for(const k of schools)if(schoolAccess(h,k))learnSpells(h,k)
 h.stock=capacity(h,year)
 return h
}

// Без записи урока высокий ранг школы сам по себе не даёт нового плетения.
export function learnSpells(h,k,selected=""){
 if(!schools.includes(k)||!schoolAccess(h,k))return []
 const unlocked=arts.filter(a=>a.branch===k&&a.rank<=grade(h,k)&&!h.spells.includes(a.code)&&(!selected||a.code===selected))
 for(const a of unlocked)h.spells.push(a.code)
 if(k==="V"&&grade(h,k)>=2)h.wardLesson=true
 return unlocked.map(a=>a.code)
}
export function physical(h,year){
 const a={...h.stats}
 for(const add of [people[h.folk].gifts,builds[h.build][1]])
  for(const [k,v] of Object.entries(add))a[k]+=v
 // Возрастное снижение в опыте относится только к обычным людям.
 const years=ageOf(h,year)
 if(h.folk==="human"&&years>=55){
  const slowing=Math.min(3,1+Math.floor((years-55)/15))
  a.agility-=slowing;a.endurance-=slowing
 }
 for(const k in a)a[k]=clip(a[k],1,12)
 return a
}
export function capacity(h,year){
 if(!hasMagic(h))return 0
 const age=ageOf(h,year)
 return Math.max(4,Math.floor(6+h.stats.will*.7+Math.sqrt(Math.max(0,age-15))+Math.min(3,h.deepYears/5)
  -Math.max(0,age-55)*.17))
}
export function recover(h,year,days,rich=false){
 requireThat(Number.isInteger(days)&&days>=0,"Срок отдыха указан неверно")
 const high=capacity(h,year)
 const base=Math.min(9,h.base+Math.floor(h.deepYears/5))
 h.stock=clip(h.stock,0,high)
 const ticks=h.restClock+days*(base+2)*(rich?3:2)
 const restored=Math.min(high-h.stock,Math.floor(ticks/52))
 h.stock+=restored
 h.restClock=h.stock===high?0:ticks%52
 return restored
}
export function condition(h,year,env){
 const folk=h.folk, level=env.level, below=level>0
 const a=physical(h,year)
 const mark=(folk==="half"?2:1)+(level>=5?1:0)
 const dry=folk==="dwarf"&&h.dry
 const hints=[]
 let burden=0, step=0, longing=0
 if(h.mark==="night"){
  a.sense+=env.flags.includes("dark")?mark:env.flags.includes("sun")?-mark:0
  hints.push("Ночное зрение учитывает освещение")
 }
 if(h.mark==="pulse")a.sense+=env.flags.includes("crowd")?-mark:env.flags.includes("trace")?mark:0
 if(h.mark==="bone"){a.power+=mark;if(env.flags.includes("water")||env.flags.includes("drop"))a.agility-=mark}
 if(h.mark==="hunger")burden+=mark
 if(below){
  step=folk==="issar"?(h.native?0:2):2
  longing=folk==="issar"?(h.native?2:3):1
  if(folk==="orc")hints.push("Запертый запас, кристалл не разбудит ручную вещь")
  if(folk==="issar")hints.push(h.native?"Родная ступень, сильная тяга":"Чужая ступень, отдельная тяга")
 }
 if(folk==="elf"&&env.long&&!h.equipment.includes("food")){burden+=3;hints.push("Без особого пайка на долгой дороге")}
 if(folk==="dwarf"&&!dry){burden+=2;hints.push("Насыщение, нужна короткая смена")}
 if(folk==="tull")hints.push("Только поверхность")
 if(h.mark!=="none")hints.push(marks[h.mark][1])
 const mass=sum(h.equipment,k=>gear[k][1]),volume=sum(h.equipment,k=>gear[k][2])
 const strength=Math.max(1,a.power)
 return {a,step,longing,burden,dry,hints,allowed:!below||folk!=="tull",
  spark:!["tull","orc"].includes(folk),resistsDrain:folk==="orc"||dry,canCast:hasMagic(h),
  effect:folk==="tull"?0:folk==="orc"?.5:1,
  pressure:below?Math.ceil(Math.max(0,level-2)*(folk==="orc"?.6:1)):0,
  mass,volume,grams:Math.max(0,10500+strength*2700-mass),ml:Math.max(0,18500+strength*1500-volume)}
}
export function usableRank(h,k,year){
 const rank=grade(h,k)
 // Знание остаётся. После перерыва дорожает применение в темпе.
 const rust=Math.floor(Math.max(0,year-(h.last[k]??year)-2)/4)
 return Math.max(Math.min(rank,1),rank-rust)
}
export function knownArt(h,a){
 const rank=a.born?rankTop(h):grade(h,a.branch)
 if(a.born&&h.folk!==a.branch)return false
 if(rank<a.rank)return false
 if(a.req.includes("magic")&&!hasMagic(h))return false
 if(a.req.includes("spark")&&["orc","tull"].includes(h.folk))return false
 if(a.req.includes("marked")&&h.mark==="none")return false
 if(a.req.includes("darkmark")&&h.mark!=="night")return false
 if(a.req.includes("field")&&h.folk==="tull")return false
 if(schools.includes(a.branch)&&(!schoolAccess(h,a.branch)||!h.spells.includes(a.code)))return false
 return true
}
export function preparation(h,a,year,mode){
 if(!knownArt(h,a))return "Не освоено"
 if(h.blocked.includes(a.code))return "Отключено"
 const isSpecial=a.rank>=3
 if(mode==="one"&&isSpecial){
  const pinned=indexArts[h.pin]
  const picked=pinned&&pinned.rank>=3&&knownArt(h,pinned)?h.pin:
   arts.findLast(v=>!v.born&&v.branch===h.focus&&v.rank>=3&&knownArt(h,v))?.code
  if(a.code!==picked)return "Подготовлен другой приём"
 }
 if(mode==="natural"&&!a.born&&isSpecial&&usableRank(h,a.branch,year)<a.rank)return "Нужна тренировка после перерыва"
 if(a.item&&!h.equipment.includes(a.item))return "Нужен предмет · "+gear[a.item][0]
 return ""
}
export function readyList(h,year,mode){return arts.filter(a=>!preparation(h,a,year,mode))}

export function award(h,skill,points,year,caseId){
 requireThat(recordOK(caseId)&&canStudy(h,skill)&&Number.isFinite(points)&&points>0,"Неверный зачёт")
 if(h.records.includes(caseId))return 0
 h.records.push(caseId)
 if(schools.includes(skill)&&!schoolAccess(h,skill))return 0
 const upper=h.coached.includes(skill)?limits.at(-1):limits[4]-1
 const old=h.xp[skill]||0
 h.xp[skill]=Math.max(old,Math.min(upper,old+Math.round(points)))
 h.last[skill]=year
 return h.xp[skill]-old
}
export function currentCourse(h){
 const second=h.second!==h.focus?h.second:h.past
 if(h.plan==="pair")return h.years%2?second:h.focus
 if(h.plan==="range"){
  const subjects=[...new Set([h.focus,second,h.past,"G","P","D","H","K"])]
  return subjects[h.years%subjects.length]
 }
 if(h.plan==="cycle")return [h.focus,second,h.past,"P","K"][Math.floor(h.years/10)%5]
 return h.focus
}
// Полные дни очной учёбы, дни мастера, разборы полевых случаев за год. Остальное время остаётся на службу.
export const courseTime={work:[0,0,9],teacher:[105,64,3],drill:[90,0,1],book:[60,0,0],review:[40,0,4],mixed:[125,38,5]}
export function study(h,year,{track=currentCourse(h),lesson=h.lesson,help=false,seed=1,field=false,tutor=true,spell="",observation="case."+year}={}){
 requireThat(canStudy(h,track)&&Object.hasOwn(lessons,lesson),"Недоступный курс")
 const old=h.xp[track]||0, caseId="season."+year+"."+h.id
 if(h.records.includes(caseId))return 0
 if(!tutor&&["teacher","mixed"].includes(lesson)&&!help)lesson=old?"work":"drill"
 const learnNew=!!observation&&idOK(observation)&&!h.records.includes("review."+observation)
 if(lesson==="review"||lesson==="mixed"){
  if(learnNew)h.records.push("review."+observation)
  else if(lesson==="review"){h.records.push(caseId);return 0}
 }
 const [days,daysTeacher,fieldCases]=courseTime[lesson]
 h.tutorDays+=daysTeacher
 h.studyDays+=days
 h.cases+=lesson==="mixed"&&!learnNew?1:fieldCases
 const level=rankByXP(old)
 const price=families[h.family][2]
 const fit=h.stats[tracks[track][3]]
 const variation=hash([seed,year,track].join("."))%5-2
 const rates={work:22,teacher:26,drill:17,review:15,mixed:learnNew?32:24,book:0}
 const teach=lesson==="teacher"||lesson==="mixed"
 if(teach&&!h.coached.includes(track))h.coached.push(track)
 if(lesson==="book"){
  h.theory[track]=Math.min(50,(h.theory[track]||0)+15)
  h.records.push(caseId)
  return 0
 }
 const fromBook=Math.min(h.theory[track]||0,teach?16:9)
 const plus=help&&level<=3?6:0
 let gain=Math.max(1,Math.round((rates[lesson]+2*(fit-4)+variation+plus+fromBook)*price))
 if(lesson==="work"&&level>=4)gain=Math.round(gain*.6)
 if(lesson==="drill"&&level>=3)gain=Math.round(gain*.5)
 if(lesson==="review"&&level>=3)gain=Math.round(gain*.6)
 if(lesson==="review"&&!old)gain=0
 if(schools.includes(track)&&!schoolAccess(h,track))gain=0
 if(!gain){h.records.push(caseId);return 0}
 h.theory[track]=Math.max(0,(h.theory[track]||0)-fromBook)
 if(field&&h.folk!=="tull"&&lesson!=="drill")h.deepYears++
 const learned=award(h,track,gain,year,caseId)
 if(teach)learnSpells(h,track,spell)
 return learned
}
export function newTeam(roster,year=initialYear){
 requireThat(roster.length>=3&&roster.length<=10,"В отряде от 3 до 10 мест")
 return {version:"classes.save.2",year,roster,leader:roster[0].id,links:{},phase:"service",service:[],
  contacts:[],log:[],events:[],fame:{rescue:0,contracts:0,returns:0},mode:"natural",standing:true,seed:1847,signal:true}
}
export function service(s,number){
 const h=leadHero(s)
 if(s.phase!=="service"||s.service.includes(number)||number!==s.service.length)return false
 if(number===3){
  s.phase="captain";s.contacts.push("Дара")
  h.merit++
  s.log.push("Своя команда · Дара дала рекомендацию")
  return true
 }
 const [label,skill]=episodes[number][h.answers[number]]
 s.service.push(number)
 award(h,skill,8,s.year,"service."+number)
 if(number===2)award(h,"K",18,s.year,"service.lead")
 s.log.push("Поручение · "+label)
 return true
}
export function graduate(s){for(let i=0;i<4;i++)service(s,i);return s}
export function rehearse(s,years=1){
 for(let i=0;i<s.roster.length;i++)for(let j=i+1;j<s.roster.length;j++){
  const a=s.roster[i],b=s.roster[j]
  const key=pairKey(a,b)
  s.links[key]=Math.min(50,(s.links[key]||0)+years)
 }
}
export function passYears(s,period,{joint=true,deep=false,tutor=true,novel=true}={}){
 requireThat(Number.isInteger(period)&&period>0&&period<=50,"Выберите от 1 до 50 лет")
 requireThat(s.phase==="captain","Сначала завершите службу")
 const items=[]
 for(let n=0;n<period;n++){
  s.year++
  const heads=Object.fromEntries(s.roster.map(h=>[h.id,currentCourse(h)]))
  const helped=s.roster.map(h=>joint&&s.roster.some(p=>p!==h&&kinship(s,h,p)>0&&
    grade(p,heads[h.id])>=4&&(grade(p,"K")>=2||p.family==="pupil")))
  s.roster.forEach((h,i)=>{
    const k=heads[h.id], before=grade(h,k)
    study(h,s.year,{seed:s.seed,help:helped[i],track:k,field:deep,tutor,observation:novel?"case."+s.year:""})
    if(grade(h,k)>before)items.push({year:s.year,id:h.id,track:k,rank:grade(h,k)})
    h.years++;recover(h,s.year,120)
  })
  if(joint)rehearse(s)
 }
 s.log.push("Учёба до "+s.year+" г. · новых ступеней "+items.length)
 return items
}
export function switchMember(s,index,replacement){
 const old=s.roster[index]
 requireThat(Number.isInteger(index)&&index>=0&&index<=s.roster.length&&index<10&&!!(replacement||old),"Проверьте место в отряде")
 if(replacement)requireThat(!s.roster.some((v,i)=>i!==index&&v.id===replacement.id),"Этот искатель уже в отряде")
 if(!replacement)requireThat(s.roster.length>3,"Нужны хотя бы трое")
 if(old?.id===s.leader){
  requireThat(replacement,"Сначала передайте командование")
  s.leader=replacement.id
 }
 if(replacement)s.roster[index]=replacement
 else s.roster.splice(index,1)
 if(old&&old.id!==replacement?.id){
  for(const key of Object.keys(s.links))if(key.split("~").includes(old.id))delete s.links[key]
 }
}
export function recruitment(s,h,available=true){
 const veteran=rankTop(h)>=5
 const reason=!available?"Нет в городе":s.phase!=="captain"?"Служба у капитана":
  veteran&&s.fame.rescue===0&&!h.oldFriend&&grade(leadHero(s),"K")<3?"Нужна рекомендация или выучка капитана":"Готов к разговору"
 return {ok:reason==="Готов к разговору",reason}
}
export function saveTeam(s){return JSON.stringify(s)}
export function loadTeam(text){
 requireThat(typeof text==="string"&&text.length<2000000,"Неверный размер")
 const s=JSON.parse(text)
 requireThat(s.version==="classes.save.2"&&Array.isArray(s.roster)&&s.roster.length>=3&&s.roster.length<=10,"Выберите сохранение отряда 04.2")
 requireThat(new Set(s.roster.map(h=>h.id)).size===s.roster.length&&leadHero(s),"Проверьте имена и капитана")
 requireThat(Number.isInteger(s.year)&&Object.hasOwn(modes,s.mode)&&Array.isArray(s.events)&&s.events.every(idOK),"Повреждён календарь или журнал")
 requireThat(s.year>=initialYear&&s.year<=9000&&["service","captain"].includes(s.phase)&&uint(s.seed,99999999)&&typeof s.signal==="boolean"&&typeof s.standing==="boolean","Неверные условия службы")
 requireThat(Array.isArray(s.service)&&s.service.length<=3&&s.service.every((k,n)=>k===n)&&(s.phase!=="captain"||s.service.length===3),"Поручения не совпадают со службой")
 requireThat([s.contacts,s.log].every(a=>Array.isArray(a)&&a.every(x=>typeof x==="string"&&x.length<=512))&&["rescue","contracts","returns"].every(k=>uint(s.fame?.[k])),"Неверная летопись")
 const bonds=new Set(s.roster.flatMap(a=>s.roster.filter(b=>a!==b).map(b=>pairKey(a,b))))
 requireThat(isTable(s.links)&&Object.entries(s.links).every(([k,n])=>bonds.has(k)&&Number.isFinite(n)&&n>=0&&n<=50),"Неверные связи")
 for(const h of s.roster)checkHero(h,s.year)
 return s
}
const uint=(n,bound=1e8)=>Number.isSafeInteger(n)&&n>=0&&n<=bound
const isTable=x=>x!==null&&typeof x==="object"&&!Array.isArray(x)
export function checkHero(h,year=initialYear){
 requireThat(isTable(h)&&[h.answers,h.equipment,h.spells,h.coached,h.records,h.blocked].every(Array.isArray)&&[h.stats,h.xp,h.last,h.theory].every(isTable),"Нужна полная карточка искателя")
 requireThat([h.talent,h.dry,h.native,h.oldFriend,h.wardLesson,h.allowWard].every(k=>typeof k==="boolean")&&Object.hasOwn(talentModes,h.method),"Проверьте врождённые свойства")
 requireThat(uint(year,9000)&&uint(h.birth,year-18)&&uint(h.began,year)&&h.began-h.birth>=18&&h.began-h.birth<=(h.folk==="elf"?460:85),"Проверьте годы жизни")
 requireThat([h.base,h.stock,h.years,h.merit,h.deepYears,h.tutorDays,h.studyDays,h.cases].every(v=>uint(v))&&h.base>=1&&h.base<=7&&h.deepYears<=h.years&&h.years<=year-h.began,"Проверьте календарь обучения")
 requireThat(idOK(h.id)&&h.id.length<=48&&Object.hasOwn(people,h.folk)&&typeof h.name==="string"&&h.name.length<=42&&h.name.trim()&&Object.hasOwn(builds,h.build)
  &&Object.hasOwn(origins,h.origin)&&Object.hasOwn(families,h.family)&&Object.hasOwn(marks,h.mark),"Повреждена биография")
 requireThat(!h.talent||people[h.folk].magic,"Недоступный дар")
 requireThat(h.mark==="none"||people[h.folk].mark&&h.birth>3200,"Недоступная метка")
 requireThat([h.past,h.mentor,h.career,h.focus,h.second,...h.coached,...Object.keys(h.xp)].every(k=>canStudy(h,k)),"Неверная выучка")
 requireThat(!["D","K"].includes(h.career)&&Object.entries(h.xp).every(([k,n])=>uint(n,limits.at(-1))&&(!schools.includes(k)||schoolAccess(h,k)))&&Object.entries(h.theory).every(([k,n])=>canStudy(h,k)&&uint(n,50))&&
 Object.entries(h.last).every(([k,n])=>canStudy(h,k)&&uint(n,year)),"Неверные записи выучки")
 requireThat(uint(h.restClock,51)&&(!h.wardLesson||schoolAccess(h,"V")&&grade(h,"V")>=2)&&h.spells.every(k=>Object.hasOwn(indexArts,k)&&schools.includes(indexArts[k].branch)&&knownArt(h,indexArts[k]))&&h.stock<=capacity(h,year),"Проверьте книгу плетений и запас")
 requireThat(Object.hasOwn(lines,h.line)&&Object.hasOwn(assignments,h.duty)&&Object.hasOwn(lessons,h.lesson)&&Object.hasOwn(plans,h.plan),"Неизвестное поручение")
 requireThat(h.equipment.length<=6&&new Set(h.equipment).size===h.equipment.length&&h.equipment.every(k=>Object.hasOwn(gear,k)),"Проверьте снаряжение")
 requireThat(Object.keys(h.stats).length===6&&Object.keys(attrs).every(k=>Number.isInteger(h.stats[k])&&h.stats[k]>=2&&h.stats[k]<=8)&&sum(Object.values(h.stats))===28,"Проверьте характеристики")
 requireThat(h.records.every(recordOK)&&h.blocked.every(code=>Object.hasOwn(indexArts,code))&&(!h.pin||Object.hasOwn(indexArts,h.pin))&&h.answers.length===3&&h.answers.every((v,i)=>uint(v,2)&&episodes[i][v]),"Повреждены записи персонажа")
 return h
}

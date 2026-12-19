import {dararequest,people,tracks,fieldjobs,random,choose,assignments,lines,clip,clone,hash} from "./world.mjs"
import {makeHero,graduate,newTeam,initialYear,rehearse,study,capacity,requireThat,idOK,folkKeys} from "./heroes.mjs"

// Наблюдаемые условия на входе. Никаких бросков встреч, боя, подбора маршрута или появления добычи за кадром.
export const cases={
 scout:["Разведка у жилы",2,815,"trace known ore rock space","guide scout signal vein","Развести роли наблюдателя и работающего, передать отметку."],
 hunt:["След на уступе",3,740,"trace drop known attack space","scout hunt signal guard","Найти признаки, передать намерение на прикрытие. Исход охоты решает другая система."],
 narrow:["Тесный ход",4,875,"drop space load rock","guide narrow cargo rock","Проверить ношу в подтверждённом проходе, подготовить выход по одному."],
 slab:["Плита",3,760,"rock drop load space known","craft rock narrow","Разобрать край, оснастить проход и проверить возвращение."],
 anomaly:["Граница яруса",6,1040,"rift spirit known trace rock","scout anomaly ward guide","Выявить доступный признак, сверить защиту и известную привязку."],
 trek:["Дальний выход",8,2200,"known rift water camp load drop trace tired rock","craft ward guide anomaly narrow cargo camp signal road","Проверить длинную смену, расход оберегов, запас силы и усталость."],
 caravan:["Обоз у опушки",0,1190,"forest sun crowd water load trace known space","supply scout road signal cargo camp","Собрать обоз, пройти кромку и оставить место под возвращающихся."],
 vein:["Снять друзу",4,920,"ore load space rock known attack","craft guard vein cargo","Сохранить качество, уложить груз в оставшееся место."],
 evac:["Раненый у воды",5,1300,"wounded drop water tired load known space","triage drill narrow carry cargo","Освободить носильщиков, перенести человека и решить судьбу тюков."],
 lossP:["Выбыл проводник",6,1230,"loss trace drop space known load","drill scout guide narrow signal","Передать поручения после потери лучшего проводника."],
 lossV:["Выбыл маг",8,1330,"loss deep rift spirit rock load","drill ward anomaly rock signal","Проверить замену защиты и запас ручных оберегов."],
 overload:["Перегруз на подъёме",5,900,"load drop tired rock space","cargo narrow camp cargo","Перераспределить имущество. При необходимости оставить излишки."],
 rescue:["Спасение на стоянке",6,1600,"wounded camp loss trace rock drop load attack","scout guard rock triage carry drill","Получен сигнал с места. Подготовить вынос в безопасную нишу."],
 dara:["Призыв Дары",8,2220,"wounded loss trace rock drop spirit rift load camp attack","signal guide ward anomaly guard rock triage carry cargo","Посыльный дошёл до форпоста. Известно последнее место, состояние отряда требует проверки."],
 alarm:["Сбор при тревоге",2,600,"attack trace space known","signal guard drill","Извне поступило предупреждение. Принять сигнал и назначить прикрытие."],
 shift:["Обучение смены",0,950,"crowd load known trace space","craft supply drill signal road","Подготовить учеников, сменить сторожа и провести людей к форпосту."]
}
export const riskBase={scout:3,guide:3,hunt:4,guard:5,signal:2,rock:5,narrow:4,anomaly:6,camp:2,cargo:2,vein:3,triage:4,carry:5,ward:4,road:3,supply:2,drill:2,craft:2}
export const defaultRules={policy:"caution",reserve:3,pack:4,crystals:3,tools:true,formation:true,protection:"auto",
 prioritize:"",lost:"",against:"",deadline:100,signal:true,standing:true,force:"",fallback:true,boost:false,replan:true,allowDrop:false,manual:[]}
export function parseDara(r){
 requireThat(r&&idOK(r.event_id)&&r.kind==="help_request"&&idOK(r.captain_id)&&idOK(r.party_id)&&idOK(r.messenger_id),"Нужна просьба с идентификатором, отрядом, капитаном и посыльным")
 requireThat([r.observed_at_s,r.due_at_s,r.delivered_at_s,r.level].every(x=>Number.isSafeInteger(x)&&x>=0)&&
 r.observed_at_s<=r.delivered_at_s&&r.level<=15&&r.level>=1,"Проверьте время наблюдения и доставки или ярус")
 requireThat([r.report,r.last_known_place,r.delivered_at_place].every(x=>typeof x==="string"&&x.trim()&&x.length<=400),"Нужны текст доклада и обе точки")
 return {id:r.event_id,level:r.level,age:r.delivered_at_s-r.observed_at_s,late:Math.max(0,r.delivered_at_s-r.due_at_s),received:r.delivered_at_s,
  at:r.delivered_at_place,last:r.last_known_place,text:r.report,source:r.messenger_id,captain:r.captain_id,party:r.party_id}
}
export function eventInput(kind,seed=1847,level=null,request=dararequest){
 requireThat(Object.hasOwn(cases,kind),"Нет такой пробы")
 const [title,depth,seconds,conditions,jobs,brief]=cases[kind]
 const message=kind==="dara"?parseDara(request):null
 const actual=message?.level??(kind==="caravan"||kind==="shift"?0:level??depth)
 requireThat(Number.isInteger(actual)&&actual>=0&&actual<=15,"Контрольная глубина от 0 до 15")
 requireThat(Number.isSafeInteger(seed)&&seed>=0&&seed<=99999999,"Зерно от 0 до 99 999 999")
 const rand=random(kind+"."+seed)
 const ticks=jobs.split(" ").map((job,i)=>({job,id:"classes."+kind+"."+i,seconds:Math.round(fieldjobs[job][4]*(.9+rand()*.2)),risk:riskBase[job]}))
 const flags=conditions.split(" ").filter(t=>t!=="deep")
 if(actual===0)flags.push("home","sun")
 else flags.push("field","dark")
 if(actual>=6)flags.push("deep")
 if(!flags.includes("known"))flags.push("new")
 return {id:message?.id??"classes.case."+kind+"."+seed,kind,title,level:actual,seconds,steps:ticks,flags:[...new Set(flags)],seed,message,brief,
  long:["trek","dara","caravan","overload"].includes(kind),stock:3+Math.floor(rand()*5),
  load:kind==="overload"?156000:kind==="caravan"?72000:flags.includes("load")?30000:8000,
  size:kind==="overload"?145000:kind==="caravan"?69000:flags.includes("load")?32000:8600,
  casualty:["evac","rescue"].includes(kind)?"member":kind==="dara"?"outside":"none",
  missing:kind==="lossP"?"P":kind==="lossV"?"V":"",
  channel:true,rockOK:true,returnOK:true,prior_s:0,daraMarks:kind==="dara",patientReserve:true}
}

export const recruits=[
 ["Радан","human","G","K","G","watch","left","shield spear pick rope horn notes",false],
 ["Тургат","orc","W","G","W","haul","front","spear shield sled rope pick tools",false],
 ["Летта","issar","P","R","P","lead","front","rope lens notes pick horn lamp",true],
 ["Мирен","human","V","I","V","ward","center","focus crystal relic notes lamp pick",false],
 ["Лада","half","H","A","H","heal","back","bandage flask sled pick food notes",false],
 ["Барек","dwarf","C","D","C","haul","right","tools pick rope lamp sled notes",false],
 ["Велан","human","T","I","T","auto","back","focus crystal pick relic lamp notes",false],
 ["Ива","human","R","B","R","relay","right","bow lens horn rope notes pick",false],
 ["Майсэ","elf","A","H","A","heal","back","flask bandage food lamp notes pick",false],
 ["Тим","tull","P","C","P","surface","back","rope pick food notes lamp blanket",false],
 ["Вера","human","B","R","B","watch","back","bow lens rope pick horn spear",false],
 ["Горян","human","I","K","I","deputy","left","relic notes crystal tools pick lamp",true],
 ["Ружа","human","C","H","C","auto","left","tools sled notes bandage pick rope",false],
 ["Став","human","D","P","C","haul","center","tools pick notes rope flask horn",false],
 ["Лещ","tull","R","K","R","relay","front","lens notes horn rope food pick",false],
 ["Мокрин","human","G","W","G","watch","front","spear shield sled rope pick tools",false]
]
// Воспроизводимые биографии. Это условные люди, не исторические герои текстов.
export function recruit(i,{year=initialYear,years=13,id="classes.person."+i,seed=1847,folk,first,second,method="biography"}={}){
 let [name,blood,major,minor,job,duty,line,items,friend]=recruits[i]
 blood=folk||blood;major=first||major;minor=second||minor
 const magical=!!people[blood].magic
 if(!magical){
  if(["V","T"].includes(major))major="C"
  if(["V","T"].includes(minor))minor="R"
 }
 if(first||!magical&&["V","T"].includes(job))job=["D","K"].includes(major)?"C":major
 const h=makeHero({id,name,folk:blood,past:minor,career:job,mentor:major,age:blood==="elf"?97:21,
  talent:magical&&[major,minor,job].some(k=>["V","T"].includes(k)),mark:blood==="half"&&year-years-21>3200?"night":"none",
  oldFriend:friend,method,origin:["crossing","court","outpost","forge","grove","temple"][i%6]},year-years)
 h.focus=major;h.second=minor;h.duty=duty;h.line=line;h.equipment=items.split(" ")
 for(let y=1;y<=years;y++){
  const k=y%4===0?minor:major
  study(h,year-years+y,{lesson:"mixed",track:k,seed,field:y%2===0})
  h.years++
 }
 h.stock=capacity(h,year)
 return h
}
export function sampleTeam({ids=[0,1,2,3,4,5],history=5,years=13,seed=1847,starter=false}={}){
 const s=newTeam(ids.map((i,n)=>recruit(i,{years,id:"classes.member."+n,seed})))
 s.seed=seed
 if(!starter)graduate(s)
 if(history)rehearse(s,history)
 return s
}
export function firstParty(){
 const s=sampleTeam()
 const years=[13,8,23,12,9,17]
 for(let i=1;i<years.length;i++)s.roster[i]=recruit(i,{years:years[i],id:s.roster[i].id})
 return s
}
export function generatedTeam(count,seed,{history=5,years=13,shuffle=false,starter=false}={}){
 requireThat(Number.isInteger(count)&&count>=3&&count<=10,"Недопустимый размер")
 const rand=random("lineage."+seed)
 const bag=recruits.map((_,i)=>i)
 const ids=[]
 while(ids.length<count){
  const pos=Math.floor(rand()*bag.length)
  ids.push(bag.splice(pos,1)[0])
 }
 const team=sampleTeam({ids,history,years,seed,starter:starter||shuffle})
 if(shuffle){
  team.roster=team.roster.map((h,n)=>{
   const folk=choose(folkKeys,rand)
   return recruit(ids[n],{folk,id:h.id,years,seed,method:choose(["points","prologue","biography"],rand)})
  })
  if(!starter)graduate(team)
 }
 return team
}

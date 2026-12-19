import {sampleTeam,firstParty,recruit,eventInput} from "./cases.mjs"
import {grade,newTeam,graduate,rehearse,initialYear,passYears} from "./heroes.mjs"
import {runEvent} from "./field.mjs"

// Пять мест, две неизменные позиции и три предмета выбора. Никаких скрытых встреч.
export const rescuerKeys={
 fourth:["Кому доверить запас","Лекарь","Маг Тектума"],
 third:["Кому доверить вынос","Проводник","Орк с волокушей"],
 fifth:["Кому поручить завал","Мастер","Воин"]
}
export function rescueParty({third=0,fourth=0,fifth=0,friend=true,seed=1847,years=23,history=10}={}){
 const ids=[0,3,third?1:2,fourth?6:4,fifth?15:5]
 const s=sampleTeam({ids,years,history,seed})
 if(!third)s.roster[2].oldFriend=friend
 if(fifth){
  const w=s.roster[4]
  // Приём в обращении с копьём у подобранного воина входит в основную подготовку.
  s.roster[4]=recruit(15,{first:"W",second:"G",id:w.id,years,seed})
 }
 return s
}
export function rescueTrials(seed=1847){
 const rows=[]
 for(const third of [0,1])for(const fourth of [0,1])for(const fifth of [0,1])
 for(const friend of (third?[false]:[true,false])){
  const setup={third,fourth,fifth,friend,seed}
  const name=[third?"Орк":friend?"Товарищ":"Проводник",fourth?"Тектум":"Лекарь",fifth?"Воин":"Мастер"].join(" · ")
  rows.push({setup,name})
 }
 return rows
}
export const templates={
 caravan:["Зимняя межа",[9,14,2,8,1,5],9,14,"caravan","Два тулла ведут обоз по кромке и готовят припасы."],
 surface:["Дежурный у входа",[0,9,2,3,1,5],6,13,"trek","Тулл готовит выход на поверхности. Внизу останутся пятеро."],
 mixed:["Люди переправы",[0,1,2,3,4,5],5,13,"dara","Пример смешанного отряда на шесть мест."],
 prologue:["На первой службе",[0,7,3,4,1,5],0,0,"scout","Три поручения капитана и рекомендация. Все шестеро ещё учатся."],
 trio:["У первой жилы",[0,7,3],0,1,"scout","Страж, разведчик и маг. У всех есть резец."],
 strangers:["Сборная шестёрка",[0,1,2,3,4,5],0,16,"rescue","Первый общий выход. Личная выучка та же, что у старой смены."],
 vets:["Старая смена",[0,1,2,3,4,5],10,16,"rescue","Десять лет вместе. Сравните с теми же людьми при первой встрече."],
 two:["Две школы",[0,1,2,3,6,5],5,13,"dara","Мирен занят защитой, Велан свободен для сдвига."],
 relic:["Без Велиса",[0,2,4,5,11],5,17,"trek","Защитная вещь требует носителя и нескольких кристаллов."],
 all:["Застава",[0,1,2,3,4,5,6,7,8,9],8,15,"overload","Десять мест и семь народов. Один принимает наверху."],
}
export function makeTemplate(id){
 const [,ids,history,years,kind]=templates[id]
 const s=id==="mixed"?firstParty():sampleTeam({ids,history,years,starter:id==="prologue"})
 return {s,kind}
}
export const outcomeNames={ready:"План выполним",overload:"Нужно разгрузиться",late:"Время истекло",blocked:"Поручение недоступно",unprotected:"Защиты не хватит"}
export const fieldsForRoles={G:"guard",W:"carry",B:"hunt",R:"scout",P:"guide",V:"ward",T:"rock",C:"craft",H:"triage",D:"vein",A:"camp",I:"anomaly",K:"drill"}
export const metrics={
 seconds:["Время, с",-1],orders:["Ручные приказы",-1],risk:["Риск, усл. ед.",-1],mana:["Расход силы",-1],
 stone:["Кристаллы",-1],unprotected:["Без защиты",-1],units:["Образцы",1],quality:["Сорт",1],
 overflow_g:["Перегруз, г",-1],left_g:["Оставлено, г",-1],remaining:["Остаток припасов",1]
}

// Проверки редких сочетаний с обычными уроками, без назначения исполнителя или приёма.
export const schoolsOfPractice={
 rim:["Став и первая друза","vein","Первые занятия добычей. Сравните сохранение груза и спешку у жилы.",["D1"]],
 lamp:["Лампа Ивы","anomaly","Разведчику выдали лампу вместо лука. Снимите лампу перед повтором.",["R5"]],
 pulse:["Два учителя Лады","evac","Лекарь с уроками Велиса и посохом. Попробуйте исчерпать запас пациента.",["H5"]],
 dusk:["Тёплый круг","trek","Мирен занят защитой. Ива тоже обучена Велису и сохранила силы на привал.",["V7"]],
 novice:["Вырастить замену","evac","Новый ученик при опытном старшем. Сравните приоритеты обучения и безопасности.",["K5"]],
 handover:["Смена на восьмом","dara","После передачи нити Иве Мирен успевает применить Тектум у завала. Запретите Иве поддержание и сравните.",["V6","T1"]],
 escort:["Оставить часть ноши","evac","Здесь разрешено оставить груз. Снимите разрешение и пересчитайте вынос.",["K6","K7"]]
}
export function schoolParty(key){
 const [,kind]=schoolsOfPractice[key]
 let t,rules={}
 if(key==="rim"){
  t=sampleTeam({ids:[0,13,7],years:0,history:0})
  rules.policy="value"
 }else if(key==="lamp"||key==="pulse"){
  t=sampleTeam({ids:[0,7,3,4,1],years:15})
  t.roster[1].equipment=["lens","lamp","horn","notes","pick","rope"]
  if(key==="pulse"){
   const h=recruit(4,{years:14,first:"H",second:"V",id:t.roster[3].id})
   h.equipment=["focus","bandage","pick","food","notes","crystal"]
   t.roster[3]=h
  }
 }else if(key==="dusk"){
  t=sampleTeam({ids:[0,3,7,10,12],years:23})
  const h=recruit(7,{id:t.roster[2].id,first:"V",second:"R",years:23})
  h.equipment=["focus","crystal","lamp","notes","pick","food"]
  t.roster[2]=h
 }else if(key==="handover"){
  t=graduate(newTeam([recruit(0,{years:17}),recruit(3,{first:"V",second:"T",years:23}),
   recruit(7,{first:"V",second:"R",years:17}),recruit(2),recruit(4)]))
  t.roster[2].equipment=["focus","pick","food","lens","crystal","notes"]
  rehearse(t,5)
  rules.policy="trust"
 }else{
  const members=[0,7,3,1,10].map((id,n)=>recruit(id,{years:key==="novice"&&n===1?0:23,...(n===0?{first:"K",second:"G"}:{})}))
  t=graduate(newTeam(members))
  if(key==="novice"){
   const experienced={...t,roster:t.roster.filter((_,i)=>i!==1)}
   rehearse(experienced,5)
   rules.policy="teach"
  }else{
   rehearse(t,5);rules.allowDrop=true
  }
 }
 return {t,kind,rules}
}

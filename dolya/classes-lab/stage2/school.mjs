import {attrs,tracks,people,builds,origins,families,marks,lessons,modes,ranks,episodes,schools,talentModes,limits,sum,clone} from "./world.mjs"
import {ico,portrait} from "./visual.mjs"
import {esc,kg,years,tag,hint,msg,high,head,btn,actions,select,tick,fields,field,input,numeric,fold,fact,facts,table,rosterPicker,heroNames,skillTable,measures,intro,choices} from "./parts.mjs"
import {indexArts,arts} from "./arts.mjs"
import {grade,rankTop,usableRank,knownArt,readyList,canStudy,makeHero,passYears,currentCourse,courseTime,plans,capacity} from "./heroes.mjs"
import {selectedHero} from "./session.mjs"

const methods={
 biography:"Происхождение, прежнее дело, наставник и подготовка определяют сильные стороны.",
 prologue:"Происхождение и три решения задают характеристики. Часть первой выучки дают выбранные поручения.",
 points:"Распределите 28 очков вручную. Народ, телосложение и возраст учитываются после этого."
}
export function birthView(s,u){
 const t=s.team,d=u.draft,folk=people[d.folk],year=t.year
 const all=choices(tracks,k=>canStudy(d,k))
 const start=choices(tracks,k=>canStudy(d,k)&&!["D","K"].includes(k))
 const possibleMarks=folk.mark&&year-d.age>3200
 const free=28-sum(d.points)
 let h,problem=""
 try{h=makeHero(d,year)}catch(err){problem=err.message}
 const dest={start:"Начать службу с пятью новичками",...(t.roster.length<10?{add:"Взять на свободное место"}:{}),
  ...Object.fromEntries(t.roster.map(h=>[h.id,"Вместо · "+h.name]))}
 const noRoom=!Object.hasOwn(dest,u.target)
 const choice=d.method==="points"?`<div class="points"><div class="row-between"><b>Параметры до поправок</b>${tag("Осталось "+free,free===0?"green":"amber")}</div>
 <div class="grid3">${Object.values(attrs).map((label,i)=>`<div class="pointcell"><small>${label}</small><div class="actions">
 ${btn("subtract","−","","square",i,d.points[i]<=2,"Уменьшить · "+label)}<b>${d.points[i]}</b>${btn("addpoint","+","","square",i,d.points[i]>=7||free<=0,"Увеличить · "+label)}</div></div>`).join("")}</div></div>`:""
 const past=`<div class="stack tight">${episodes.map((row,i)=>select(["У поворота","Находка","Обратный путь"][i],"answer."+i,Object.fromEntries(row.map(([text,k,stat],j)=>[j,text+" · "+tracks[k][0]])),d.answers[i],d.method==="prologue"?"Сильная сторона · "+attrs[row[d.answers[i]][2]]:"")).join("")}</div>`
 const actionsBirth=actions(btn("birth",u.target==="start"?"Начать службу":u.target==="add"?"Принять в отряд":"Заменить спутника","next","primary grow","",!!problem||noRoom),
  btn("savedraft","Сохранить отдельно","save","link","",!!problem))
 return `<div class="titlebar">${head("Новый искатель","Все семь народов открыты для пробы. Подземный состав собирается отдельно.")}${btn("page","К отряду","back","light","roster")}</div>
 <div class="split birth">
 <div class="stack"><article class="card">${head("Народ и семья", "", "", "I · Анкета")}
 <div class="folk-picker">${Object.entries(people).map(([k,p])=>`<button type="button" class="folk ${d.folk===k?"current":""}" data-act="folk" data-val="${k}" aria-pressed="${d.folk===k}">${portrait({...d,folk:k})}<span>${esc(p.name.split(" · ")[0])}</span></button>`).join("")}</div>
 ${msg(folk.name+". "+folk.lore)}
 ${fields(input(d.folk==="tull"?"Внешнее имя":"Имя","d.name",d.name,d.folk==="tull"?"Для своих у тулла есть другое имя.":""),numeric("Возраст","d.age",d.age,18,d.folk==="elf"?460:85,"Рождение в "+(year-d.age)+" г."),
  select("Телосложение","d.build",builds,d.build),select("Происхождение","d.origin",origins,d.origin),
  select("Семья","d.family",families,d.family,families[d.family][1]),select("Метка","d.mark",possibleMarks?marks:{none:"Без метки"},d.mark,possibleMarks?marks[d.mark][1]:"Для этого рождения недоступна","",!possibleMarks))}
 ${folk.magic?tick("Унаследован магический талант","d.talent",d.talent,d.mark==="scatter"?"Эта школа не берёт ученика с рассеянием.":"Сам по себе не даёт плетений."):hint("В этой пробе человеческие школы открыты людям и, как допущение, полукровкам с талантом.")}
 ${d.folk==="issar"?tick("Родился у этого лабиринта","d.native",d.native):""}
 ${d.folk==="dwarf"?tick("Ещё сух","d.dry",d.dry):""}
 ${tick("Знает сокращения Дары","d.oldFriend",d.oldFriend,"Гипотеза для пробы спасения. Нужна также выучка проводника.")}
 </article>
 <article class="card">${head("Что умеет","Все три способа дают поровну опыта и очков характеристик.","","II · Подготовка")}
 <div class="segments">${Object.keys(talentModes).map(k=>btn("method",talentModes[k],"",d.method===k?"picked":"",k)).join("")}</div>
 ${hint(methods[d.method])}${choice}
 ${fields(select("Прежнее занятие","d.past",all,d.past),select("Подготовка к службе","d.career",start,d.career,tracks[d.career][2]),select("Чему учил наставник","d.mentor",all,d.mentor,tracks[d.mentor][2]))}
 ${d.method==="prologue"?past:fold("Поручения будущей службы",past,"birthJobs")}
 </article></div>
 <aside class="stack sticky"><article class="card profile">
 ${h?intro(h,{...t,leader:""},true):`<div class="identity">${portrait(d)}<h2>${esc(d.name||"Без имени")}</h2></div>`}
 ${h?measures(h,year)+skillTable(h,year,3):msg(problem,"warn")}
 ${hint(folk.plan)}
 ${select("Куда направить","u.target",dest,u.target,u.target==="start"?"Прежнюю партию можно вернуть отменой или из архива.":"Меняется только выбранное место.")}
 ${actionsBirth}</article></aside>
 </div>`
}
const ways=h=>choices(tracks,k=>canStudy(h,k))
function courseRow(h,t,after){
 const k=currentCourse(h)
 const p=after.roster.find(a=>a.id===h.id)
 return `<div class="classrow"><div>${btn("student",h.name,"","link",h.id)}<small>${esc(tracks[k][0])}</small></div>
 ${select("Дело","focus."+h.id,ways(h),h.focus,"","inline-field")}
 ${select("Учиться","lesson."+h.id,lessons,h.lesson,"","inline-field")}
 <div class="scorepair"><b>${grade(h,k)} → ${grade(p,k)}</b><small>${esc(ranks[grade(p,k)])}</small></div></div>`
}
export function trainingView(s,u){
 const t=s.team,h=selectedHero(s)
 if(t.phase==="service")return `<article class="card">${head("Сначала первая служба","Закончите поручения капитана и получите рекомендацию.")}
 ${btn("page","К поручениям","back","primary","roster")}</article>`
 const after=clone(t)
 const changes=passYears(after,u.period,u)
 const p=after.roster.find(v=>v.id===h.id),k=currentCourse(h)
 const before=arts.filter(a=>knownArt(h,a)),newArts=arts.filter(a=>knownArt(p,a)&&!knownArt(h,a))
 const practice=[...new Set([...Object.keys(p.xp),p.focus,p.second])].map(code=>[
 esc(tracks[code][0]),(h.xp[code]||0)+" → "+(p.xp[code]||0),grade(h,code)+" → "+grade(p,code),
 usableRank(h,code,t.year)+" → "+usableRank(p,code,after.year),(p.theory[code]||0)+""])
 const plan=courseTime[h.lesson]
 return `<div class="titlebar">${head("Годы службы","Предпросмотр меняется сразу. В летопись попадёт только подтверждённый переход.")}${rosterPicker(s)}</div>
 <div class="split study"><div class="stack">
 <article class="card">
 ${head("Учебный план", "Основное дело, способ и ближайшее изменение ранга.",tag(t.year+" → "+after.year,"amber"))}
 <div class="courses">${t.roster.map(m=>courseRow(m,t,after)).join("")}</div>
 <div class="row-between">${actions(...[1,5,10,30,50].map(n=>btn("years",n+" г.","",u.period===n?"small picked":"small light",n)))}${numeric("Срок, лет","u.period",u.period,1,50,"","narrow")}</div>
 <div class="checks">${tick("Учиться вместе","u.joint",u.joint,"Знакомство и помощь старших.")}${tick("Доступны наставники","u.tutor",u.tutor,"При их отсутствии помогут подготовленные старшие или самостоятельная практика.")}${tick("Есть новые случаи","u.novel",u.novel,"Повторный разбор того же случая не даёт опыта.")}${tick("Часть лет на глубине","u.deep",u.deep,"Богатый фон для полевой пробы. Тулл остаётся наверху.")}</div>
 ${facts(fact(changes.length,"Новых ступеней"),fact(sum(after.roster,x=>x.studyDays)-sum(t.roster,x=>x.studyDays),"Дней занятий"),fact(sum(after.roster,x=>x.tutorDays)-sum(t.roster,x=>x.tutorDays),"Дней с учителем"))}
 ${actions(btn("advance","Прожить "+years(u.period),"clock","primary"),btn("page","К испытаниям","map","light","trial"))}
 ${u.advanced?msg(u.advanced,"success"):""}
 ${fold("Годы получения ступеней",changes.length?table(["Год","Искатель","Дело","Ступень"],changes.map(c=>[c.year,esc(t.roster.find(v=>v.id===c.id).name),esc(tracks[c.track][0]),esc(ranks[c.rank])])):hint("Пока без новых ступеней. Проверьте опыт, теорию и наличие учителя."),"careerHistory")}
 </article>
 <article class="card">${head("Восстановление","Условная передышка между двумя испытаниями. Одна лишь перемотка не начисляет опыт за спасение.")}
 ${fields(numeric("Дней отдыха","u.days",u.days,1,365),tick("Подходящая пища","u.rich",u.rich))}
 ${actions(btn("rest","Дать отряду отдых","clock","light"),btn("page","Запасы и экипировка","hero","link","hero"))}
 ${hint(t.roster.filter(x=>capacity(x,t.year)>0).map(x=>x.name+" · "+x.stock+" из "+capacity(x,t.year)).join("   /   ")||"В составе нет обученных магов.")}</article>
 </div>
 <aside class="stack"><article class="card profile">${intro(h,t)}
 ${fields(select("Как распределить годы","h.plan",plans,h.plan),select("Второе дело","h.second",ways(h),h.second),
 select("Основное дело","h.focus",ways(h),h.focus),select("Способ","h.lesson",lessons,h.lesson))}
 ${msg(lessons[h.lesson][1]+". В обычный год · "+plan[0]+" дней занятий, из них "+plan[1]+" с мастером, полевых разборов "+plan[2]+".")}
 ${hint("Ближайшее дело · "+tracks[k][0]+". Выучка сохраняется, сноровка с годами без практики снижается.")}
 ${table(["Дело","Опыт","Ранг","Сноровка","Теория"],practice)}
 ${high("Станут известны · "+newArts.length)}
 <div class="tags">${newArts.map(a=>tag(a.name,"green")).join("")||tag("Новых приёмов нет","muted")}</div>
 ${hint("Готово с текущим снаряжением · "+readyList(h,t.year,t.mode).length+" → "+readyList(p,after.year,t.mode).length+". До начала занятий известно "+before.length+".")}
 ${btn("page","Подготовить приёмы","hero","light","hero")}
 ${fold("Как работает обучение",hint("Один основной курс за год. Парный план чередует дела, широкий добавляет прежнюю работу и обязанности, смена профессии меняет дело раз в десять лет. Для разных курсов задайте разные первое и второе дела.")+hint("Учитель или смешанная выучка открывает доступ к высшим ступеням и плетениям. Книга накапливает теорию, которую расходуют на последующей практике. Дни занятий служат мерой упущенного рабочего времени.")+hint("Это опыт на срок учёбы. Календарь не разыгрывает смерть или семейные события, а пятьдесят лет службы не гарантируют долгий век."),"teaching")}
 </article></aside></div>`
}

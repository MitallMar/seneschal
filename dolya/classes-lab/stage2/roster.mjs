import {assignments,lines,tracks,people,gear,ranks,episodes,marks,families,origins,builds,limits,lessons,modes,sum,schools,clone} from "./world.mjs"
import {ico,portrait,valley} from "./visual.mjs"
import {esc,kg,years,tag,pill,hint,msg,high,head,btn,actions,select,tick,fields,field,input,fold,fact,facts,table,rosterPicker,leading,skillTable,measures,intro,duties,infoCard} from "./parts.mjs"
import {arts,indexArts,byBranch,trainingLabel,needLabel} from "./arts.mjs"
import {initialYear,leadHero,grade,usableRank,rankTop,ageOf,kinship,knownArt,readyList,preparation,condition,hasMagic,capacity,recruitment,canStudy} from "./heroes.mjs"
import {recruits,recruit,cases} from "./cases.mjs"
import {selectedHero,activeEvent} from "./session.mjs"
import {templates} from "./variants.mjs"

const shortRole=h=>tracks[h.career][0]+(h.focus!==h.career?" · "+tracks[h.focus][0]:"")
function serviceView(s){
 const t=s.team,h=leadHero(t),n=t.service.length
 if(t.phase!=="service")return ""
 return `<article class="card service">
 ${head("На службе у Дары","Учебный пример. Обязанности капитана можно принять после трёх поручений.",tag(n+" из 3","amber"),"Первые поручения")}
 <div class="grid3">${episodes.map((choices,i)=>`<div class="subcard ${n===i?"picked":""}">
 ${high((i+1)+" · "+(n>i?"Исполнено":n===i?"Сейчас":"Впереди"))}
 ${select(["У поворота","Находка","Обратный путь"][i],"service."+i,Object.fromEntries(choices.map((a,j)=>[j,a[0]])),h.answers[i],"Выучка · "+tracks[choices[h.answers[i]][1]][0],"",n!==i||h.method==="prologue")}</div>`).join("")}</div>
 ${h.method==="prologue"?hint("Выбор из анкеты уже распределил исходную подготовку. Теперь подтвердите исполнение по очереди."):""}
 ${actions(btn("service",n===3?"Собрать свой отряд":"Выполнить поручение","next","primary"),btn("graduate","Закончить по выбранным ответам","","plain","",n===3))}
 </article>`
}
function pairView(team,other){
 const name=id=>team.roster.find(h=>h.id===id)?.name
 return `<div class="bonds">${team.roster.filter(h=>h!==other).map(h=>{
  const together=kinship(team,h,other)
  return `<div><span>${esc(name(h.id))}</span>${tag(together>=1?years(together):together?"Одно дело":"Впервые",together>=2?"green":"muted")}</div>`
 }).join("")}</div>`
}
export function rosterView(s,u){
 const t=s.team,h=selectedHero(s),all=t.roster,e=activeEvent(s),leader=leadHero(t)
 const down=all.filter(p=>!e.level||p.folk!=="tull"&&p.duty!=="surface")
 const masses=down.map(m=>condition(m,t.year,e).grams)
 const links=Object.values(t.links)
 const pairYears=Math.floor(sum(links)/(all.length*(all.length-1)/2))
 const full=all.length===10
 const heading=`<section class="banner">${valley()}<div class="banner-content">
 ${high("Устье  /  "+t.year+" год  /  "+(t.phase==="service"?"Служба":"Свой отряд"))}
 <h1>${esc(s.title)}</h1>
 <div class="stampbar">${pill(all.length+" из 10 мест","group")}${pill(pairYears?years(pairYears)+" вместе":"Новая смена","link")}${pill(kg(sum(masses))+" под груз","chest")}</div></div></section>`
 return heading+serviceView(s)+`<div class="split roster-layout"><div class="stack">
 <article class="card team-card">
 ${head("Состав","Выберите спутника, чтобы дать поручение.",actions(btn("picker","Подобрать","group","light"),btn("create","Создать","plus","primary",full?h.id:"add")))}
 <div class="members">${all.map((p,i)=>{
  const main=leading(p)[0],isHere=p.id===s.selected,active=down.includes(p)
  return `<button type="button" class="member ${isHere?"current":""}" data-act="select" data-val="${esc(p.id)}" aria-pressed="${isHere}">
  ${portrait(p)}
  <span class="mc-name"><strong>${esc(p.name)} ${p===leader?ico("crown",16):""}</strong><small>${esc(people[p.folk].name)} · ${ageOf(p,t.year)} г.</small></span>
  <span class="mc-role"><b>${esc(tracks[main][0])}</b><small>${ranks[grade(p,main)]} · ${grade(p,main)}</small></span>
  <span class="mc-duty"><b>${esc(active?assignments[p.duty]:"На поверхности")}</b><small>${esc(active?lines[p.line]:"Вниз не идёт")}</small></span>
  <span class="arrow">${ico("next",17)}</span></button>`
 }).join("")}</div>
 <div class="row-between">${btn("create","Начать новую службу","pen","link","start")}${btn("page","Готовые составы","chest","link","archive")}</div>
 </article>
 <article class="card">
 ${head("Следующий выход",e.brief)}
 ${fields(select("Испытание","s.kind",cases,s.kind),select("Правило подготовки","team.mode",modes,t.mode))}
 ${facts(fact(e.level||"Кромка",e.level?"Ярус":"Поверхность"),fact(down.length,"На выходе"),fact(e.steps.length,"Поручений"))}
 ${e.level&&!down.includes(leader)?msg("Капитан остаётся у входа. Для глубины назначьте обученного заместителя.","warn"):""}
 ${actions(btn("page","Открыть испытание","map","primary","trial"),btn("page","Развивать отряд","book","light","training"))}
 </article>
 </div>
 <aside class="stack" id="selected">
 <article class="card profile">
 ${intro(h,t)}
 ${measures(h,t.year)}
 ${skillTable(h,t.year,2)}
 ${duties(h)}
 ${actions(btn("page","Умения и снаряжение","hero","primary grow","hero"))}
 <div class="row-between">${btn("picker","Заменить","compare","link",h.id)}${btn("remove","Исключить","close","link danger",h.id,h.id===t.leader||all.length===3,"Исключить спутника")}</div>
 </article>
 <article class="card slim">
 ${high("Из летописи","scroll")}<p>${esc(t.log.at(-1)||"Служба начинается у переправы.")}</p>
 ${facts(fact(t.fame.returns,"Возвратов"),fact(t.fame.rescue,"Спасений"),fact(t.fame.contracts,"Договоров"))}
 ${fold("Связи · "+h.name,pairView(t,h),"pairs")}
 ${fold("Название и история",input("Название отряда","s.title",s.title)+hint("Среднее по всем парам отряда округлено вниз. Знакомство с ушедшими не достаётся замене.")+`<ol>${t.log.slice(-12).reverse().map(x=>"<li>"+esc(x)+"</li>").join("")}</ol>`,"name")}
 </article>
 </aside></div>`
}
export function candidates(s,u){
 const t=s.team,selected=selectedHero(s)
 const destination=u.target==="add"&&t.roster.length>=10?selected.id:u.target
 const names=Object.fromEntries(t.roster.map(h=>[h.id,"Вместо · "+h.name]))
 const present=i=>t.roster.some(p=>p.name===recruits[i][0]&&p.id!==destination)
 const order=recruits.map((row,i)=>i).sort((a,b)=>Number(present(a))-Number(present(b)))
 return `<div class="stack">
 ${head("Подобрать спутника","Условная гильдейская книга. Частота встреч и доступность народов в Устье открыты.")}
 ${fields(select("Место","u.target",{...(t.roster.length<10?{add:"Свободное место"}:{}),...names},destination),
 select("Опыт кандидата","u.hireYears",{0:"Первая служба",5:"Пять лет",13:"Тринадцать лет",23:"Двадцать три года"},u.hireYears))}
 ${tick("Свободный подбор для испытания","u.sandbox",u.sandbox,"Позволяет сравнивать составы до признания капитана.")}
 <div class="candidates">${order.map(i=>{
  const h=present(i)?t.roster.find(p=>p.name===recruits[i][0]):recruit(i,{years:u.hireYears,year:t.year}),status=recruitment(t,h,!present(i))
  const exists=present(i)
  return `<div class="pickrow">${portrait(h)}<div><b>${esc(h.name)} · ${esc(people[h.folk].name)}</b><small>${esc(shortRole(h))} · ${esc(ranks[rankTop(h)])}</small>
  <small class="${status.ok?"ok":"attention"}">${esc(exists?"Уже здесь":status.reason)}</small></div>${btn("hire","Взять","plus","light small",i,exists||!u.sandbox&&!status.ok)}</div>`
 }).join("")}</div>
 </div>`
}
function biography(h,t){
 const p=people[h.folk]
 const notes=`<dl><dt>Рождение</dt><dd>${h.birth} г. · ${esc(origins[h.origin][0])}</dd>
 <dt>Дом</dt><dd>${esc(families[h.family][0])}. ${esc(families[h.family][1])}.</dd>
 <dt>Телосложение</dt><dd>${esc(builds[h.build][0])}</dd><dt>Бывшее дело</dt><dd>${esc(tracks[h.past][0])}</dd>
 <dt>Наставник</dt><dd>${esc(tracks[h.mentor][0])}</dd>
 <dt>Метка</dt><dd>${esc(marks[h.mark].join(" · "))}</dd>
 <dt>Талант</dt><dd>${h.talent?hasMagic(h)?"Обучен":"Ещё не обучен":"Не задан"}${hasMagic(h)?" · база "+h.base+" · лет на богатом фоне "+h.deepYears:""}</dd></dl>`
 return high("Народ и семья")+`<p>${esc(p.lore)}</p>`+msg(p.plan)+notes+
  (h.folk==="dwarf"?tick("Сухой перед выходом","h.dry",h.dry):"")+
  (h.folk==="issar"?tick("Свой лабиринт","h.native",h.native):"")+
  tick("Узнаёт отметки Дары","h.oldFriend",h.oldFriend,"Для чтения нужен также приём «Знакомый почерк» и полученная запись.")
}
export function heroView(s,u){
 const t=s.team,h=selectedHero(s),e=activeEvent(s),body=condition(h,t.year,e),known=arts.filter(a=>knownArt(h,a))
 const ready=readyList(h,t.year,t.mode)
 const pickable=known.filter(a=>a.rank>=3)
 const track=grade(h,h.focus)
 const next=byBranch[h.focus].find(a=>a.rank>track)
 return `<div class="titlebar">${head("Искатель","Выучка остаётся при смене поручения и места в строю.")}${rosterPicker(s)}</div>
 <div class="split flip">
 <aside class="stack"><article class="card profile">${intro(h,t,true)}${measures(h,t.year)}${duties(h)}
 ${actions(btn("leader","Передать командование","crown","light grow",h.id,h.id===t.leader||t.phase==="service"))}
 ${actions(btn("saveperson","Сохранить героя","save","link"),btn("create","Новый на место","plus","link",h.id))}</article>
 <article class="card">${biography(h,t)}${fold("Знакомство в отряде",pairView(t,h),"heroPairs")}</article></aside>
 <div class="stack">
 <article class="card">${head("Снаряжение","Возьмите до шести вещей. Для обычной добычи достаточно резца.",tag(h.equipment.length+" из 6","amber"))}
 <div class="gear">${Object.entries(gear).map(([k,[name,g,ml]])=>`<label class="equip ${h.equipment.includes(k)?"on":""}"><input type="checkbox" data-key="gear.${k}" ${h.equipment.includes(k)?"checked":""} ${h.equipment.length>=6&&!h.equipment.includes(k)?"disabled":""}><span>${esc(name)}<small>${kg(g)} · ${ml} мл</small></span></label>`).join("")}</div>
 ${facts(fact(kg(body.mass),"Надето"),fact(kg(body.grams),"Под груз"),fact(body.ml+" мл","Объём свободен"))}
 ${body.hints.length?msg(body.hints.join(" · ")):""}
 ${actions(btn("page","Испытать","map","primary","trial"),btn("page","К отряду","group","plain","roster"))}</article>
 <article class="card">${head("Выучка",tracks[h.focus][2],btn("page","Выбрать курс","book","light","training"))}
 ${skillTable(h,t.year)}
 ${next?msg("Следующий приём · "+next.name+". До порога осталось "+(limits[next.rank]-(h.xp[h.focus]||0))+" ед. "+(schools.includes(h.focus)?"Для плетения нужен урок.":"")):hint("Достигнута высшая ступень текущего дела. Можно сменить курс.")}
 ${h.wardLesson?tick("Разрешить фоновый оберег","h.allowWard",h.allowWard,"Постоянная защита на глубине занимает внимание. Это отдельный урок Велиса со второй ступени."):""}
 ${hasMagic(h)?fold("Книга плетений",hint("Запас "+h.stock+" из "+capacity(h,t.year)+". Учитель открывает плетения до освоенной ступени. После второй ступени Велиса он также показывает поддержание защиты на глубине.")+`<div class="tags">${h.spells.map(k=>tag(indexArts[k].name)).join("")}</div>`,"spells",true):""}</article>
 <article class="card">${head("Приёмы","Условия места и занятость проверяются на самой работе.",tag(ready.length+" из "+known.length+" готовы","green"))}
 ${fields(select("Правило","team.mode",modes,t.mode),select("Выбор для одного приёма","h.pin",{"":"По основному делу",...Object.fromEntries(pickable.map(a=>[a.code,a.name]))},h.pin,"Для режима «Один особый приём»","",t.mode!=="one"))}
 ${known.map(a=>`<div class="artrow"><div>${btn("lookup",a.name,"","link",a.code)}<small>${esc(preparation(h,a,t.year,t.mode)||needLabel(a))}</small></div>${tick("Взять","enabled."+a.code,!h.blocked.includes(a.code))}</div>`).join("")}
 ${btn("page","Открыть справочник","scroll","plain","catalog")}</article>
 </div></div>`
}

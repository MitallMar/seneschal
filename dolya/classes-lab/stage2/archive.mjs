import {tracks,people,gear,marks,lessons,modes,fieldjobs,ranks,schools} from "./world.mjs"
import {ico,portrait} from "./visual.mjs"
import {esc,kg,years,tag,hint,msg,high,head,btn,actions,select,tick,fields,field,input,numeric,fold,fact,facts,table,rosterPicker,heroNames,skillTable,measures,intro,choices,num,period,sign,infoCard} from "./parts.mjs"
import {arts,indexArts,byBranch,trainingLabel,needLabel,priceLabel,yieldLabel} from "./arts.mjs"
import {selectedHero,readIndividual,openSession} from "./session.mjs"
import {knownArt,preparation,ageOf} from "./heroes.mjs"
import {templates,schoolsOfPractice} from "./variants.mjs"
import {cases} from "./cases.mjs"

const perPage=9
export function filtered(s,u){
 const h=selectedHero(s)
 const query=u.query.trim().toLocaleLowerCase("ru")
 return arts.filter(a=>{
  if(u.branch&&u.branch!==a.branch)return false
  if(u.work&&u.work!==a.job)return false
  if(u.show==="ready"&&preparation(h,a,s.team.year,s.team.mode))return false
  if(u.show==="known"&&!knownArt(h,a))return false
  if(u.show==="folk"&&!a.born)return false
  if(u.show==="orders"&&!a.gain.o&&!a.gain.proof&&!a.gain.echo)return false
  if(u.show==="spells"&&!schools.includes(a.branch))return false
  if(u.only&&u.only!==a.code)return false
  return !query||[a.code,a.name,a.description,a.choice,needLabel(a),trainingLabel(a),yieldLabel(a)].some(x=>x.toLocaleLowerCase("ru").includes(query))
 })
}
export function catalogHits(s,u){
 const h=selectedHero(s),found=filtered(s,u)
 const pages=Math.ceil(found.length/perPage)
 const page=Math.min(u.sheet,Math.max(0,pages-1))
 const paginate=pages>1?actions(btn("sheet","Назад","back","plain small",page-1,page===0),tag((page+1)+" / "+pages),btn("sheet","Дальше","next","light small",page+1,page===pages-1)):""
 return `<div class="row-between"><b>Найдено ${found.length} из ${arts.length}</b>${paginate}</div>
 <div class="art-grid">${found.slice(page*perPage,(page+1)*perPage).map(a=>infoCard(a,h,s.team)).join("")}</div>
 ${found.length?"":msg("По этим условиям приёмов нет. Снимите часть фильтров.")}${paginate?`<div class="bottom-nav">${paginate}</div>`:""}`
}
export function catalogView(s,u){
 const classes=choices(tracks),folk=Object.fromEntries(Object.entries(people).map(([k,p])=>[k,p.name]))
 return `<div class="titlebar">${head("Приёмы","Условия и цены в этой книге — пробные. Кнопка проверки создаёт отдельную учебную команду.")}${rosterPicker(s)}</div>
 <article class="card filters">
 <div class="filter-grid">${input("Поиск","u.query",u.query,"",80)}${select("Дело или народ","u.branch",{"":"Все направления",...classes,...folk},u.branch)}
 ${select("Работа","u.work",{"":"Все работы",...choices(fieldjobs)},u.work)}
 ${select("Показать","u.show",{all:"Всю книгу",known:"Уже известно",ready:"Подготовлено",folk:"Приёмы народов",orders:"Приказы и связь",spells:"Плетения школ"},u.show)}</div>
 ${actions(btn("clearSearch","Снять фильтры","undo","link"),u.only?tag("Открыта карточка · "+indexArts[u.only].name,"amber"):"",btn("page","Снаряжение и подготовка","hero","link","hero"))}
 </article>
 <div id="hits" class="stack">${catalogHits(s,u)}</div>`
}
export function savePanel(s,u,asHero=false){
 const h=selectedHero(s)
 return `<div class="stack">${head(asHero?"Записать искателя":"Записать партию",asHero?"Сохраняются анкета, обучение, вещи и журнал опыта.":"Сохраняются участники, связи, учебные планы, условия и внешнее событие.")}
 ${input("Название записи","u.label",u.label)}
 ${!u.storage?msg("Это окно не разрешило локальное хранилище. Скачайте файл для повторного открытия.","warn"):hint("Записи этого браузера привязаны к месту открытия книги. Для переноса используйте файл JSON.")}
 ${actions(btn("store","Записать в архив","save","primary",asHero?"person":"team",!u.storage),btn(asHero?"exportHero":"exportTeam","Скачать JSON","down","light"))}
 </div>`
}
export function archiveView(s,u){
 const h=selectedHero(s)
 return `<div class="titlebar">${head("Архив","Именованные записи сохраняются в этом браузере. Переносимый вариант — файл JSON.")}${btn("openFile","Открыть файл","book","primary")}</div>
 <div class="split">
 <div class="stack"><article class="card">
 ${head("Мои записи",u.storage?"Текущая партия запоминается автоматически. Запись выбранной пробы А действует до закрытия страницы.":"Локальное хранилище недоступно. Воспользуйтесь файлами.")}
 ${actions(btn("save","Записать партию","save","light"),btn("saveperson","Искателя · "+h.name,"hero","light"))}
 <div class="saved-list">${u.saves.length?u.saves.map((row,i)=>`<div class="saveentry"><div>${tag(row.kind==="person"?"Искатель":"Отряд",row.kind==="person"?"amber":"green")}<b>${esc(row.label)}</b>
 <small>${esc(row.caption)}</small></div>${actions(btn("openRecord","Открыть","","light small",i),btn("downloadRecord","","down","plain square",i,false,"Скачать запись"),btn("deleteRecord","","close","plain square danger",i,false,"Удалить запись"))}</div>`).join(""):hint("Здесь появятся записи вашего отряда и отдельных искателей.")}</div>
 </article>
 <article class="card">${head("Готовые составы","Каждый открывается в новой копии. Можно отменить замену.")}
 <div class="template-grid">${Object.entries(templates).map(([k,[name,ids,history,years,kind,brief]])=>`<button type="button" class="template" data-act="template" data-val="${k}">${high(ids.length+" мест · "+cases[kind][0])}<h3>${esc(name)}</h3><span>${esc(brief)}</span></button>`).join("")}</div>
 </article>
 <article class="card">${head("Особые случаи","Шесть партий для редких приёмов. Исполнителя и способ выберет сам расчёт.")}
 <div class="template-grid">${Object.entries(schoolsOfPractice).map(([k,[name,kind,brief]])=>`<button type="button" class="template" data-act="practice" data-val="${k}">${high(cases[kind][0])}<h3>${esc(name)}</h3><span>${esc(brief)}</span></button>`).join("")}</div>
 </article></div>
 <aside class="stack">
 <article class="card profile">${intro(h,s.team)}
 ${select("Для отдельной записи","s.selected",heroNames(s.team),s.selected)}
 ${actions(btn("exportHero","Скачать искателя","down","light grow"),btn("exportTeam","Скачать партию","down","light grow"),btn("exportReceipt","Вход и намерения","down","link"))}</article>
 <article class="card">${head("Как начать")}
 ${hint("Создайте героя и выберите первую службу. После трёх поручений получите рекомендацию капитана, затем подберите пятерых. В лаборатории можно сразу открывать готовые составы.")}
 ${btn("create","Создать героя","plus","primary","start")}
 ${hint("Сначала запомните одну пробу в испытаниях. Передайте оберег или замените участника. Вернувшись, сравните трудность, приказы и цену решения.")}
 ${btn("help","Границы модели","help","link")}</article>
 </aside></div>`
}
export function installPanel(s,u){
 const item=readIndividual(u.incoming),h=item.hero,t=s.team
 const allowed=item.year<=t.year
 const options={own:"Открыть с отдельной пятёркой",...(allowed&&t.roster.length<10?{add:"Добавить в отряд"}:{}),...(allowed?Object.fromEntries(t.roster.map(m=>[m.id,"Вместо · "+m.name])):{})}
 return `<div class="stack">${head("Принять искателя")}
 ${intro(h,{year:item.year,leader:"",phase:"captain"},true)}${skillTable(h,item.year,3)}
 ${select("Место","u.target",options,u.target,allowed?"Уход спутника разрывает его прежние связи.":"Искатель из более позднего года. Его можно открыть с отдельной пятёркой.")}
 ${btn("install","Открыть","next","primary")}</div>`
}
export function helpView(){
 return `<div class="stack">${head("Как читать эту книгу","Лаборатория 04 · второе издание")}
 ${msg("Семь народов и все способы учёбы доступны для сравнения. Все числа, имена и состав местного найма служат проверке замысла.")}
 <div><h3>Один выход</h3><p>Выберите готовую партию или начните службу. Поставьте мага и сухого гнома по разные стороны строя. Запомните испытание, переставьте гнома к магу и посмотрите, на что ушла сила.</p></div>
 <div><h3>Одна карьера</h3><p>Передайте обязанности на время учёбы. Сравните пять лет работы и пять лет у мастера через отмену. В списке искателя отключайте известные приёмы, меняйте снаряжение и подготовку.</p></div>
 <div><h3>Мир и границы</h3><p>Человек учится магии при таланте. Альв зовёт себя Сайвэ. Здесь полукровка только лесной крови. Орк не разбудит ручную вещь. Сухой гном ослабит действие Велиса рядом. Иссар отличит ступень, но не раскроет всю дорогу. Тулл встречает людей на поверхности. Далёкие великаны в Устье недоступны.</p></div>
 <div><h3>Что означает ответ</h3><p>Итог оценивает поручения при заданных условиях. Отсюда нельзя вывести исход боя, лечения, перемещения или встречи. Владелец события решает, что произошло. Дополнительный риск — условный индекс, меньшие значения предпочтительны.</p></div>
 <div><h3>Сохранение</h3><p>При открытии с диска доступ к архиву зависит от браузера. Выгрузите партию и героя в файлы. Отмена хранит до тридцати последних изменений текущего открытия. Для испытания отряда из трёх человек есть шаблон в архиве.</p></div>
 ${btn("dismiss","Вернуться","back","light")}</div>`
}

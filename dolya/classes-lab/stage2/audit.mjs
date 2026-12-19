// Срезы для проверки замысла. Отчёт и примеры воспроизводятся без браузера и сети.
import assert from "node:assert/strict"
import {readFileSync,writeFileSync} from "node:fs"
import {join,dirname} from "node:path"
import {fileURLToPath} from "node:url"
import {people,tracks,fieldjobs,policyNames,modes,ranks,lessons,sum,dararequest,clone} from "./world.mjs"
import {arts,indexArts,byBranch,trainingLabel,needLabel,priceLabel,yieldLabel} from "./arts.mjs"
import {plans,grade,loadTeam,saveTeam} from "./heroes.mjs"
import {eventInput,cases,sampleTeam,generatedTeam,firstParty} from "./cases.mjs"
import {schoolParty,schoolsOfPractice,rescueParty,outcomeNames} from "./variants.mjs"
import {sessionFor,exchange,simulate,openSession} from "./session.mjs"
import {runEvent,receipt} from "./field.mjs"
import {intentMap,legacyDispatch,mapToKit} from "./bridge.mjs"
import * as p from "./surveys.mjs"

const src=dirname(fileURLToPath(import.meta.url)),check=process.argv.includes("--check")
const keys=Object.keys,entries=Object.entries
const files=[]
function publish(name,text){
 const path=join(src,name)
 const content=text.trimEnd()+"\n"
 if(check)assert(readFileSync(path,"utf8").replace(/\r\n/g,"\n")===content,"Не совпадает "+name)
 else writeFileSync(path,content,"utf8")
 files.push(name)
}
const cell=v=>String(v??"—").replaceAll("|"," / ").replace(/\s+\n/g," ").replaceAll("\n"," ")
function table(header,rows){
 const line=row=>{
  assert.equal(row.length,header.length,"Колонки · "+header[0]+" · "+row[0])
  return "| "+row.map(cell).join(" | ")+" |"
 }
 return [line(header),line(header.map(()=>"---")),...rows.map(line)].join("\n")
}
const mean=sum=>sum.complete?Math.round(sum.times/sum.complete*10)/10:"—"
const strIds=arr=>arr.join(", ")||"нет"
const best=(dict,n)=>entries(dict).sort((a,b)=>b[1]-a[1]||(a[0]<b[0]?-1:1)).slice(0,n).map(([k,v])=>k+" ("+v+")").join(", ")
const allKinds=keys(cases)
const summaryColumns=["Всего","Готово","%","Поздно","Груз","Брешь","Стоп","с","Риск","Ручн.","Сила","Камни","Шт.","Сорт"]
const results=(label,rows)=>table([label,...summaryColumns],rows)
const group=(label,dict,fn)=>results(label,entries(dict).map(([k,total])=>[fn(k),...p.line(total)]))
const artsRows=p.artsStudy(),creation=p.creationStudy(),school=p.teachingStudy(),long=p.longStudy(),mentor=p.mentorCheck(),joint=p.teamStudy()
const rescue=p.daraStudy(),young=p.daraRecord(11),vets=p.daraRecord(23)
assert.deepEqual(vets.exchange.request,dararequest)
const duty=p.dutyStudy(),folk=p.folkStudy(),lineups=p.lineupsStudy(),strain=p.strainStudy(),cred=p.commandRecord()
console.log("Завершены карьеры, командование и случаи Дары")
const combos=p.comboStudy(),absence=p.ablationStudy(),extension=p.extendedStudy(),batch=p.batchStudy()
const rare=keys(batch.ability).filter(k=>!batch.ability[k].used&&!extension.counts[k])
const schools=[],seen=new Set()
const strictRows=[3,6,11].map(index=>{
 const test=p.seeds.map(seed=>{
  const team=sampleTeam({ids:[0,1,2,index,4,5],seed,years:17})
  const e=eventInput("trek",seed,8)
  const plain=runEvent(team,e,{},false)
  const strict=runEvent(team,{...e,liveWard:true},{},false)
  assert.equal(strict.status,index===3?"ready":"unprotected")
  return {plain,strict}
 })
 const count=key=>test.filter(z=>z[key].status==="ready").length
 return [{3:"Велис",6:"Тектум",11:"Знаток вещей"}[index],count("plain"),count("strict"),sum(test,r=>r.strict.unprotected)/test.length]
})
const rotation=[true,false].map(active=>{
 const {t,kind,rules}=schoolParty("handover")
 const [first,second]=t.roster.slice(1,3)
 second.allowWard=active
 const r=runEvent(t,eventInput(kind),rules)
 const shift=r.steps.find(z=>z.code==="V6")
 const work=r.steps.find(z=>z.job==="rock")
 assert.equal(r.status,"ready")
 assert.equal(!!shift,active)
 assert.equal(shift?.transfer_id,active?second.id:undefined)
 assert.equal(work.holder_id,active?second.id:first.id)
 assert.equal(work.code,active?"T1":"G2")
 assert.equal(work.hero===first.id,active)
 return [active?"Можно":"Нельзя",...r.people.slice(1,3).map(v=>v.held),work.who+" · "+work.code,r.seconds,r.orders,r.risk,r.mana]
})
for(const k of keys(schoolsOfPractice)){
 const {t,kind,rules}=schoolParty(k)
 const [name,,brief,expected]=schoolsOfPractice[k]
 const s=sessionFor(t,kind,name)
 Object.assign(s.config,rules)
 const r=simulate(openSession(JSON.stringify(s)))
 assert(!s.config.prioritize&&!s.config.force)
 assert.equal(r.status,"ready")
 for(const code of expected){
  assert(r.steps.some(z=>z.code===code),code+" не выбран")
  seen.add(code)
 }
 schools.push([name,cases[kind][0],policyNames[s.config.policy],expected.join(", "),r.seconds,r.risk,r.orders,brief])
}
const missing=rare.filter(x=>!seen.has(x))
assert.deepEqual(missing,[],"Нет свободной пробы для "+missing)
const early=artsRows.filter(t=>!t.before)
const classLoss=entries(batch.ability).filter(([k,v])=>v.hurt>0)
const ordinary=keys(batch.ability).filter(k=>batch.ability[k].used>0)
const fewer=artsRows.filter(v=>v.manual)
const active=artsRows.filter(v=>batch.ability[v.code].manual>0)
const statuses={ready:"готов",late:"опоздание",overload:"перегруз",blocked:"остановка",unprotected:"брешь"}
assert.equal(batch.teams,192)
assert.equal(batch.base.count,8064)
assert.equal(batch.changes.better-batch.changes.worse,batch.base.ready-batch.before.ready)
assert(batch.base.ready>batch.before.ready&&batch.before.unprotected>batch.base.unprotected)
assert.equal(artsRows.length,112)
assert(early.length>0&&fewer.length>0&&combos.alternatives>0)
assert(Object.values(combos.intersection).every(x=>!x.length))
const counts=Object.fromEntries(keys(plans).map(k=>[k,long.filter(v=>v.plan===k).map(v=>v.maxMaster)]))
assert(Math.max(...Object.values(counts).flat())<13)
const bucket=key=>batch[key]??{}
const report=[]
const put=(...parts)=>report.push(...parts)
const names={planned:"Разданы роли",free:"Все на подмене",off:"Без приёмов",hand:"Без постоянного приказа"}
const revision=k=>k==="early"?"До":"После"
const show=n=>names[n]||n
put("# Результаты 04.2 · кого взять и чему учить",
"Числа относятся к искусственно подобранным командам стенда. Для статистики населения, выживания или партий игроков нужны другие данные. Алгоритм получает уже заданные работы. Темп, индекс риска и стоимость позволяют сравнить планы при одном входе. Наличие носильщиков ещё не означает, что помощь успела к людям.",
"Повторить из каталога исходников можно командой `node audit.mjs --check`. Контрольные зёрна — "+p.seeds.join(", ")+". Начальные варианты, проверяемые колонки и пересмотр решений описаны в [модели](MODEL.md). Там же приведены единицы. В [справочнике](ABILITIES.md) у каждой карточки есть отдельная проверка.",
"## Первый герой",
"Условный человек, 24 года, обычное телосложение. Прошлое C, первая служба G, наставник H. По 28 исходных очков, 56 единиц выучки. Вариант через поручения переносит часть выучки на действия пролога. Столбец дел показывает только достигнутую первую ступень и выше. В трёх пробах назначен сам ученик. Далее среднее время только его шага за двенадцать зёрен.",
table(["Начало","Сила / ловкость / стойкость / чутьё / рассудок / воля","Дела","След, с","Дозор, с","Ноша, с"],creation),
"## Срок до мастера",
"Один и тот же страж G уже брал начальные уроки. От старта до конца проходит 50 лет. Мастер — ступень 6, наставник — 7. Столбец «До 7» усреднён только по достигшим этой ступени. Дни занятий служат мерой упущенного рабочего времени, число рассмотренных случаев задаётся программой курса. Успех в реальном походе по ним не разыгрывается.",
table(["Способ","Достигли 6 из 12","До 6, лет","До 7, лет","Ранг к 50","Дни занятий","Из них с мастером","Теория","Случаи"],school),
"За одни книги растёт теория. Отдельно проверены чередование чтения и полевой службы, разбор одного и того же наблюдения и отсутствие внешнего наставника. Когда курс начинается совсем без старшего, новая выучка упирается в допуск к четвёртой ступени. У приведённого стража начальный показ уже был.",
"### Помощник и смена профессии",
table(["Новичок со стражем","Опыт G","Ранг","До 4, лет","Общих лет"],mentor.versions),
"Одинаковый ученик сменил прежнего спутника. При совместной службе помощь доступна после знакомства, в отдельном варианте оба учатся раздельно. Во второй пробе за 19 лет страж дошёл до ступени "+mentor.keep+", затем за 22 года выучился на лекаря до "+mentor.next+". За это время сноровка стража упала до "+mentor.rust+". После года упражнений восстановилась до "+mentor.regain+". Знание при смене дела не стиралось.",
"## Пятьдесят лет в одном отряде",
"Стартуют шестеро с обычной начальной выучкой, 12 зёрен. По одному курсу на человека за год, с учителем, часть работы на богатом фоне. Наличие учителей здесь оптимистично. Показаны средние на одного человека из 72 карточек за срез. Столбец «Макс.» — наибольшее число мастерств у одного. Складывать колонки разных возрастов нельзя.",
table(["План","Стаж","Дел ≥3","Сноровка ≥3","Мастерств ≥6","Макс.","Знает","Готово по обстановке","С одним особым","Всё изученное"],
 long.filter((x,i)=>x.period||!i).map(x=>[plans[x.plan],x.period,x.rank,x.current,x.master,x.maxMaster,x.learned,...x.modes.map(m=>m[1])])),
"Один особый приём оставляет все низшие и одно подготовленное действие от третьей ступени. Здесь используется выбор по основному делу. При подготовке по обстановке нужны свежая практика и вещи. При варианте «Всё изученное» опыт не забывается, технические условия и занятость сохраняются. Новичкам иногда полезнее два дела, чем один длинный курс. Сравнение ниже проверяет реальный выбор методов через 50 лет на тех же 16 испытаниях.",
"## Как читать сводки",
"Всего — число прогонов, «Готово» — все работы уложились в лимит, помещаются и прикрыты при необходимости. При одновременных помехах показана одна в порядке остановка, брешь защиты, перегруз, опоздание. Эти колонки и готовность дают весь объём. Секунды, условный риск, ручные приказы, затраченная сила и камни усреднены по законченным планам, включая опоздавшие, перегруженные и с брешью. Добыча и сорт усредняются лишь там, где получен образец. Прочерк означает отсутствие наблюдений.",
results("План через 50 лет",long.filter(x=>x.period===50).flatMap(x=>x.modes.map(([mode,ready,...values])=>[plans[x.plan]+" · "+modes[mode],...values]))),
"## Связи и приказы",
"Первые пять строк — одни и те же личные карточки со стажем 16 лет. У первой строки нет совместных лет, у следующих четырёх их десять. Для двух опытов без капитана у Летты последние пять лет отданы K. Меняется только её назначение заместителем. В последней строке нового ведущего поставили с той же выучкой и без старых связей. По 8 одинаковых заданий на зерно, включая спасение Дары и тревогу.",
results("Группа",joint),
"Пример переговоров. При первом найме ветерана — «"+cred.before.reason+"». При подтверждённом спасении — «"+cred.accepts.reason+"». Если кандидата нет в Устье — «"+cred.decline.reason+"». Всё это условия стенда.",
"### Рутинные действия",
"Стаж 13 лет, вместе 5 лет, 16 испытаний на зерно. Ручные — суммарное число отдельных указаний в каждой серии. Методы с осмысленным выбором могут добавить поручения. Снижение рутины проверяется при отдельном приоритете. В раннем решении любой свободный участник получал ту же скидку на назначение, что и заранее поставленный. Теперь подмена действует по отработанному знаку при выбытии.",
table(["Редакция","Приоритет","Поручения","Готово из 192","Ручные","Среднее, с","Риск"],duty.map(x=>[revision(x.revision),policyNames[x.policy],show(x.change),x.tally.ready,x.tally.manual,mean(x.tally),p.line(x.tally)[8]])))

put("## Народы и границы работы",
"Сопоставляется время одного поручения назначенного исполнителя. «Свободно» — сколько граммов он может принять после собственных вещей, «место» — что освобождает выбранный метод. Последние две колонки относятся ко всему плану. Ступень и тяга — отдельные признаки, не шкала диагноза. У человека и орка одинаковы стаж, G, K, вещи и назначение. Для ручной вещи она остаётся только у сравниваемого. У ночного зрения сравнивать два народа в пределах одной освещённости. У тулла изменяется и срок совместной службы.",
table(["Проба","Приём","с","Риск","Ручн.","Сила","Место, г","Свободно, г","Ступень","Тяга","Брешь","Камни"],folk),
"У сухого гнома было такое же снаряжение и прежнее обучение. Для света меняется место или насыщение гнома. Для сравнения сдвига и толчка использованы контрольные команды из [справочника](ABILITIES.md) с гномом. При отказе толчка таблица показывает физическую замену. В других условиях вместо неё может остаться обычная помощь.",
"### Один занятый и второй свободный маг",
"Дальний выход, шестеро, стаж 17 лет, по 12 зёрен. Между первыми двумя строками одного яруса меняется Лада на Велана. Уровень 2 оставлен верхним контролем. На 8 и 14 нужна защита, меняется цена бреши. Число работ задано одним шаблоном, реальную длительность похода или множество переходов это не имитирует.",
table(["Кого взяли","Ярус","Готово из 12","с","Риск","Ручн.","Сила","Камни","Удержано магом","Без защиты","Приёмов Тек"],
 [2,8,14].flatMap(d=>lineups.filter(v=>v.level===d).map(v=>[v.name,d,v.line[1],...v.line.slice(7,12),v.held,v.gaps,v.shots]))),
"### Где действительно нужен маг",
"Отдельный вход от хозяина участка требует непрерывного поддержания. Сравнение на восьмом ярусе при тех же шести местах, трёх кристаллах и девяти работах. Прошлый расчёт с одной вещью годится для короткой серии подходящих работ. Он ничего не гарантирует про всю дорогу, долгий спуск и обратный путь.",
table(["Кто на четвёртом месте","Обычное условие из 12","Непрерывное из 12","Брешь, работ в среднем"],strictRows),
"### Смена на восьмом",
"У архивной пятёрки Мирен учился обеим школам. В обоих случаях Ива знает Велис и служит рядом с Миреном пять лет. Меняется только разрешение Иве поддерживать защиту. Зерно 1847, приоритет сокращения числа приказов. Отдельно проверен отказ V6 с одним лишь Тектумом у сменщика. Число занятых работ включает оплаченные наперёд.",
table(["Передача","Держит Мирен","Держит Ива","Завал","с","Ручн.","Риск","Сила"],rotation),
"## Известие о Даре",
"Гонец увидел положение на 90 000 с, пост получил сообщение на 108 000 с при сроке 86 400 с. Докладу пять часов, опоздание шесть часов. Принято только известие, контакт не подтверждён. Для сравнения добавлены наблюдаемые сокращения в отдельной записи. Убрать их можно в обстановке. Набор испытаний длительностью 2 220 с условный. Он не включает поиск прохода от форпоста и дорогу на восьмой ярус.",
"Пять мест. Остаются Радан и Мирен. Проводник и товарищ — одна и та же Летта, меняется только знакомство с отметками. Орк — Тургат. Вторая пара — лекарь Лада или Велан Тектума. Третья — мастер Барек или воин Мокрин. Стаж 23 года, вместе десять лет. Для 12 зёрен ниже показаны издержки при бережном расходовании. «Срочно» — сколько из 12 уже готовых планов укладываются также в 1 000 с без пересмотра. Цепочка у зерна 1847 читает путь, завал, помощь и вынос.",
table(["Три места","Готово","Срочно","с","Риск","Ручн.","Сила","Своб., кг","Чтений P7","Цепочка"],rescue.map(x=>{
 const v=x.values[1]
 return [x.name,v.ready,v.quick,v.time,v.risk,v.orders,v.mana,v.room,v.script,x.notes]
})),
"Если старший бережёт людей или спешит, набор решений меняется даже при тех же местах. Для сравнения ниже по две цели на тех же входах.",
table(["Три места","Осторожно, с","Риск","Приказы","P7","Спешить, с","Риск","Приказы","P7"],rescue.map(x=>[x.name,...[x.values[0],x.values[2]].flatMap(v=>[v.time,v.risk,v.orders,v.script])])),
"### Что записать после подтверждения",
"Первые пять мест, приоритет экономии, зерно 1847. Сравнение при разном личном стаже. Ниже отдельно выучка за подтверждённый разбор спасения, лучший опыт исполнителя за каждое дело и расход силы. Если навык уже упёрся в потолок, остаётся практика, прибавки очков нет. Действие с выбытием или без подтверждения спасения не даёт этой репутации.",
table(["Стаж","Кому","Практика","Фактическая прибавка","Сила"],[young,vets].flatMap((record,i)=>record.after_external_confirmation.credit.map(x=>[i?23:11,x.name,strIds(x.practice),strIds(entries(x.xp).map(([k,n])=>k+" +"+n)),x.spent]))),
"У каждого варианта добавилось по одному возврату и спасению, появилась связь с товарищами Дары. Повтор после загрузки не дал второго зачёта. Вход, выход и отдельная квитанция подтверждения собраны в [examples.json](examples.json).",
"## Раскладка по составам и ярусам",
"Для каждого из восьми размеров и двенадцати зёрен взяты две синтетические подборки с 13 годами занятий и 5 общими годами. Одна использует роли из книги, другая меняет народ и способ создания. Две подборки связаны и не образуют независимую случайную выборку. Это "+batch.teams+" исходных составов. В каждом 13 шаблонов проверены на ярусах 2, 6 и 10, ещё два на поверхности и просьба Дары на восьмом. Длительности шагов и объём жилы варьируются по зерну, противники не создаются.",
"Суммарно в исходных карточках — "+entries(batch.blood).map(([k,n])=>people[k].name+" "+n).join(", ")+". Это охват, а не доли населения.",
group("Размер книги",batch.bySize,k=>k),
group("Ярус",batch.byLevel,k=>k),
group("Задача",batch.byKind,k=>cases[k][0]),
"При требовании потери лучшего специалиста нельзя исключать случайного человека, если специалиста уже не было. Поэтому отдельно отмечены фактические выбытия P — "+batch.lost["lossP.removed"]+", V — "+batch.lost["lossV.removed"]+". Изначально не было подходящего P в "+batch.lost["lossP.absent"]+" пробах и V в "+batch.lost["lossV.absent"]+".",
"### До и после пересмотра",
results("Правила",[["Ранние",...p.line(batch.before)],["Текущие",...p.line(batch.base)],["Текущие без 112 приёмов",...p.line(batch.noArts)]]),
"Вариант «без приёмов» сохраняет личные базовые навыки, дежурную защиту с пройденным уроком, физику и вещи. Между ранней и текущей редакциями изменились назначения или измерения в "+batch.changes.choices+" случаях. При общем сроке перешли в выполнимые "+batch.changes.better+", в обратную сторону "+batch.changes.worse+". Переход на активируемую замену оберега расходует больше кристаллов. Снижение числа брешей выявляет ранее скрытые перегрузы.",
"При включённом поиске замены восстановлено после перегруза "+batch.allocation.overload+" планов и после опоздания "+batch.allocation.late+". Из них риск вырос в "+batch.allocation.riskier+". В книге показано, что было заменено. Запрещённые методы, плохой выход, отсутствующие люди и резерв магии сохраняют силу. Пересмотр можно отключить. В отчёте не гарантируется глобальный оптимум.",
table(["Срок от исходного","Проб","Готово","Поздно","Спас пересмотр"],entries(batch.deadline).map(([n,x])=>[n+" %",x.total,x.ready,x.missed,x.saved||0])),
"### Почему не хватает места",
"Зерно 1847, пересмотр для этого сравнения выключен. Проверяются независимо масса и упаковка. Последние две строки показывают специально повторённый профиль десяти орков. Условное место, высвобождаемое в работе, не меняет объём тюков.",
table(["Кого взяли","Приоритет","Ответ","Груз, г","Несут, г","Объём, мл","Вместимость, мл","Излишек, г","с","Прик.","Цепочка"],strain.map(([name,policy,status,...other])=>[name,policyNames[policy],statuses[status],...other])))
put("## Нужны ли конкретные классы",
"Слева случаи без человека, выбравшего направление основным, и отдельно без первой ступени выучки ни у кого. Прочерк означает отсутствие такого состава. Это наблюдение по "+batch.base.count+" пробам. Справа контроль на 8 других шестёрках, 5 зёрнах и 16 шаблонах при штатной глубине. Берём выполнимый план с выучкой, удаляем её у всех, сохраняя биографию, остальные навыки, физику, роли и вещи. При потере школы закрываются соответствующие плетения. Такой контроль намеренно искусственный. Столбцы справа считают исходные планы, потерянные при удалении, изменённые планы и случаи, где у исходного варианта было меньше приказов.",
table(["Дело","Готово без главного","Готово без выучки","База","Потеряно","Решение изменилось","Приказы ниже","Задачи без замены в контроле"],keys(tracks).map(k=>{
 const ratio=x=>x?x.ready+" / "+x.count:"—"
 const v=absence.results[k]
 return [k+" · "+tracks[k][0],ratio(batch.noCareer[k]),ratio(batch.noTraining[k]),v.used,v.help,v.route,v.manual,strIds(v.cannot)]
})),
"В контроле шестерых хотя бы одна исходная группа справилась с "+absence.feasible.length+" из 16 задач. Общий перегруз в вывод о заменяемости не входит. Отдельно проверены ограничения инструмента, напарника, поддержки глубины и места. Сам статус капитана в контроле сохраняется даже без выучки K.",
"### Сочетания",
"Двенадцать шестёрок со стажем 15 лет и 5 годами вместе. В каждой ячейке одно задание на штатной глубине, одно из 6 зёрен и одна из шести целей. Готовность важнее любой экономии. За совпавшее лучшее значение получают отметку все разделившие место. В последнем столбце считаются ячейки, где нет другой выполнимой группы, которая справляется по всем девяти мерам как минимум так же хорошо и хотя бы по одной лучше. Меры — время, риск, приказы, сила, камни, расходники, оставленный груз, образцы и сорт.",
table(["Отряд","Основные дела","Готово","Быстрее всех","Меньший риск","Меньше приказов","На границе Парето"],entries(combos.stats).map(([name,v])=>[name,v.label,v.sum.ready,v.fast,v.safe,v.easy,v.pareto])),
"Из "+combos.cells+" ячеек выполнимы "+combos.workable+". В "+combos.alternatives+" существовало несколько несравнимых по цене решений либо равные планы. Пересечение лидеров всех выполнимых ячеек пусто отдельно по времени, риску и приказам. Это проверка указанных групп, а не доказательство отсутствия лучшего состава в игре.",
"Чаще всего на следующей работе указывались связи "+best(batch.usedPairs,6)+". Один и тот же приём может оставить несколько разных следствий. Здесь считаются потреблённые следствия. `basic` обозначает обычную работу.",
"### Обязательность отдельных приёмов",
"На каждом исходном плане срабатывавший метод отключён сразу для всех, затем план проверен заново. Если метода нет в выбранной цепочке и пересмотр не применяется, его запрет не влияет на её построение. Для пересмотренных планов проверяются выбранные действия, а не отвергнутые при поиске. Общего обязательного приёма нет. При выключенных всех методах уцелели "+batch.noArts.ready+" планов. Нельзя из этого вывести, что цена или удобство прежние.",
table(["Ветвь","Выбрано разных из ветви","Парных отключений","Только с приёмом","Только без него","Меньше приказов","Меньше риска"],keys(byBranch).map(k=>{
 const values=byBranch[k].map(a=>batch.ability[a.code])
 return [people[k]?.name||tracks[k][0],values.filter(v=>v.used).length+" / "+values.length,...["used","help","hurt","manual","risk"].map(key=>sum(values,r=>r[key]))]
})),
"Редакция без согласования срока и ноши могла выбрать быстрый вынос и застрять на весе. После пересмотра в текущей матрице больше готовых планов от отключения дали "+(classLoss.length?classLoss.map(([k,v])=>k+" ("+v.hurt+")").join(", "):"0 приёмов")+". Это проверка конкретных входов.",
"## Редкие решения",
"Без указания исполнителя или метода в основной серии применялись "+ordinary.length+" приёмов из 112. Для второй серии — "+extension.n+" испытаний, 7 мест, стаж 23 года, 6 зёрен, 9 вариантов набора и шесть целей. В части вариантов есть новичок, иной родной лабиринт, насыщенный гном или нет связи. На двух сериях вместе осталось без применения "+rare.length+" — "+strIds(rare)+". Проверено потребление всех "+keys(extension.marks).length+" видов отложенных следствий, всего "+extension.acts+".",
"Отдельно проверены семь учебных составов в архиве. Назначение исполнителя свободное, ветвь не заблокирована, метод не навязывается. Эти пробы отобраны специально. Оценивать их по доле массовых составов нельзя.",
table(["Состав","Проба","Цель","Выбрано","с","Риск","Прик.","Как повторить"],schools),
"В проверке с назначенным исполнителем до правок расчёт ни разу не выбрал "+strIds(early.map(v=>v.code))+". Изменены граница сорта, учёт разных будущих действий и приоритет обучения. В текущей проверке для каждого метода удалось найти осмысленное применение. В "+fewer.length+" случаях из 112 удалось также уменьшить число ручных назначений на том же шаге по сравнению с обычной работой. В основной серии число отдельных методов, которые хотя бы раз уменьшили число приказов за всю выполнимую последовательность относительно их запрета, составило "+active.length+". Это два различных сравнения.")
publish("RESULTS.md",report.join("\n\n"))

const book=[
 "# Умения и перки · 04.2",
 "Все карточки исполняются одним расчётом с интерактивной книгой. Ветви и приёмы — проектные решения. Класс не назначает поручение. Перки народа используют собственное тело, но требуют практики. Порядок цен и эффектов описан в [модели](MODEL.md). Смежный приём — предложение для сочетания или сравнения, он не выдаётся автоматически.",
 "В первой таблице каждой ветви указаны применение, получение, условия и развилка. Во второй — базовая цена, действие и контроль. На шаге подготовленного ученика указана разность с обычной работой того же человека в секундах, риске, ручных приказах. Отрицательная разность означает экономию. Разница не учитывает будущие следствия. Контроль выбран с явно назначенным приёмом, отдельно для каждого проверен отказ при снятии предмета или навыка. «Выбор» показывает хотя бы одну цель, при которой расчёт сам выбрал метод для назначенного исполнителя на одной из четырёх проб. «Частота» — число планов, где метод встречался, среди 8 064 основных. «Потеря» — сколько планов перестало укладываться после запрета. «Ручные» — сколько раз запрет увеличил ручные приказы при обоих выполнимых исходах.",
 "Обозначения направлений используются в [сводках](RESULTS.md). Веса, сроки, индексы и отведённые места пробные. Школа открывает изученные плетения на занятии. Протокол защиты глубины — отдельный урок Велиса со второй ступени. Все действия нуждаются в свободном внимании. Переноска всегда требует ещё одного носильщика и проверенного выхода. Любой искатель с резцом может добывать."
]
for(const [branch,list] of entries(byBranch)){
 const name=people[branch]?.name||tracks[branch][0]
 book.push("## "+branch+" · "+name,people[branch]?.plan||tracks[branch][1]+". "+tracks[branch][2]+".",
 table(["Код","Приём и работа","Как освоить","Условия","Что делает","Решение","В сочетании с"],list.map(a=>[a.code,a.name+" · "+fieldjobs[a.job][0],trainingLabel(a),needLabel(a),a.description,a.choice+"?",a.combo+" · "+indexArts[a.combo].name])),
 table(["Код","Цена","Эффект","Проба","Δ с / риск / приказы","Выбор","Частота","Потеря","Ручные"],list.map(a=>{
  const y=artsRows.find(v=>v.code===a.code),v=batch.ability[a.code]
  return [a.code,priceLabel(a),yieldLabel(a),cases[y.trial][0],y.delta?.join(" / ")||"—",policyNames[y.decision],v.used,v.help,v.manual]
 })))
}
publish("ABILITIES.md",book.join("\n\n"))
const trio=sampleTeam({ids:[0,7,3],years:1,history:0})
const kit=JSON.parse(readFileSync(join(src,"../kit.json"),"utf8"))
const v1=entries(kit.actions).map(([action,x])=>{
 const h=trio.roster[({G:0,R:1,V:2})[x.skill]??0]
 const facts=Object.fromEntries(["active",...x.requires].map(k=>[k,true]))
 const options={free:3,automatic:true,allowed:true,received:true}
 const positive=legacyDispatch(action,h,facts,options)
 const negative=legacyDispatch(action,h,{...facts,busy:true},options)
 assert.equal(positive.intent,x.intent,action);assert.equal(negative.reason,"busy")
 return {actor_id:h.id,action,facts,options,positive,when_busy:negative}
})
function compactCredit(rec){return rec.after_external_confirmation}
const starter=sessionFor(firstParty(),"scout")
const example={schema:"classes.samples.2",units:{time:"game_seconds",mass:"g",volume:"ml",energy:"trial_units",risk:"ordinal_hint",ranks:"experimental"},
 kit:{version:"classes.kit.v1",cards:v1},first:exchange(starter),
 dara:{description:"Срок и доклад в секундах от общего начала. Привязка Дары — заменяемое дополнительное условие. Подтверждение после ответа приходит отдельно.",
  input_and_proposal:vets.exchange,confirmed_if_rescued_at_23_years:compactCredit(vets),confirmed_if_rescued_at_11_years:compactCredit(young)},
 controls:{missing_return:receipt(runEvent(rescueParty(),{...eventInput("dara"),returnOK:false})),
  without_implement:receipt(runEvent(trio,eventInput("scout"),{tools:false}))}}
assert.equal(example.controls.missing_return.intent,"reconsider")
assert.equal(example.controls.without_implement.intent,"reconsider")
publish("examples.json",JSON.stringify(example,null,2))
console.log(check?"Проверено":"Записано",files.join(", "))
console.log("Составов",batch.teams,"испытаний",batch.base.count,"готовых",batch.base.ready,"в раннем варианте",batch.before.ready,"потеря от пересмотра",batch.changes.worse)
console.log("Изменения укладки",batch.allocation,"отключение помогло",classLoss.map(([k,x])=>k+" "+x.hurt))
console.log("Личные карточки",artsRows.length,"обычные планы",ordinary.length,"редкие",rare.join(", "),"сокращение приказов на одном шаге",fewer.length,"на всём плане",active.length)

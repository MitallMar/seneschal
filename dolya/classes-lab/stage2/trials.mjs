
import {fieldjobs,policyNames,tracks,lines} from "./world.mjs"
import {esc,kg,tag,hint,msg,high,head,btn,actions,fold,table,heroNames,num,tick} from "./parts.mjs"
import {indexArts,outputs,trainingLabel,priceLabel,yieldLabel} from "./arts.mjs"
import {activeEvent,simulate} from "./session.mjs"
import {outcomeNames,rescueTrials} from "./variants.mjs"
import {findWitness,compareMethod} from "./witnesses.mjs"
import {receipt} from "./field.mjs"
import {controls,reportHeader,comparison,jsonArea} from "./orders.mjs"

function stepView(z,i,simple=false){
 const a=indexArts[z.code]
 const reasons=z.why.join(" · ")
 const other=z.alternatives||[]
 const unavailable=[...new Set((z.refusals||[]).filter(v=>v.reason!=="Не освоено").map(v=>v.who+" · "+v.reason))]
 const choices=other.slice(0,10).map(p=>[esc(p.who),esc(p.verb),p.seconds,p.risk,p.orders,p.mana+p.aidMana])
 const cost=[z.mana?z.mana+" силы":"",z.aidMana?z.aidMana+" силы помощника":"",z.stone?z.stone+" крист.":"",z.supplies?z.supplies+" расход.":"",z.effort?z.effort+" усталости":""].filter(Boolean).join(" · ")
 return `<details class="step" data-fold="step.${i}">
 <summary><span class="index">${i+1}</span><span class="step-name"><b>${esc(fieldjobs[z.job][0])} · ${esc(z.verb)}</b><small>${esc(z.who)}${z.helper?" + "+esc(z.helper):""}</small></span><span class="step-cost">${num(z.seconds)} с<small>${z.orders} прик. · риск ${z.risk}</small></span></summary>
 <div class="inside">
 <div class="tags">${z.why.map(t=>tag(t)).join("")}</div>
 ${a?`<p>${esc(a.description)}.</p>`:hint("Обычная работа доступна и без специальной выучки при подходящих условиях.")}
 ${z.holding?hint( "Защиту держит · "+z.holding+(z.transfer?" → со следующей работы нить принимает "+z.transfer:"")):""}
 ${cost?hint("Потрачено · "+cost):""}
 ${z.units?hint("Взято образцов · "+z.units+". Сорт "+z.quality+"."):""}
 ${z.save?hint("Освобождено под ношу · "+kg(z.save)):""}
 ${z.used.length?hint("Получено от предыдущего исполнителя · "+z.used.map(([k,code])=>outputs[k][0]+" от «"+indexArts[code].name+"»").join(", ")):""}
 ${z.insight.length?hint("На следующую подходящую работу · "+z.insight.map(k=>outputs[k][2]).join(", ")):""}
 ${choices.length?high("Доступные замены · первые "+choices.length)+table(["Кто","Как","с","Риск","Прик.","Сила"],choices):""}
 ${unavailable.length?hint("Ограничения · "+unavailable.slice(0,5).join(". ")):""}
 ${simple?"":actions(a?btn("lookup","Карточка приёма","scroll","link",a.code):"",btn("assign","Поручить другому","compare","link",z.job))}
 </div></details>`
}
function peopleCosts(s,r){
 const names=heroNames(s.team)
 const members=r.people.map(p=>[esc(p.name),esc(lines[p.position]),p.held,p.spent+" / "+(p.power+p.spent),p.fatigue,p.body.pressure,p.body.longing])
 return fold("Занятость и состояние",table(["Кто","Место","Держит, шагов","Сила","Устал.","Фон","Тяга"],members)+hint("Фон и тяга — отдельные признаки для проверки глубины у №05. Здесь они не определяют диагноз или исход экспедиции.")+actions(btn("page","Поменять места","group","link","roster")),"states")
}
function confirmView(s,u,e,r){
 if(s.team.events.includes(e.id))return msg("Работа по этому событию уже зачтена. Копии, загрузка и повторный расчёт опыта не дают.","success")
 if(s.team.phase!=="captain")return msg("До завершения службы доступна только проба. Поручения капитана находятся во вкладке отряда.")
 if(r.status!=="ready")return msg("Пересмотрите план до подтверждения. Проба не меняет биографию и не списывает запас.","warn")
 const hasPatient=r.steps.some(z=>z.job==="carry")
 const best={}
 for(const x of r.exp){
  const k=x.hero+"|"+x.skill
  if(!best[k]||best[k].points<x.points)best[k]=x
 }
 const entries=Object.values(best).filter(x=>!["V","T"].includes(x.skill)||s.team.roster.find(h=>h.id===x.hero).coached.includes(x.skill))
 return fold("Подтверждение и опыт",msg("В самой игре завершение приходит извне. Здесь можно явно подтвердить исход для этой копии истории.")+
 hint("За разные работы одного дела засчитывается лучшая проба. Верхняя граница зависит от выучки. Каждый приём остаётся намерением до подтверждения.")+
 table(["Кому","Выучка","До, ед."],entries.map(x=>[esc(s.team.roster.find(h=>h.id===x.hero)?.name),esc(tracks[x.skill][0]),x.points]))+
 tick("Работа подтверждена","u.confirmed",u.confirmed,"Записывает опыт, остаток силы и состояние гнома.")+
 (hasPatient?tick("Людей удалось спасти","u.rescued",u.rescued,"У капитана отдельный разбор спасения. При найме можно ссылаться на него."):"")+
 tick("Условие договора исполнено","u.paid",u.paid)+actions(btn("settle","Зачесть один раз","check","primary","",!u.confirmed)),"settle")
}
export function trialView(s,u){
 const e=activeEvent(s),r=simulate(s)
 return `<div class="titlebar">${head("Испытания","Расчёт обновляется сразу. Состав и биография меняются только по вашему решению.")}
 ${actions(btn("pinTrial",u.baseline?"Записать как А":"Запомнить для сравнения","pin","primary"),btn("page","К отряду","group","light","roster"))}</div>
 <div class="split trials"><aside>${controls(s,u,e)}</aside><div class="stack" id="results">
 ${reportHeader(e,r)}
 ${comparison(s,u,r)}
 <article class="card">${head("Кто берётся за работу","Раскройте строку для сравнения вариантов. Время подготовки и перехода вне работ · "+r.overhead_s+" с.")}
 <div class="steps">${r.steps.map((z,i)=>stepView(z,i)).join("")}</div>
 ${peopleCosts(s,r)}
 ${fold("Намерения для других систем",hint("Работа не открывает скрытые сведения и не решает бой. Проверка условий класса и факта исполнения остаётся у получателя.")+
 jsonArea("Результат classes.outcome.2","outcome",receipt(r),9)+actions(btn("exportReceipt","Скачать вход и выход","down","light"),btn("copy","Копировать ответ","copy","link","outcome")),"receipt")}
 ${confirmView(s,u,e,r)}
 </article></div></div>`
}
export function previewArt(code){
 const art=indexArts[code],w=findWitness(art,true),free=compareMethod(art)
 const {hit:z,basic:a}=w
 return `<div class="stack">${head(art.name,trainingLabel(art),"","Учебная проба · "+w.event.title)}
 ${msg("Создана отдельная команда с подготовленным учеником. В этом примере приём задан явно. Ваша партия остаётся без изменений.")}
 <div><p>${esc(art.description)}.</p>${hint("Цена · "+priceLabel(art))}${hint("Эффект · "+yieldLabel(art))}</div>
 ${table(["Решение","Время, с","Риск","Прик.","Сила","Сорт"],[a,z].filter(Boolean).map(v=>[esc(v.verb),v.seconds,v.risk,v.orders,v.mana+v.aidMana,v.quality]))}
 ${free.picked?hint("При отдельной проверке расчёт сам выбирал этот приём при назначенном исполнителе и цели «"+policyNames[free.decision]+"». Преимущество в одной из проб · "+free.reason+"."):""}
 ${stepView(z,w.result.steps.indexOf(z),true)}${btn("dismiss","К справочнику","back","light")}
 </div>`
}
export function daraView(s,u){
 const variants=rescueTrials(s.seed)
 return `<div class="stack">
 ${head("Кого послать за Дарой","Пять мест. Остаются Радан и Мирен. Выбираем троих и проверяем отдельно знание почерка.")}
 ${msg("Условия из шаблона, текущее зерно и приоритет «"+policyNames[s.config.policy]+"». Выбор заменит учебный отряд. Запись А сохранится.")}
 <div class="candidates">${u.daraRows.map((row,i)=>`<div class="pickrow dara-row"><div><b>${esc(variants[i].name)}</b>
 <small>${esc(row.members)} · ${esc(row.method)}</small>
 <small>${esc(outcomeNames[row.status])} · ${row.seconds} с · риск ${row.risk} · ${row.orders} прик. · ${row.mana} силы</small></div>
 ${btn("rescuers","Выбрать","next","light small",i)}</div>`).join("")}</div>
 </div>`
}

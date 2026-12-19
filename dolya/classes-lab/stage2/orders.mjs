import {fieldjobs,policyNames,tracks,lines,assignments,gear,marks,modes,people} from "./world.mjs"
import {esc,kg,tag,hint,msg,high,head,btn,actions,select,tick,fields,field,numeric,fold,fact,table,heroNames,num,period,sign} from "./parts.mjs"
import {cases} from "./cases.mjs"
import {arts} from "./arts.mjs"
import {knownArt} from "./heroes.mjs"
import {activeEvent,simulate,openSession} from "./session.mjs"
import {metrics,outcomeNames} from "./variants.mjs"

const protectNames={auto:"Маг, затем оберег",mage:"Только поддержание",relic:"Только ручная вещь",none:"Без исходной защиты"}
export const jsonArea=(name,id,data,n=10)=>field(name,`<textarea rows="${n}" id="${id}" spellcheck="false" ${id==="outcome"?"readonly":""}>${esc(JSON.stringify(data,null,2))}</textarea>`)
export function controls(s,u,e){
 const c=s.config,t=s.team,custom=!!s.custom,member=heroNames(t),names={"":"Выберет старший",...member}
 const available=[...new Set(e.steps.map(z=>z.job))]
 const jobs={"":"Любая работа",...Object.fromEntries(available.map(k=>[k,fieldjobs[k][0]]))}
 const canForce=arts.filter(a=>available.includes(a.job)&&(!c.against||c.against===a.job)&&
  t.roster.some(h=>(!c.prioritize||c.prioritize===h.id)&&knownArt(h,a)))
 const forces={"":"Выбрать по обстановке",...Object.fromEntries(canForce.map(a=>[a.code,a.name]))}
 const readyRequest=e.message?fold("Вход от посыльного",jsonArea("Заменяемый доклад","request",s.request,12)+actions(btn("request","Применить доклад","check","light"),btn("requestReset","Вернуть исходный","","link")),"courier"):""
 const style=`<div class="stack tight">
 ${fields(numeric("Расходники","c.pack",c.pack,0,50),numeric("Кристаллы","c.crystals",c.crystals,0,50),numeric("Резерв мага","c.reserve",c.reserve,0,50),numeric("Часов на глубине","p.hours",e.prior_s/3600,0,1000))}
 ${tick("Разрешить смену оберега","c.fallback",c.fallback,"Новый камень и 35 с на пробуждение.")}
 ${tick("Дополнять плетение кристаллом","c.boost",c.boost,"Обученному магу нужен кристалл в снаряжении. Запас расходуется из общего мешка.")}
 ${tick("Резцы исправны","c.tools",c.tools)}
 ${tick("Пересмотреть невыполнимый план","c.replan",c.replan,"При перегрузе или опоздании подобрать замену, показав цену изменения.")}
 ${tick("Разрешить оставить часть груза","c.allowDrop",c.allowDrop,"Только по приёму «Своих выносят».")}
 ${tick("Есть связь","c.signal",c.signal)}
 ${tick("Разрешена работа по условию","c.standing",c.standing)}
 ${tick("Выполнять отработанные связки","c.formation",c.formation)}
 ${high("Только по прямому приказу")}
 <div class="checks">${available.map(k=>tick(fieldjobs[k][0],"manual."+k,c.manual.includes(k))).join("")}</div></div>`
 const local=fields(numeric("Груз, г","p.load",e.load,0,1e9),numeric("Объём, мл","p.size",e.size,0,1e9),
 numeric("Образцов в жиле","p.stock",e.stock,0,1e9))+
 tick("Возможен вынос по обратному пути","p.returnOK",e.returnOK)+tick("Есть опора для разбора","p.rockOK",e.rockOK)+
 tick("Получен сигнал","p.channel",e.channel)+tick("У пациента осталось достаточно силы","p.patientReserve",e.patientReserve)+
 tick("Нужна защита от глубины","p.wardNeeded",e.wardNeeded??e.level>=6)+
 tick("Нужно непрерывное поддержание магом","p.liveWard",!!e.liveWard,"Дополнительное условие участка. Ручная вещь не справится без мага. Поручение можно передать сменщику.")+
 (e.message?tick("Передана запись с сокращениями Дары","p.daraMarks",e.daraMarks):"")
 return `<article class="card controls">
 <div class="row-between">${high("Условия","map")}${btn("resetTrial","Сбросить","undo","link")}</div>
 ${select("Испытание","s.kind",cases,s.kind)}
 ${fields(numeric("Зерно","s.seed",s.seed,0,99999999),e.message||["shift","caravan"].includes(s.kind)||custom?
 field("Ярус",`<div class="locked">${e.level||"Поверхность"}</div>`):numeric("Ярус","s.level",s.level,0,15))}
 ${fields(numeric("Срок, %","c.deadline",c.deadline,10,250),field("Игровое время",`<div class="locked">${num(Math.round(e.seconds*c.deadline/100))} с</div>`))}
 ${select("Приоритет","c.policy",policyNames,c.policy)}
 ${select("Защита на глубине","c.protection",protectNames,c.protection)}
 ${select(e.casualty==="member"?"Кто ранен":"Кто выбывает","c.lost",{"":e.casualty==="member"?"Последний на выходе":e.missing?"Лучший по выучке":"Все в строю",...member},c.lost)}
 ${fold("Дать особое поручение",select("Назначить","c.prioritize",names,c.prioritize)+select("Работа","c.against",jobs,c.against)+
 select("Применить, если можно","c.force",forces,c.force)+hint("Прямое назначение важнее общего приоритета. Занятого или неподготовленного заменят.")+btn("cancelOrder","Отменить назначение","","link"),"assignment",!!(c.force||c.prioritize))}
 ${fold("Запасы и распоряжения",style,"orders")}
 ${fold("Обстановка и груз",local,"local")}
 ${readyRequest}
 ${fold("Своя серия работ",hint("Меняйте время, признаки и список поручений. В своей серии содержимое работ фиксировано до следующего редактирования.")+
 jsonArea("Условия JSON","custom",e,11)+actions(btn("custom","Применить","check","light"),btn("clearCustom","Из шаблона","","link")),"custom")}
 ${e.message?btn("daraOptions","Сравнить пятёрки","group","light grow"):""}
 ${btn("run","Рассчитать повторно","next","primary grow")}
 </article>`
}
const resultTag=r=>tag(outcomeNames[r.status],r.status==="ready"?"green":"amber")
export function changedSetup(a,b){
 const changes=[]
 function note(label,v1,v2){
  if(v1!==v2)changes.push(label+" · "+v1+" → "+v2)
 }
 const show=x=>x===true?"да":x===false?"нет":x===""?"—":x
 note("Год",a.team.year,b.team.year)
 note("Подготовка",modes[a.team.mode],modes[b.team.mode])
 note("Приоритет",policyNames[a.config.policy],policyNames[b.config.policy])
 note("Оберег",protectNames[a.config.protection],protectNames[b.config.protection])
 const manual=s=>show(s.config.manual.map(job=>fieldjobs[job][0]).sort().join(", "))
 note("Только вручную",manual(a),manual(b))
 const person=(s,id)=>s.team.roster.find(h=>h.id===id)?.name||"—"
 note("Старший",person(a,a.team.leader),person(b,b.team.leader))
 note("Выбыл",person(a,a.config.lost),person(b,b.config.lost))
 note("Поручение",person(a,a.config.prioritize),person(b,b.config.prioritize))
 for(const [k,name] of Object.entries({pack:"Припасы",crystals:"Камни",reserve:"Резерв",deadline:"Срок, %",signal:"Связь",standing:"По условию",tools:"Инструмент",formation:"Слаженность",boost:"Подпитка",allowDrop:"Оставлять груз",replan:"Пересмотр",fallback:"Заменять оберег",against:"Работа",force:"Метод"}))
  note(name,show(a.config[k]),show(b.config[k]))
 for(let i=0;i<Math.max(a.team.roster.length,b.team.roster.length);i++){
  const h=a.team.roster[i],p=b.team.roster[i]
  if(!h||!p||h.name!==p.name||h.folk!==p.folk){
   const label=x=>x?x.name+" ("+people[x.folk].name+")":"—"
   note("Место "+(i+1),label(h),label(p));continue
  }
  note(h.name+" · место",lines[h.line],lines[p.line])
  note(h.name+" · поручение",assignments[h.duty],assignments[p.duty])
  if(p.folk==="dwarf")note(h.name+" · сухость",show(h.dry),show(p.dry))
  if(p.folk==="issar")note(h.name+" · свой лабиринт",show(h.native),show(p.native))
  note(h.name+" · почерк Дары",show(h.oldFriend),show(p.oldFriend))
  note(h.name+" · метка",marks[h.mark][0],marks[p.mark][0])
  note(h.name+" · сила",h.stock,p.stock)
  note(h.name+" · поддержание",show(h.allowWard),show(p.allowWard))
  note(h.name+" · особый приём",show(h.pin),show(p.pin))
  note(h.name+" · отключены",show(h.blocked.join(", ")),show(p.blocked.join(", ")))
  if(JSON.stringify(h.xp)!==JSON.stringify(p.xp))changes.push(h.name+" · разная выучка")
  const diff=(x,y)=>x.equipment.filter(k=>!y.equipment.includes(k)).map(k=>gear[k][0]).join(", ")||"—"
  note(h.name+" · вещи",diff(h,p),diff(p,h))
 }
 if(JSON.stringify(a.team.links)!==JSON.stringify(b.team.links))changes.push("Разная история связей")
 const x=activeEvent(a),y=activeEvent(b)
 note("Нужна защита",show(x.wardNeeded??x.level>=6),show(y.wardNeeded??y.level>=6))
 note("Нужен маг",show(!!x.liveWard),show(!!y.liveWard))
 note("Лимит, с",x.seconds,y.seconds)
 if(JSON.stringify(x.flags)!==JSON.stringify(y.flags))changes.push("Разные наблюдаемые условия")
 if(JSON.stringify(x.steps)!==JSON.stringify(y.steps))changes.push("Отличаются работы или их исходная цена")
 for(const [k,label] of Object.entries({title:"Задание",level:"Ярус",seed:"Зерно",load:"Груз, г",size:"Объём, мл",prior_s:"На глубине, с",stock:"Остаток",channel:"Сигнал",patientReserve:"Запас пациента",returnOK:"Путь с ношей",rockOK:"Опора",daraMarks:"Почерк получен"}))note(label,show(x[k]),show(y[k]))
 return changes
}
export function comparison(s,u,r){
 if(!u.baseline)return ""
 const alt=openSession(u.baseline),a=simulate(alt,false),e=activeEvent(s),other=activeEvent(alt)
 const warnings=[]
 if(e.id!==other.id||e.level!==other.level||e.seed!==other.seed||JSON.stringify(e.steps)!==JSON.stringify(other.steps))warnings.push("Разные события, ярусы или длительности работ.")
 if(r.deadline_s!==a.deadline_s)warnings.push("Срок изменён.")
 const byRole=x=>x.team.roster.map(h=>h.name+" ("+tracks[h.focus][0]+")").join(", ")
 const changes=changedSetup(alt,s)
 const rows=Object.entries(metrics).map(([k,[name,w]])=>{
  const delta=r[k]-a[k],cls=delta===0?"muted":delta*w>0?"ok":"attention"
  return [name,num(a[k]),num(r[k]),`<span class="${cls}">${delta?sign(delta):"—"}</span>`]
 })
 const diff=[]
 r.steps.forEach((v,i)=>{
  const was=a.steps[i]
  if(was&&v.job===was.job&&(was.who!==v.who||was.code!==v.code||was.helper!==v.helper))
   diff.push([esc(fieldjobs[v.job][0]),esc(was.who+" · "+was.verb),esc(v.who+" · "+v.verb)])
 })
 return `<article class="card comparison">${head("До и после","Слева зафиксированная проба, справа текущий план.",btn("unpinTrial","Убрать","close","link"))}
 ${warnings.length?msg(warnings.join(" "),"warn"):""}
 <div class="compare-titles"><div>${high("А · "+alt.title)}${resultTag(a)}${hint(byRole(alt))}</div><div>${high("Б · "+s.title)}${resultTag(r)}${hint(byRole(s))}</div></div>
 ${changes.length?msg(changes.slice(0,4).join(". "))+(changes.length>4?fold("Остальные изменения",hint(changes.slice(4).join(". ")),"moreChanges"):""):""}
 ${table(["Мера","А","Б","Изменение"],rows)}
 ${diff.length?fold("Что поменялось в работе",table(["Работа","А","Б"],diff),"compareSteps",true):hint("На совпавших шагах исполнители и приёмы те же.")}
 ${actions(btn("swapTrial","Поменять местами","compare","light"),btn("pinTrial","Перезаписать А","pin","plain"))}
 </article>`
}
export function reportHeader(e,r){
 const m=e.message
 return `<article class="card result">
 <div class="row-between">${high((e.level?"Ярус "+e.level:"Поверхность")+" · "+r.people.length+" на работе","lamp")}${resultTag(r)}</div>
 <h2>${esc(e.title)}</h2>${hint(e.brief)}
 ${m?`<div class="letter"><div>${high("Гонец · "+m.source+" / "+m.at)}<blockquote>«${esc(m.text)}»</blockquote></div>
 ${hint("Последнее место · "+m.last+". Сведениям "+period(m.age)+". Опоздание к сроку "+period(m.late)+".")}
 <small>Расположение и состояние людей неизвестны. Проба оценивает только поручения после доставки.</small></div>`:""}
 <div class="metrics">${fact(num(r.seconds)+" с","Работы и подготовка")}${fact(sign(r.margin)+" с","До срока",r.margin<0?"bad":"")}${fact(r.orders,"Ручных приказов")}${fact(r.risk,"Риск, усл. ед.")}${fact(r.mana+" / "+r.initialPower,"Потрачено силы")}${fact(r.stone,"Кристаллов ушло")}</div>
 <div class="tags">${tag("Груз "+kg(r.load_g)+" из "+kg(r.capacity_g))}${r.patient_g?tag("Ноша "+kg(r.patient_g)):""}
 ${tag("Припасы "+r.remaining)}${r.units?tag("Образцов "+r.units+" · сорт "+r.quality,"green"):""}
 ${r.left_g?tag("Оставить "+kg(r.left_g),"amber"):""}${r.overflow_g?tag("Перегруз "+kg(r.overflow_g),"amber"):""}
 ${r.protected+r.unprotected?tag("Без защиты "+r.unprotected+" из "+(r.protected+r.unprotected),r.unprotected?"amber":"green"):""}</div>
 ${r.errors.map(x=>msg(x,"warn")).join("")}
 ${r.absent.map(p=>hint(p.name+" · "+p.why)).join("")}
 ${r.notes.length||r.extras.length?`<ul class="notes">${[...r.notes,...r.extras].map(x=>"<li>"+esc(x)+"</li>").join("")}</ul>`:""}
 ${hint("Риск показывает трудность плана в условных единицах. Это не вероятность ранения. Срок охватывает только проверяемые работы.")}
 </article>`
}

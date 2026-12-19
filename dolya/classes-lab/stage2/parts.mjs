import {ico,portrait} from "./visual.mjs"
import {attrs,tracks,people,gear,lines,assignments,ranks,limits,marks,modes,fieldjobs,notation,schools} from "./world.mjs"
import {trainingLabel,needLabel,priceLabel,yieldLabel,indexArts} from "./arts.mjs"
import {canStudy,grade,usableRank,rankTop,ageOf,preparation,knownArt,physical,capacity,hasMagic} from "./heroes.mjs"
import {selectedHero} from "./session.mjs"

export const esc=x=>String(x??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;")
export const num=n=>notation(n)
export const kg=n=>(n/1000).toLocaleString("ru-RU",{maximumFractionDigits:2})+" кг"
export const sign=n=>(n>0?"+":"")+num(n)
export const period=n=>n>=3600?Math.floor(n/3600)+" ч"+(n%3600?" "+period(n%3600):""):Math.floor(n/60)+" мин "+String(n%60).padStart(2,"0")+" с"
export const years=x=>x+" "+(x%10===1&&x%100!==11?"год":x%10>1&&x%10<5&&(x%100<10||x%100>=20)?"года":"лет")
export const txt=(dict,k)=>Array.isArray(dict[k])?dict[k][0]:dict[k]
export const choices=(dict,filter=()=>true)=>Object.fromEntries(Object.keys(dict).filter(filter).map(k=>[k,txt(dict,k)]))
export const heroNames=team=>Object.fromEntries(team.roster.map((h,i)=>[h.id,(i+1)+" · "+h.name]))
export const tag=(label,cls="")=>`<span class="tag ${cls}">${esc(label)}</span>`
export const pill=(label,k)=>`<span class="stamp">${k?ico(k,15):""}${esc(label)}</span>`
export const hint=(x,cls="")=>`<p class="hint ${cls}">${esc(x)}</p>`
export const msg=(x,cls="")=>`<div class="notice ${cls}">${ico(cls==="warn"?"alert":"lamp",18)}<span>${esc(x)}</span></div>`
export const high=(t,k="")=>`<div class="eyebrow">${k?ico(k,16):""}${esc(t)}</div>`
export const head=(t,sub="",extra="",k="")=>`<div class="heading"><div>${k?high(k):""}<h2>${esc(t)}</h2>${sub?hint(sub):""}</div>${extra}</div>`
export const btn=(act,label,icon="",cls="",val="",disabled=false,tip="")=>`<button type="button" class="btn ${cls}" data-act="${esc(act)}" data-val="${esc(val)}"${disabled?" disabled":""}${tip?` title="${esc(tip)}" aria-label="${esc(tip)}"`:""}>${icon?ico(icon):""}${label?`<span>${esc(label)}</span>`:""}</button>`
export const actions=(...a)=>`<div class="actions">${a.join("")}</div>`
export const field=(title,input,extra="",cls="")=>`<label class="field ${cls}"><span>${esc(title)}</span>${input}${extra?`<small>${esc(extra)}</small>`:""}</label>`
export const select=(title,key,dict,current,extra="",cls="",disabled=false)=>field(title,
 `<select data-key="${esc(key)}"${disabled?" disabled":""}>${Object.keys(dict).map(k=>`<option value="${esc(k)}"${String(current)===k?" selected":""}>${esc(txt(dict,k))}</option>`).join("")}</select>`,extra,cls)
export const input=(title,key,value,extra="",limit=42,cls="")=>field(title,`<input type="text" data-key="${esc(key)}" value="${esc(value)}" maxlength="${limit}" autocomplete="off">`,extra,cls)
export const numeric=(title,key,value,min,max,extra="",cls="")=>field(title,`<input type="number" inputmode="numeric" min="${min}" max="${max}" data-key="${esc(key)}" value="${esc(value)}">`,extra,cls)
export const tick=(title,key,v,extra="",disabled=false)=>`<label class="tick"><input type="checkbox" data-key="${esc(key)}" ${v?"checked":""} ${disabled?"disabled":""}><span>${esc(title)}${extra?`<small>${esc(extra)}</small>`:""}</span></label>`
export const fields=(...a)=>`<div class="fields">${a.join("")}</div>`
export const fold=(title,body,id="",open=false,sub="")=>`<details ${id?`data-fold="${esc(id)}"`:""} ${open?"open":""}><summary><span>${esc(title)}${sub?hint(sub):""}</span></summary><div class="inside">${body}</div></details>`
export const fact=(value,label,cls="")=>`<div class="fact ${cls}"><strong>${esc(value)}</strong><small>${esc(label)}</small></div>`
export const facts=(...a)=>`<div class="facts">${a.join("")}</div>`
export const table=(cols,rows,cls="")=>`<div class="table-wrap ${cls}"><table><thead><tr>${cols.map(c=>`<th>${esc(c)}</th>`).join("")}</tr></thead><tbody>${rows.map(row=>`<tr>${row.map(v=>`<td>${v}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`
export const rosterPicker=s=>select("Искатель","s.selected",heroNames(s.team),s.selected)
export const badges=(h,team)=>[team.leader===h.id?tag(team.phase==="captain"?"Капитан":"Герой","amber"):"",h.duty==="deputy"?tag("Заместитель","blue"):"",h.folk==="tull"?tag("Поверхность"):"",h.mark!=="none"?tag(marks[h.mark][0]):"",hasMagic(h)?tag("Сила "+h.stock+" / "+capacity(h,team.year),"blue"):""].join("")
export const leading=h=>Object.keys(h.xp).sort((a,b)=>h.xp[b]-h.xp[a])
export function skillTable(h,year,limit=13){
 return `<div class="bars">${leading(h).slice(0,limit).map(k=>{
  const rank=grade(h,k),now=usableRank(h,k,year),stop=limits[rank+1],pct=stop?Math.round(100*(h.xp[k]-limits[rank])/(stop-limits[rank])):100
  return `<div class="skill"><div><b>${esc(tracks[k][0])}</b><span>${esc(ranks[rank])} · ${rank}</span></div>
  <div class="progress"><i style="width:${pct}%"></i></div><small>${h.xp[k]}${stop?" из "+stop+" до следующей ступени":" · выучка полная"}${now<rank?" · сноровка "+now:""}</small></div>`
 }).join("")}</div>`
}
export function measures(h,year){
 const a=physical(h,year)
 return `<div class="measures">${Object.keys(attrs).map(k=>fact(a[k],attrs[k],a[k]!==h.stats[k]?"changed":"")).join("")}</div>`
}
export function intro(h,team,large=false){
 return `<div class="identity ${large?"large":""}">${portrait(h)}<div><div class="tags">${badges(h,team)}</div><h2>${esc(h.name)}</h2>${hint(people[h.folk].name+" · "+years(ageOf(h,team.year))+" · "+tracks[h.career][0])}</div></div>`
}
export function duties(h){
 return fields(select("Поручение","h.duty",assignments,h.duty),select("Место","h.line",lines,h.line))
}
export function infoCard(a,h,team,options={}){
 const learned=knownArt(h,a),why=preparation(h,a,team.year,team.mode),paired=indexArts[a.combo]
 const enabled=!h.blocked.includes(a.code)
 const pairName=paired.name
 const locked=a.born&&h.folk!==a.branch?"Другой народ":
  !a.born&&!canStudy(h,a.branch)||a.req.includes("magic")&&!h.talent?"Недоступна школа":
  a.req.includes("spark")&&["orc","tull"].includes(h.folk)?"Нет искры":
  a.req.includes("marked")&&h.mark==="none"||a.req.includes("darkmark")&&h.mark!=="night"?"Не та метка":
  a.req.includes("field")&&h.folk==="tull"?"Только под землёй":""
 const teach=!learned&&!locked&&!a.born
 return `<article class="card ability" data-art="${a.code}">
 <div class="tags">${tag(fieldjobs[a.job][0])}${tag(learned?why||"Подготовлено":locked||"К изучению",!learned?"muted":why?"amber":"green")}</div>
 <h3>${esc(a.name)}</h3><p>${esc(a.description)}.</p>
 <dl><dt>Как освоить</dt><dd>${esc(trainingLabel(a))}</dd><dt>Что нужно</dt><dd>${esc(needLabel(a))}</dd><dt>Цена</dt><dd>${esc(priceLabel(a))}</dd>
 <dt>Что меняет</dt><dd>${esc(yieldLabel(a))}</dd><dt>Вместе с</dt><dd>${btn("lookup",pairName,"link","link",a.combo)}</dd></dl>
 <div class="quote">${esc(a.choice)}?</div>
 ${actions(btn("witness","Проверить","map","light small",a.code),teach?btn("studyArt","Выбрать курс","","plain small",a.code):"",learned?btn("block",enabled?"Отключить":"Разрешить","","plain small",a.code):"",
 learned&&a.rank>=3?btn("pin",h.pin===a.code?"Снять выбор":"Готовить","pin","plain small",a.code):"")}
 </article>`
}

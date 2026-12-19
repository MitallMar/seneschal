import {dararequest,policyNames,fieldjobs,clone,marks,schools,people,tracks} from "./world.mjs"
import {indexArts} from "./arts.mjs"
import {initialYear,loadTeam,saveTeam,checkHero,makeHero,canStudy,capacity,newTeam,switchMember,requireThat,idOK,grade,rehearse} from "./heroes.mjs"
import {sampleTeam,firstParty,recruit,cases,eventInput,parseDara,defaultRules} from "./cases.mjs"
import {runEvent,receipt} from "./field.mjs"
import {mapToKit} from "./bridge.mjs"

export const defaultTitle="Люди переправы"
export function sessionFor(team=firstParty(),kind="dara",title=defaultTitle){
 return {version:"classes.session.2",team,kind,title,selected:team.leader,
  config:{...defaultRules,manual:[],standing:team.standing,signal:team.signal},
  seed:team.seed,level:cases[kind][1],request:clone(dararequest),patch:{},custom:null}
}
export const selectedHero=s=>s.team.roster.find(h=>h.id===s.selected)||s.team.roster[0]
export function normaliseDraft(d,year){
 if(!Object.hasOwn(people,d.folk))d.folk="human"
 const p=people[d.folk]
 d.age=Math.min(d.folk==="elf"?460:85,Math.max(18,Math.round(Number(d.age)||p.age)))
 if(!p.mark||year-d.age<=3200)d.mark="none"
 if(!p.magic)d.talent=false
 for(const k of ["past","mentor","career"])if(!canStudy(d,d[k]))d[k]=k==="past"?"C":k==="mentor"?"H":"G"
 return d
}
export function changeCase(s,k){
 requireThat(Object.hasOwn(cases,k),"Неизвестная проба")
 s.kind=k
 s.level=k==="dara"?s.request.level:cases[k][1]
 s.patch={};s.custom=null
 Object.assign(s.config,{force:"",prioritize:"",against:"",manual:[],lost:""})
}
export function renewSession(s){
 const here=id=>s.team.roster.some(h=>h.id===id)
 if(!here(s.selected))s.selected=s.team.leader
 for(const k of ["prioritize","lost"])if(!here(s.config[k]))s.config[k]=""
 s.team.signal=s.config.signal;s.team.standing=s.config.standing
 return s
}
const allowedPatch={liveWard:"boolean",returnOK:"boolean",rockOK:"boolean",channel:"boolean",daraMarks:"boolean",patientReserve:"boolean",wardNeeded:"boolean",
 load:"number",size:"number",stock:"number",prior_s:"number"}
export function parsePatch(p){
 requireThat(p&&typeof p==="object"&&!Array.isArray(p),"Нужны условия пробы")
 for(const [k,v] of Object.entries(p))requireThat(Object.hasOwn(allowedPatch,k)&&typeof v===allowedPatch[k]&&
  (typeof v==="boolean"||Number.isSafeInteger(v)&&v>=0&&v<=1e9),"Неизвестное условие или величина")
 return clone(p)
}
export function editRequest(s,json){
 const request=JSON.parse(json)
 const m=parseDara(request)
 s.request=Object.fromEntries(Object.keys(dararequest).map(k=>[k,request[k]]))
 s.level=m.level
 s.custom=null
}
export function validateCustom(spec){
 requireThat(spec&&idOK(spec.id)&&typeof spec.title==="string"&&spec.title.trim()&&spec.title.length<=100,"Требуется имя и идентификатор пробы")
 requireThat(Array.isArray(spec.flags)&&spec.flags.every(idOK)&&spec.flags.length<=64&&Array.isArray(spec.steps)&&spec.steps.length>0&&spec.steps.length<=128,"Проверьте флаги и перечень работ")
 requireThat(spec.steps.every(t=>Object.hasOwn(fieldjobs,t.job)&&[t.risk,t.seconds].every(n=>Number.isSafeInteger(n)&&n>=0&&n<=1e6)&&t.seconds>0),"Для каждой работы нужны код, время и риск")
 requireThat(["none","member","outside"].includes(spec.casualty)&&["","V","P"].includes(spec.missing)&&typeof spec.long==="boolean","Неизвестные потери или длительность")
 requireThat([spec.level,spec.seconds].every(v=>Number.isSafeInteger(v)&&v>=0)&&spec.level<=15&&spec.seconds>0&&spec.seconds<1e8,"Проверьте время и ярус")
 const {id,title,seconds,level,casualty,missing,long}=spec
 const flags=[...new Set(spec.flags.filter(k=>!["field","home","deep"].includes(k))),level?"field":"home"]
 if(level>=6)flags.push("deep")
 const details=parsePatch(Object.fromEntries(Object.entries(spec).filter(([k])=>Object.hasOwn(allowedPatch,k))))
 return {id,title,level,seconds,long,flags,missing,casualty,...details,
  steps:spec.steps.map(({job,seconds,risk},i)=>({id:"classes.custom."+i,job,seconds,risk}))}
}
export function activeEvent(s){
 const e=eventInput(s.kind,s.seed,s.level,s.request)
 if(s.custom){
  const supplement=validateCustom(s.custom)
  if(e.message)requireThat(e.message.id===supplement.id&&e.level===supplement.level,"Ярус и событие задаёт гонец. Измените сначала его доклад")
  Object.assign(e,supplement)
 }
 const current={...e,...parsePatch(s.patch)}
 if(current.liveWard)current.wardNeeded=true
 return current
}
export function setCustom(s,json){
 const checked=validateCustom(JSON.parse(json))
 activeEvent({...s,custom:checked})
 s.custom=checked
 s.level=checked.level
 s.patch={}
}
export const simulate=(s,full=true)=>runEvent(s.team,activeEvent(s),s.config,full)
export function exchange(s,result=simulate(s)){
 const e=activeEvent(s)
 const outcome=receipt(result)
 return {version:"classes.exchange.2",request:e.message?s.request:null,event:e,
  outcome,review_with_kit:result.steps.map(mapToKit)}
}
export const serialize=s=>JSON.stringify(s)
export function openSession(text){
 requireThat(typeof text==="string"&&text.length<2000000,"Файл слишком велик")
 const data=JSON.parse(text)
 if(data?.version==="classes.save.2")return sessionFor(loadTeam(text),"scout","Сохранённый отряд")
 requireThat(data?.version==="classes.session.2"&&Object.hasOwn(cases,data.kind),"Нужна запись отряда 04.2")
 const team=loadTeam(JSON.stringify(data.team))
 const s=sessionFor(team,data.kind,String(data.title||defaultTitle).slice(0,42))
 const cfg=data.config
 for(const [k,v] of Object.entries(defaultRules)){
  requireThat(typeof cfg[k]===typeof v&&(typeof v!=="number"||Number.isSafeInteger(cfg[k])&&cfg[k]>=0&&cfg[k]<=500),"Проверьте настройки испытания")
  s.config[k]=cfg[k]
 }
 requireThat((!s.config.against||Object.hasOwn(fieldjobs,s.config.against))&&(!s.config.force||Object.hasOwn(indexArts,s.config.force))&&
 Object.hasOwn(policyNames,s.config.policy)&&["prioritize","lost"].every(k=>!s.config[k]||idOK(s.config[k])),"Неизвестное назначение")
 editRequest(s,JSON.stringify(data.request))
 s.seed=data.seed;s.level=data.level;s.selected=data.selected
 s.patch=parsePatch(data.patch)
 if(data.custom)s.custom=validateCustom(data.custom)
 renewSession(s)
 simulate(s,false)
 return s
}
export const individual=(h,year)=>JSON.stringify({version:"classes.character.2",hero:h,year})
export function readIndividual(text){
 requireThat(typeof text==="string"&&text.length<500000,"Проверьте размер записи")
 const data=JSON.parse(text)
 requireThat(data?.version==="classes.character.2"&&Number.isInteger(data.year)&&data.year>=initialYear,"Нужна запись искателя 04.2")
 const hero=checkHero(data.hero,data.year)
 return {hero,year:data.year}
}
export function placeMember(s,h,destination){
 const team=s.team
 if(destination==="start"){
  const others=[7,3,4,1,5].map(i=>recruit(i,{years:0,id:"classes.start."+i,year:team.year}))
  if(others.some(x=>x.id===h.id))h.id=freshId(team)
  const next=sessionFor(newTeam([h,...others],team.year),h.folk==="tull"?"caravan":"scout","Первая служба")
  return next
 }
 const index=destination==="add"?team.roster.length:team.roster.findIndex(v=>v.id===destination)
 if(index<team.roster.length&&team.roster[index]?.id===team.leader&&team.phase==="service"){
  requireThat(team.service.length===0,"Главный герой уже принял поручение. Начните новую службу или выберите другое место")
 }
 switchMember(team,index,h)
 s.selected=h.id
 return renewSession(s)
}
export function freshId(t){
 let i=t.roster.length+1
 while(t.roster.some(h=>h.id==="classes.created."+t.year+"."+i))i++
 return "classes.created."+t.year+"."+i
}
export function installIndividual(s,text,destination="add"){
 const {hero:h,year}=readIndividual(text)
 const same=s.team.roster.find(x=>x.id===h.id)
 if(destination==="own"){
  const vacancies=[0,7,3,4,5].map(i=>recruit(i,{years:0,year,id:"classes.vacant."+i}))
  if(vacancies.some(x=>x.id===h.id))h.id=freshId(s.team)
  const next=sessionFor(newTeam([h,...vacancies],year),h.folk==="tull"?"caravan":"scout","Дело "+h.name)
  if(h.merit){
   next.team.phase="captain";next.team.service=[0,1,2]
  }
  return next
 }
 requireThat(year<=s.team.year,"Этот искатель из более позднего года. Откройте его с отдельным отрядом")
 requireThat(!same||same.id===destination,"Этот искатель уже в составе. Откройте его отдельно или замените им прежнюю запись")
 h.stock=Math.min(h.stock,capacity(h,s.team.year))
 return placeMember(s,h,destination)
}

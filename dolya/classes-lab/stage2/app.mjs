import {dararequest,people,tracks,schools,clone,clip,fieldjobs,sum,gear} from "./world.mjs"
import {indexArts} from "./arts.mjs"
import {initialYear,leadHero,makeHero,baseDraft,service,graduate,passYears,recover,switchMember,requireThat,recruitment,canStudy,grade,idOK} from "./heroes.mjs"
import {cases,recruits,recruit,defaultRules,eventInput} from "./cases.mjs"
import {runEvent,settle} from "./field.mjs"
import {sessionFor,changeCase,activeEvent,simulate,serialize,exchange,openSession,selectedHero,renewSession,normaliseDraft,freshId,placeMember,setCustom,editRequest,individual,readIndividual,installIndividual,defaultTitle} from "./session.mjs"
import {rescueParty,rescueTrials,templates,makeTemplate,schoolsOfPractice,schoolParty} from "./variants.mjs"
import {ico} from "./visual.mjs"
import {esc,btn,high,hint,msg,actions,years} from "./parts.mjs"
import {rosterView,heroView,candidates} from "./roster.mjs"
import {birthView,trainingView} from "./school.mjs"
import {trialView,daraView,previewArt} from "./trials.mjs"
import {archiveView,catalogView,catalogHits,savePanel,installPanel,helpView} from "./archive.mjs"

const $=q=>document.querySelector(q)
const pages={
 roster:["Отряд","group",rosterView],
 hero:["Искатель","hero",heroView],
 training:["Учёба","book",trainingView],
 trial:["Испытания","map",trialView],
 catalog:["Приёмы","scroll",catalogView],
 archive:["Архив","chest",archiveView],
 birth:["Новый искатель","plus",birthView]
}
const localKey="classes.stage2.archive",resumeKey="classes.stage2.autosave"
let s=sessionFor(),stack=[],page="roster",modal="",messageTimer,painting,warning=""
const u={period:5,joint:true,deep:false,tutor:true,novel:true,days:21,rich:false,advanced:"",
 draft:baseDraft(),target:"start",hireYears:13,sandbox:true,label:"",storage:true,saves:[],incoming:"",
 query:"",branch:"",work:"",show:"all",only:"",sheet:0,baseline:"",rescued:false,confirmed:false,paid:false,
 witness:"",daraRows:[],pendingDelete:-1}
try{
 const saves=JSON.parse(localStorage.getItem(localKey)||"[]")
 if(Array.isArray(saves))u.saves=saves.filter(item=>item&&["team","person"].includes(item.kind)&&typeof item.data==="string")
 const remember=localStorage.getItem(resumeKey)
 if(remember)s=openSession(remember)
 if(!remember)localStorage.setItem(resumeKey,serialize(s))
}catch{
 warning="Не удалось открыть автозапись. Сохраните изменения отдельным файлом."
 u.storage=false
}
function notice(text,error=false){
 const el=modal?$("#modal-status"):$("#toast")
 if(!el)return
 clearTimeout(messageTimer)
 el.hidden=false
 el.className=(modal?"modal-note":"toast")+(error?" error":"")
 el.textContent=text
 if(!modal)messageTimer=setTimeout(()=>{el.hidden=true},error?6800:3400)
}
function remember(){
 if(!u.storage)return
 try{localStorage.setItem(resumeKey,serialize(s))}
 catch{u.storage=false;notice("Автозапись недоступна. Скачайте партию файлом.",true)}
}
function record(before){
 const after=serialize(s)
 if(before===after)return
 stack.push(before)
 if(stack.length>30)stack.shift()
 remember()
}
function rollback(){
 if(!stack.length)return
 s=openSession(stack.pop())
 resetConsent()
 u.advanced=""
 remember()
 closeModal()
 if(page==="birth")page="roster"
 render(false)
 notice("Изменение отменено")
}
function resetConsent(){u.confirmed=false;u.paid=false;u.rescued=false}
function resetSearch(){
 Object.assign(u,{query:"",branch:"",work:"",show:"all",only:"",sheet:0})
}
function move(id,scroll=true){
 requireThat(Object.hasOwn(pages,id),"Нет такого раздела")
 closeModal();$("#toast").hidden=true;page=id
 if(id!=="training")u.advanced=""
 render(scroll)
}
function render(toTop=false,focus=""){
 clearTimeout(painting)
 const main=$("#app")
 const same=main.dataset.page===page
 const opened=same?[...main.querySelectorAll("details[open]")].map(el=>el.dataset.fold):[]
 const pos=document.documentElement.scrollTop
 const el=focus?[...main.querySelectorAll("[data-key]")].find(node=>node.dataset.key===focus):null
 const oldTop=el?.getBoundingClientRect().top
 const html=pages[page][2](s,u)
 $("#brand").innerHTML=`<span class="seal">${ico("crest",33)}</span><span>Доля искателя<small>Устье · Полевая книга</small></span>`
 $("#tools").innerHTML=btn("undo","Отменить","undo","top-btn","",!stack.length,"Отменить изменение")+btn("help","","help","top-btn","","","Как пользоваться")+btn("save","Сохранить","save","gold")
 $("#nav").innerHTML=Object.entries(pages).filter(([id])=>id!=="birth").map(([id,[label,key]])=>
  `<button type="button" class="tab" data-act="page" data-val="${id}" ${(page===id||page==="birth"&&id==="hero")?'aria-current="page"':""}>${ico(key,19)}<span>${label}</span>${id==="trial"&&u.baseline?'<i aria-label="Есть сравнение">А</i>':""}</button>`).join("")
 $("#edition").textContent=s.team.year+" год  /  04.2"
 main.dataset.page=page
 main.innerHTML=html
 document.title=pages[page][0]+" · Доля искателя"
 if(same)for(const d of main.querySelectorAll("details"))if(opened.includes(d.dataset.fold))d.open=true
 if(toTop){window.scrollTo(0,0);main.focus({preventScroll:true})}
 else{
  const fresh=focus?[...main.querySelectorAll("[data-key]")].find(node=>node.dataset.key===focus):null
  window.scrollTo(0,pos)
  if(fresh&&oldTop!=null){
   const delta=fresh.getBoundingClientRect().top-oldTop
   window.scrollBy(0,delta)
   fresh.focus({preventScroll:true})
  }
 }
}
function jump(node){
 if(node)node.scrollIntoView({block:"start",behavior:"instant"})
}
function closeModal(){
 const el=$("#popup")
 if(el.open)el.close()
 el.innerHTML="";modal=""
}
function drawModal(id=modal){
 const el=$("#popup"),scroll=el.scrollTop
 const views={picker:()=>candidates(s,u),save:()=>savePanel(s,u),saveperson:()=>savePanel(s,u,true),
  install:()=>installPanel(s,u),dara:()=>daraView(s,u),witness:()=>previewArt(u.witness),help:helpView,
  delete:()=>`<h2>Удалить запись?</h2>${hint(u.saves[u.pendingDelete]?.label)}${actions(btn("deleteYes","Удалить из архива","close","light danger"),btn("dismiss","Оставить","","primary"))}`}
 const html=views[id]()
 modal=id
 el.className=["picker","dara","witness"].includes(id)?"wide":""
 el.innerHTML=`<div class="dialog-top">${high("Доля искателя · 04","crest")}${btn("dismiss","","close","plain square","",false,"Закрыть")}</div><div id="modal-status" hidden role="status"></div><div class="dialog-body">${html}</div>`
 $("#toast").hidden=true
 if(!el.open)el.showModal()
 el.scrollTop=scroll
}
function download(text,name){
 const link=document.createElement("a")
 const url=URL.createObjectURL(new Blob([text],{type:"application/json;charset=utf-8"}))
 link.href=url;link.download="Classes04-"+name+".json"
 document.body.appendChild(link);link.click();link.remove()
 setTimeout(()=>URL.revokeObjectURL(url),2000)
}
function writeArchive(list){
 requireThat(u.storage,"Запись этого браузера недоступна")
 try{localStorage.setItem(localKey,JSON.stringify(list))}
 catch{throw Error("Архив не помещается. Скачайте отдельный файл. Старые записи сохранены.")}
 u.saves=list
}
function addRecord(asHero){
 const h=page==="birth"&&asHero?makeHero(u.draft,s.team.year):selectedHero(s)
 const label=u.label.trim()
 requireThat(label,"Дайте записи имя")
 const item={kind:asHero?"person":"team",label,
  caption:(asHero?people[h.folk].name+" · "+tracks[h.career][0]:s.team.roster.length+" мест · "+cases[s.kind][0])+" · "+s.team.year+" г.",
  data:asHero?individual(h,s.team.year):serialize(s)}
 writeArchive([item,...u.saves])
 closeModal();render()
 notice("Записано в архив · "+label)
}
function openData(text){
 requireThat(typeof text==="string"&&text.length<2000000,"Файл слишком велик")
 if(JSON.parse(text)?.version==="classes.character.2"){
  readIndividual(text);u.incoming=text;u.target="own";drawModal("install")
 }else{
  s=openSession(text);resetConsent();move("roster");notice("Партия открыта")
 }
}
function showRescuers(){
 u.daraRows=rescueTrials(s.seed).map(x=>{
  const team=rescueParty(x.setup)
  const r=runEvent(team,eventInput("dara",s.seed),{policy:s.config.policy},false)
  return {...r,members:team.roster.slice(2).map(h=>h.name).join(", "),method:r.steps.find(z=>z.job==="guide")?.verb||"—"}
 })
 drawModal("dara")
}
function changeLesson(h,key,next){
 requireThat(canStudy(h,next),"Этот курс недоступен")
 h[key]=next
 if(key==="focus"&&h.second===next){
  h.second=[h.past,h.mentor,h.career,"P","G"].find(k=>k!==next)
 }
}
function alter(key,val){
 const t=s.team,h=selectedHero(s),c=s.config,d=u.draft,[zone,k,...tail]=key.split(".")
 const who=()=>t.roster.find(p=>p.id===[k,...tail].join("."))
 const toggle=(a,x,on)=>on?[...new Set([...a,x])]:a.filter(v=>v!==x)
 if(!["u.confirmed","u.paid","u.rescued"].includes(key))resetConsent()
 switch(zone){
  case "s":
   if(k==="kind")changeCase(s,val)
   else if(k==="title")s.title=val.trim()||defaultTitle
   else{s[k]=val;if(k==="level"){delete s.patch.wardNeeded;delete s.patch.liveWard}}
   break
  case "team":t[k]=val;break
  case "h":
   if(k==="focus"||k==="second")changeLesson(h,k,val)
   else h[k]=val
   break
  case "u":
   u[k]=k==="hireYears"?Number(val):val
   if(["branch","work","query","show"].includes(k)){u.only="";u.sheet=0}
   break
  case "gear":
   requireThat(!val||h.equipment.length<6,"Освободите одно место для вещи")
   h.equipment=toggle(h.equipment,k,val)
   break
  case "enabled":h.blocked=toggle(h.blocked,k,!val);break
  case "c":
   c[k]=val
   if(k==="prioritize"||k==="against")c.force=""
   break
  case "manual":c.manual=toggle(c.manual,k,val);break
  case "p":
   if(k==="hours")s.patch.prior_s=Math.round(val*3600)
   else s.patch[k]=val
   if(k==="wardNeeded"&&!val)s.patch.liveWard=false
   if(k==="liveWard"&&val)s.patch.wardNeeded=true
   break
  case "d":
   d[k]=val;normaliseDraft(d,t.year);break
  case "answer":d.answers[Number(k)]=Number(val);break
  case "service":leadHero(t).answers[Number(k)]=Number(val);break
  case "lesson":who().lesson=val;break
  case "focus":changeLesson(who(),"focus",val);break
 }
 renewSession(s)
}

function action(act,val){
 const t=s.team,h=selectedHero(s),c=s.config,d=u.draft
 if(!["settle","run","copy","exportReceipt","pinTrial"].includes(act))resetConsent()
 switch(act){
  case "page":
   if(val==="catalog"&&page!=="catalog")resetSearch()
   move(val);return
  case "undo":rollback();return
  case "help":drawModal("help");return
  case "dismiss":closeModal();return
  case "select":
   s.selected=val;render()
   if(window.innerWidth<=820)jump($("#selected"))
   return
  case "student":s.selected=val;render();jump($(".study aside"));return
  case "service":service(t,t.service.length);break
  case "graduate":graduate(t);break
  case "picker":
   u.target=val|| (t.roster.length<10?"add":s.selected)
   drawModal("picker");return
  case "hire":{
   const p=recruit(+val,{year:t.year,years:u.hireYears,id:freshId(t)})
   const status=recruitment(t,p,!t.roster.some(x=>x.name===p.name&&x.id!==u.target))
   requireThat(u.sandbox||status.ok,status.reason)
   s=placeMember(s,p,u.target)
   move("roster",false)
   notice(p.name+" в отряде")
   return
  }
  case "remove":{
   const i=t.roster.findIndex(p=>p.id===val)
   switchMember(t,i,null)
   renewSession(s);notice("Спутник ушёл. Прежний состав можно вернуть отменой.")
   break
  }
  case "leader":
   requireThat(t.phase==="captain","Сначала закончите службу")
   t.leader=h.id;t.log.push("Командование принимает "+h.name);break
  case "create":
   u.draft={...baseDraft(freshId(t)),name:"Райна"}
   u.target=val||"start";move("birth");return
  case "folk":{
   const p=people[val]
   d.folk=val;d.age=p.age
   d.mark=val==="half"?"night":"none"
   d.origin={elf:"grove",half:"grove",tull:"grove",issar:"outpost",human:"crossing",dwarf:"forge",orc:"court"}[val]
   normaliseDraft(d,t.year);break
  }
  case "method":d.method=val;break
  case "subtract":case "addpoint":{
   const i=+val
   d.points[i]=clip(d.points[i]+(act==="addpoint"?1:-1),2,7)
   break
  }
  case "birth":{
   const actor=makeHero(d,t.year)
   s=placeMember(s,actor,u.target)
   move("roster");notice(actor.name+" · анкета принята");return
  }
  case "years":u.period=+val;break
  case "advance":{
   requireThat(t.year+u.period<=9000,"Этот горизонт календаря вне пробы")
   const before=t.year
   const items=passYears(t,u.period,u)
   u.advanced="Завершено · "+before+"–"+t.year+" гг. Получено ступеней "+items.length+". Ниже уже следующий прогноз."
   notice(u.advanced);break
  }
  case "rest":{
   const n=sum(t.roster,x=>recover(x,t.year,u.days,u.rich))
   t.log.push("Отдых · "+u.days+" дн. Восстановлено силы "+n)
   notice("Восстановлено силы · "+n);break
  }
  case "studyArt":{
   const a=indexArts[val]
   requireThat(!a.born&&canStudy(h,a.branch),"Выберите доступную выучку")
   changeLesson(h,"focus",a.branch)
   h.plan="focus";h.lesson="mixed"
   move("training");notice(h.name+" · выбрано дело «"+tracks[a.branch][0]+"». Проверьте срок и доступность учителя.")
   return
  }
  case "lookup":
   resetSearch();u.only=val;move("catalog");return
  case "clearSearch":resetSearch();break
  case "sheet":u.sheet=+val;render();jump($("#hits"));return
  case "witness":u.witness=val;drawModal("witness");return
  case "block":h.blocked=h.blocked.includes(val)?h.blocked.filter(k=>k!==val):[...h.blocked,val];break
  case "pin":
   h.pin=h.pin===val?"":val
   if(h.pin){
    h.blocked=h.blocked.filter(k=>k!==val)
    t.mode="one";notice("Для отряда включён режим одного особого приёма")
   }
   break
  case "run":render();jump($("#results"));notice("Расчёт обновлён");return
  case "pinTrial":u.baseline=serialize(s);render();notice("Проба А запомнена. Меняйте состав или условия.");return
  case "unpinTrial":u.baseline="";$("#toast").hidden=true;break
  case "swapTrial":{
   const prev=serialize(s)
   s=openSession(u.baseline);u.baseline=prev
   break
  }
  case "assign":
   c.against=val;c.force="";render()
   {const panel=$('[data-fold="assignment"]');panel.open=true;jump(panel)}
   return
  case "cancelOrder":c.prioritize="";c.against="";c.force="";break
  case "resetTrial":
   s.config={...defaultRules,manual:[]};s.request=clone(dararequest);s.seed=t.seed
   changeCase(s,s.kind);renewSession(s);break
  case "request":editRequest(s,$("#request").value);notice("Доклад принят");break
  case "requestReset":editRequest(s,JSON.stringify(dararequest));break
  case "custom":setCustom(s,$("#custom").value);notice("Проверяется своя серия работ");break
  case "clearCustom":changeCase(s,s.kind);break
  case "daraOptions":showRescuers();return
  case "rescuers":{
   const pick=rescueTrials(s.seed)[+val],crew=rescueParty(pick.setup)
   s=sessionFor(crew,"dara",pick.name);s.config.policy=c.policy;move("trial");return
  }
  case "settle":{
   const result=simulate(s)
   const saved=settle(t,result,u)
   resetConsent()
   notice(saved?"Один зачёт записан. Следующий расчёт показывает оставшийся запас.":"Событие уже учтено.")
   break
  }
  case "copy":{
   const input=$("#"+val)
   input.focus();input.select()
   if(navigator.clipboard?.writeText)navigator.clipboard.writeText(input.value).then(()=>notice("Скопировано")).catch(()=>notice("Текст выделен. Скопируйте его с клавиатуры."))
   else notice("Текст выделен. Скопируйте его с клавиатуры.")
   return
  }
  case "practice":{
   const {t:crew,kind,rules}=schoolParty(val)
   s=sessionFor(crew,kind,schoolsOfPractice[val][0]);Object.assign(s.config,rules)
   move("trial");return
  }
  case "template":{
   const {s:crew,kind}=makeTemplate(val)
   s=sessionFor(crew,kind,templates[val][0]);move("roster")
   notice("Открыт пример · "+s.title);return
  }
  case "save":case "saveperson":case "savedraft":
   u.label=(act==="save"?s.title:act==="savedraft"?d.name:h.name)+" · "+t.year
   drawModal(act==="save"?"save":"saveperson");return
  case "store":addRecord(val==="person");return
  case "exportHero":download(individual(page==="birth"?makeHero(d,t.year):h,t.year),"hero-"+t.year);return
  case "exportTeam":download(serialize(s),"team-"+t.year);return
  case "exportReceipt":download(JSON.stringify(exchange(s),null,2),"event-"+s.kind);return
  case "openFile":$("#file").click();return
  case "openRecord":openData(u.saves[+val].data);return
  case "downloadRecord":download(u.saves[+val].data,"record-"+(+val+1));return
  case "install":s=installIndividual(s,u.incoming,u.target);move("hero");notice("Карточка открыта");return
  case "deleteRecord":u.pendingDelete=+val;drawModal("delete");return
  case "deleteYes":writeArchive(u.saves.filter((v,i)=>i!==u.pendingDelete));closeModal();break
  default:throw Error("Неизвестная команда")
 }
 render(false)
}

function protectUI(work,undoable=true){
 const before=serialize(s)
 try{
  work()
  if(undoable)record(before)
  const undo=$('[data-act="undo"]')
  if(undo)undo.disabled=stack.length===0
 }catch(err){
  s=JSON.parse(before)
  notice(err instanceof SyntaxError?"Проверьте синтаксис файла JSON. Изменения не применены.":err.message,true)
 }
}
document.addEventListener("click",event=>{
 const button=event.target.closest("[data-act]")
 if(!button||button.disabled)return
 const {act,val}=button.dataset
 protectUI(()=>action(act,val||""),!["undo","select","student"].includes(act))
})
document.addEventListener("input",event=>{
 const input=event.target,key=input.dataset.key
 if(!key)return
 if(key==="u.query"){
  u.query=input.value;u.sheet=0;u.only=""
  $("#hits").innerHTML=catalogHits(s,u)
 }else if(key==="d.name"){
  u.draft.name=input.value
  const title=$(".birth aside h2")
  if(title)title.textContent=input.value.trim()||"Без имени"
  for(const a of ["birth","savedraft"]){
   const el=$('[data-act="'+a+'"]')
   try{makeHero(u.draft,s.team.year);el.disabled=false}catch{el.disabled=true}
  }
 }else if(key==="u.label")u.label=input.value
})
document.addEventListener("change",event=>{
 const input=event.target,key=input.dataset.key
 if(!key||["u.query","d.name","u.label"].includes(key))return
 const numeric=input.type==="number"
 const v=input.type==="checkbox"?input.checked:numeric?clip(Math.round(Number(input.value)),Number(input.min),Number(input.max)):input.value
 protectUI(()=>{
  alter(key,v)
  if(modal){drawModal();return}
  if(numeric||input.type==="text"){
   clearTimeout(painting)
   painting=setTimeout(()=>protectUI(()=>render(false),false),140)
  }else render(false,key)
 },key!=="s.selected")
})
$("#file").addEventListener("change",async event=>{
 const file=event.target.files?.[0];event.target.value=""
 if(!file)return
 try{
  requireThat(file.size<2000000,"Файл больше 2 МБ")
  const text=await file.text()
  protectUI(()=>openData(text))
 }catch(err){notice(err.message,true)}
})
$("#popup").addEventListener("cancel",e=>{e.preventDefault();closeModal()})
$("#popup").addEventListener("click",e=>{
 if(e.target!==$("#popup"))return
 const rect=e.target.getBoundingClientRect()
 if(e.clientX<rect.left||e.clientX>rect.right||e.clientY<rect.top||e.clientY>rect.bottom)closeModal()
})
document.addEventListener("keydown",event=>{
 if((event.ctrlKey||event.metaKey)&&event.key.toLowerCase()==="z"&&!modal&&!event.target.matches("input,textarea")){
  event.preventDefault();rollback()
 }
})
render(true)
if(warning)notice(warning,true)

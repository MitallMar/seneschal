// Для каждой карточки ищем настоящий шаг среди входов. Учебная команда строится заново.
import {arts,indexArts,byJob} from "./arts.mjs"
import {cases,eventInput,recruit} from "./cases.mjs"
import {tracks,gear,fieldjobs,people} from "./world.mjs"
import {makeHero,newTeam,graduate,study,grade,capacity,rehearse,knownArt} from "./heroes.mjs"
import {runEvent} from "./field.mjs"

export function witnessTeam(a){
 const folk=a.born?a.branch:"human"
 const track=a.born?fieldjobs[a.job][1]:a.branch
 const access=["V","T"].includes(track)||a.code==="H5"
 const major=["K","D"].includes(track)?"G":track
 const h=makeHero({id:"classes.demo",name:"Ученик",folk,talent:access,mark:folk==="half"?"night":"none",
  career:major,past:track,mentor:a.code==="H5"?"V":track,oldFriend:true,dry:a.code!=="dwarf3",
  native:a.code!=="issar3",age:folk==="elf"?100:21},3242)
 h.equipment=[...new Set([a.item,"pick","rope","notes","focus","shield"].filter(Boolean))]
 for(let year=3243;year<=3265;year++){
  study(h,year,{track,lesson:"mixed",seed:1847});h.years++
 }
 h.stock=capacity(h,3265)
 h.line="right"
 // Маг на привал зарезервирован заранее. При разрешённой передаче нити его займёт V6.
 if(a.code==="V7")h.allowWard=false
 const team=graduate(newTeam([h,recruit(3,{years:17}),recruit(2),recruit(0,{years:0}),recruit(4),recruit(6),recruit(1)]))
 rehearse(team,5)
 return team
}
export function findWitness(a,full=false){
 const team=witnessTeam(a)
 const control={force:a.code,prioritize:team.leader,against:a.job,allowDrop:true,reserve:0,pack:9,crystals:6}
 let causes=[]
 for(const kind of Object.keys(cases)){
  const event=eventInput(kind)
  if(!event.steps.some(z=>z.job===a.job))continue
  const result=runEvent(team,event,control,true)
  const hit=result.steps.find(z=>z.code===a.code&&z.hero===team.leader)
  if(hit){
   const basic=hit.alternatives.find(z=>z.hero===hit.hero&&z.code==="basic")
   const ref={code:a.code,kind,step:a.job,delta:basic?[hit.seconds-basic.seconds,hit.risk-basic.risk,hit.orders-basic.orders]:null,
    alternative:basic?.verb||"нет обычной работы",seconds:hit.seconds,cost:hit.mana+hit.stone+hit.effort+hit.supplies,markers:hit.insight}
   if(full)return {...ref,event,team,control,result,hit,basic}
   return ref
  }
  causes.push([kind,result.steps.find(z=>z.job===a.job)?.refusals.find(z=>z.code===a.code&&z.who==="Ученик")?.reason||result.errors.join(",")])
 }
 return {code:a.code,causes}
}
export const examples=()=>arts.map(a=>findWitness(a))

// Отдельные положительные применения и проверки конкуренции методов.
// А. Тот же самый исполнитель позван на работу. Б. Кто бы пошёл без назначения.
export function compareMethod(a,{sample=false,revision="current"}={}){
 let w=findWitness(a,true)
 if(!w.kind)return {code:a.code,missing:true}
 const options=revision==="early"?["time","save","caution","trust","value"]:["time","save","caution","trust","value","teach"]
 let picked=false,decision="",source=null,manual=false,reason=""
 for(const trial of (sample?[0]:[0,1,2,3])){
  const team=structuredClone(w.team),event=structuredClone(w.event)
  const controls={...w.control,force:"",revision}
  if(trial===1){
   team.links={}
   controls.signal=false
   team.roster[0].duty="deputy"
  }
  if(trial===2){
   team.roster[0].xp[w.hit.skill]=[0,12,42,90,160,250,375,525][a.rank]
   for(const step of event.steps)if(step.job===a.job)step.risk+=3
  }
  if(trial===3){
   // Считаем перед внешним контрольным поручением, чтобы проверить запас действия.
   const last=event.steps.find(step=>step.job===a.job)
   event.steps=[last,...event.steps.filter(step=>step!==last)]
   if(a.job==="ward")controls.protection="relic"
   if(a.job==="drill")team.roster[3]=recruit(0,{id:team.roster[3].id,years:10})
   if(a.code==="K4")controls.signal=false
   if(a.code==="D7")event.stock=8
   if(a.code==="H5"||a.job==="carry")event.returnOK=true
   if(a.code==="C1"||a.code==="C6")controls.pack=0
  }
  const r=runEvent(team,event,{...controls,force:a.code})
  const z=r.steps.find(step=>step.hero===team.leader&&step.code===a.code)
  if(!z)continue
  const alt=z.alternatives.find(x=>x.hero===team.leader&&x.code==="basic")
  if(alt){
   if(alt.orders>z.orders)manual=true
   const score=[["срок",z.seconds-alt.seconds],["риск",z.risk-alt.risk],["приказы",z.orders-alt.orders],
     ["образцы",alt.units-z.units],["сорт",alt.quality-z.quality],["место",alt.save-z.save],
     ["расходники",-(a.gain.h||0)],["смена",-(a.gain.z||0)],["урок",-(a.gain.b||0)],["защита",-(a.gain.w||0)]]
   if(!reason)reason=score.find(x=>x[1]<0)?.[0]||""
  }
  if(!picked)for(const policy of options){
   const res=runEvent(team,event,{...controls,policy},false)
   if(res.steps.some(row=>row.code===a.code&&row.hero===team.leader)){
    decision=policy;source=trial;picked=true;break
   }
  }
 }
 return {code:a.code,kind:w.kind,picked,decision,source,manual,reason}
}

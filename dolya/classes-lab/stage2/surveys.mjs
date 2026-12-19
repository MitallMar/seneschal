// Сопоставимые воздействия. Ниже нет модели встреч, перемещения, здоровья или победы.
import assert from "node:assert/strict"
import {people,tracks,marks,lessons,modes,fieldjobs,policyNames,sum,clone,limits,gear,schools,dararequest} from "./world.mjs"
import {arts,indexArts,byBranch} from "./arts.mjs"
import {plans,initialYear,grade,usableRank,rankTop,knownArt,makeHero,physical,condition,readyList,study,passYears,rehearse,switchMember,capacity,kinship,loadTeam,saveTeam,award,recruitment} from "./heroes.mjs"
import {sampleTeam,generatedTeam,recruits,recruit,cases,eventInput,firstParty} from "./cases.mjs"
import {rescueParty,rescueTrials,templates,makeTemplate} from "./variants.mjs"
import {runEvent,receipt,settle} from "./field.mjs"
import {findWitness,compareMethod} from "./witnesses.mjs"
import {sessionFor,exchange} from "./session.mjs"

export const seeds=[1847,3417,27183,5041,7321,9031,13019,4721,9917,6407,20261,12347]
export const jobs=Object.keys(cases)
export const sizes=[3,4,5,6,7,8,9,10]
export const levels=[2,6,10]
export const deadlines=[50,70,100,130]
const keys=Object.keys
const policies=["caution","time","trust","save","value","teach"]
const r1=x=>Math.round(x*10)/10
export const mean=arr=>arr.length?r1(sum(arr)/arr.length):null
const lookup=(obj,k,init)=>obj[k]??(obj[k]=init())
const frac=(yes,all)=>all?r1(yes*100/all):null
const tally=(set,k,n=1)=>set[k]=(set[k]??0)+n
const peak=(arr,fn)=>arr.length?Math.max(...arr.map(fn)):0
const metricNames=["seconds","risk","orders","stone","mana","units","quality","overflow_g","left_g","unprotected"]
const newSum=()=>({count:0,ready:0,late:0,overload:0,unprotected:0,blocked:0,complete:0,
 times:0,harm:0,manual:0,power:0,items:0,sorted:0,ore:0,according:0})
function collect(sum,r){
 sum.count++
 sum[r.status]++
 if(!r.errors.length){
  sum.complete++;sum.times+=r.seconds;sum.manual+=r.orders;sum.harm+=r.risk
  sum.power+=r.mana;sum.items+=r.stone
  if(r.units){sum.sorted+=r.quality;sum.ore+=r.units;sum.according++}
 }
}
export function line(sum){
 const per=(k,n=sum.complete)=>n?r1(sum[k]/n):"—"
 return [sum.count,sum.ready,frac(sum.ready,sum.count),sum.late,sum.overload,sum.unprotected,sum.blocked,
  per("times"),per("harm"),per("manual"),per("power"),per("items"),per("ore",sum.according),per("sorted",sum.according)]
}
const compact=r=>[r.status,r.seconds,r.orders,r.risk,r.mana,r.stone,r.unprotected,r.overflow_g,r.units,r.quality]
const samePlan=(a,b)=>a.status===b.status&&metricNames.every(k=>a[k]===b[k])&&a.steps.length===b.steps.length&&
 a.steps.every((z,i)=>z.code===b.steps[i].code&&z.hero===b.steps[i].hero&&z.partner===b.steps[i].partner)
function verify(r,e){
 assert.equal(r.steps.length===e.steps.length,!r.errors.length)
 assert.equal(r.initialPower-r.mana,sum(r.people,p=>p.power))
 assert.equal(r.mana,sum(r.people,p=>p.spent))
 assert(r.mana>=sum(r.steps,z=>z.mana+z.aidMana))
 assert(r.people.every(p=>p.power>=0&&p.fatigue>=0))
 assert(r.crystals>=0&&r.remaining>=0&&r.units<=e.stock&&r.quality<=5)
 assert(r.seconds===sum(r.steps,z=>z.seconds)+r.overhead_s)
 assert(r.steps.every(z=>z.orders>=0&&z.risk>=0&&z.seconds>0&&z.hero!==z.partner))
 if(r.status==="ready")assert(!r.overflow_g&&!r.unprotected&&r.margin>=0)
}
export function creationStudy(){
 const variants=[
 ["Биография",{method:"biography"}],
 ["Очки · сила",{method:"points",points:[7,4,7,3,3,4]}],
 ["Очки · следы",{method:"points",points:[3,5,4,7,5,4]}],
 ["Решения · опора",{method:"prologue",answers:[0,1,2]}],
 ["Решения · путь",{method:"prologue",answers:[1,0,1]}]
 ]
 return variants.map(([name,params])=>{
  const h=makeHero({name:"Один ученик",id:"classes.probe",...params})
  const t=sampleTeam({years:2,history:0})
  switchMember(t,1,h)
  assert.equal(sum(Object.values(h.xp)),56)
  const check=(kind,against)=>mean(seeds.map(seed=>runEvent(t,eventInput(kind,seed),{prioritize:h.id,against},false).steps.find(z=>z.job===against).seconds))
  return [name,Object.values(h.stats).join(" / "),keys(h.xp).filter(k=>grade(h,k)).join(" "),check("scout","scout"),check("alarm","guard"),check("narrow","cargo")]
 })
}
export function teachingStudy(){
 const result=[]
 for(const mode of [...keys(lessons),"reuse","alternate","local"]){
  const paths=seeds.map(seed=>{
   const h=makeHero()
   let master=0,senior=0
   for(let year=1;year<=50;year++){
    const lesson=mode==="alternate"?year%2?"book":"work":mode==="reuse"?"review":mode==="local"?"mixed":mode
    study(h,initialYear+year,{lesson,seed,tutor:mode!=="local",observation:mode==="reuse"?"classes.once":"classes.new."+year})
    h.years++
    if(!master&&grade(h,"G")>=6)master=year
    if(!senior&&grade(h,"G")>=7)senior=year
   }
   return {master,senior,rank:grade(h,"G"),days:h.studyDays,daysTutor:h.tutorDays,theory:h.theory.G||0,cases:h.cases}
  })
  const hit=paths.filter(h=>h.master)
  const late=paths.filter(h=>h.senior)
  result.push([lessons[mode]?.[0]||({reuse:"Тот же разбор",alternate:"Книга через практику",local:"Нет учителя · переход к практике"})[mode],
   hit.length,hit.length?Math.min(...hit.map(h=>h.master))+"–"+peak(hit,h=>h.master):"—",late.length?mean(late.map(h=>h.senior)):"—",mean(paths.map(h=>h.rank)),paths[0].days,paths[0].daysTutor,paths[0].theory,paths[0].cases])
 }
 return result
}
function fairGrowth(seed,plan){
 const t=sampleTeam({years:0,seed,history:0})
 for(const h of t.roster){h.plan=plan;h.lesson="mixed"}
 return t
}
export function longStudy(){
 const result=[]
 for(const plan of keys(plans)){
  const peopleBySeed=seeds.map(seed=>fairGrowth(seed,plan))
  for(const period of [0,30,40,50]){
   const rankCounts=[],masterCounts=[],maxedCounts=[],sums={},learned=[],allReady={}
   let maxMaster=0
   for(const t of peopleBySeed){
    if(period)passYears(t,period===30?30:10,{joint:true,deep:true})
    assert.equal(t.year,initialYear+period)
    for(const h of t.roster){
     let masters=keys(tracks).filter(k=>grade(h,k)>=6).length
     maxMaster=Math.max(masters,maxMaster)
     masterCounts.push(masters)
     rankCounts.push(keys(tracks).filter(k=>grade(h,k)>=3).length)
     maxedCounts.push(keys(tracks).filter(k=>usableRank(h,k,t.year)>=3).length)
     learned.push(arts.filter(a=>knownArt(h,a)).length)
     for(const mode of keys(modes))lookup(allReady,mode,()=>[]).push(readyList(h,t.year,mode).length)
    }
    for(const kind of jobs){
     const e=eventInput(kind,t.seed)
     for(const mode of keys(modes)){
      const r=runEvent(t,e,{mode},false)
      collect(lookup(sums,mode,newSum),r)
     }
    }
   }
   result.push({plan,period,rank:mean(rankCounts),current:mean(maxedCounts),master:mean(masterCounts),maxMaster,
    learned:mean(learned),modes:keys(modes).map(k=>[k,mean(allReady[k]),...line(sums[k])])})
  }
 }
 return result
}
export function mentorCheck(){
 const t=sampleTeam({ids:[0,7,1,3,4,5],history:10,years:17})
 const trained=recruit(0,{id:"classes.young",years:0})
 switchMember(t,1,trained)
 const versions=[]
 for(const joint of [false,true]){
  const trial=clone(t)
  const novice=trial.roster[1]
  novice.lesson="work"
  let toRank=0
  for(let i=1;i<=5;i++){
   passYears(trial,1,{joint,tutor:false})
   if(!toRank&&grade(novice,"G")>=4)toRank=i
  }
  versions.push([joint?"С наставником в отряде":"Самостоятельно",novice.xp.G,grade(novice,"G"),toRank||"—",kinship(trial,trial.roster[0],novice)])
 }
 const specialist=makeHero({mentor:"G",past:"W",career:"G"})
 for(let n=1;n<=19;n++)study(specialist,initialYear+n,{track:"G"})
 const keep=grade(specialist,"G")
 for(let n=20;n<=41;n++)study(specialist,initialYear+n,{track:"H"})
 const rust=usableRank(specialist,"G",initialYear+41)
 study(specialist,initialYear+42,{track:"G",lesson:"drill"})
 const regain=usableRank(specialist,"G",initialYear+42)
 return {versions,keep,rust,regain,next:grade(specialist,"H")}
}
export function teamStudy(){
 const setups=[
  ["Встретились",0,{}],["Знакомы десять лет",10,{}],["Разведены по месту",10,{formation:false}],
  ["Нет связи",10,{signal:false}],["Приказы вручную",10,{standing:false}],["Без капитана",10,{lost:"classes.member.0"}],
  ["С заместителем",10,{lost:"classes.member.0"}],["Новый ведущий",10,{}]
 ]
 return setups.map(([name,history,options],i)=>{
  const sums=newSum()
  for(const seed of seeds){
   const t=sampleTeam({history,years:16,seed})
   if(i===5||i===6){
    const leader=recruit(2,{year:t.year-5,years:11,id:t.roster[2].id,seed})
    for(let n=1;n<=5;n++){study(leader,t.year-5+n,{track:"K",lesson:"teacher",seed});leader.years++}
    t.roster[2]=leader
    if(i===6)t.roster[2].duty="deputy"
   }
   if(i===7)switchMember(t,2,recruit(2,{id:"classes.replacement",years:16,seed}))
   for(const kind of ["dara","narrow","vein","alarm","trek","slab","hunt","scout"]){
    const r=runEvent(t,eventInput(kind,seed),options,false)
    if(i===5)assert(!r.leader)
    if(i===6)assert.equal(r.leader,t.roster[2].id)
    collect(sums,r)
   }
  }
  return [name,...line(sums)]
 })
}
export function daraStudy(){
 const samples=[]
 for(const variant of rescueTrials()){
  const values=[],notes=[]
  for(const policy of ["caution","save","time"]){
   const results=[]
   for(const seed of seeds){
    const t=rescueParty({...variant.setup,seed})
    const e=eventInput("dara",seed)
    const r=runEvent(t,e,{policy},false)
    results.push(r)
    if(policy==="save"&&seed===seeds[0])notes.push(r.steps.filter(z=>["guide","rock","triage","carry"].includes(z.job)).map(z=>z.code).join(" / "))
   }
   values.push({
    ready:results.filter(r=>r.status==="ready").length,
    quick:results.filter(r=>r.status==="ready"&&r.seconds<=1000).length,
    script:results.filter(r=>r.steps.some(z=>z.code==="P7")).length,
    time:mean(results.map(r=>r.seconds)),risk:mean(results.map(r=>r.risk)),
    orders:mean(results.map(r=>r.orders)),mana:mean(results.map(r=>r.mana)),room:mean(results.map(r=>(r.capacity_g-r.load_g-r.patient_g)/1000))
   })
  }
  samples.push({name:variant.name,values,notes:notes[0]})
 }
 return samples
}
export function daraRecord(years=23){
 const s=sessionFor(rescueParty({years}),"dara","Пятеро на восьмой")
 s.config.policy="save"
 const result=runEvent(s.team,activeDara(),s.config)
 const ex=exchange(s,result),before=clone(s.team)
 const act=settle(s.team,result,{confirmed:true,rescued:true})
 assert(act)
 const saved=loadTeam(saveTeam(s.team))
 assert.equal(settle(saved,result,{confirmed:true,rescued:true}),false)
 const diffs=s.team.roster.map((p,i)=>({name:p.name,actor:p.id,spent:before.roster[i].stock-p.stock,
  practice:[...new Set(result.exp.filter(x=>x.hero===p.id).map(x=>x.skill))],xp:Object.fromEntries(keys(p.xp).map(k=>[k,p.xp[k]-(before.roster[i].xp[k]||0)]).filter(([k,n])=>n>0))}))
 return {exchange:ex,after_external_confirmation:{credit:diffs,reputation:s.team.fame,contacts:s.team.contacts,duplicate_credit:false},before}
}
function activeDara(){return eventInput("dara",1847,null,dararequest)}

function probes(seed){
 const events=[]
 for(const k of jobs)for(const d of ["dara","shift","caravan"].includes(k)?[null]:levels)events.push(eventInput(k,seed,d))
 return events
}
function allWithout(k,team){
 // Контроль отдельной выучки. Намеренно меняем только связанные записи и допуск.
 const s=clone(team)
 for(const h of s.roster){
  delete h.xp[k];delete h.last[k];delete h.theory[k]
  h.coached=h.coached.filter(t=>t!==k)
  h.spells=h.spells.filter(id=>!id.startsWith(k))
  if(k==="V")h.wardLesson=false
  h.stock=Math.min(h.stock,capacity(h,s.year))
 }
 return s
}
const abilityStats=()=>({used:0,help:0,hurt:0,route:0,manual:0,risk:0,pace:0,delay:0,quality:0,price:0})
function gainControl(item,a,b){
 item.used++
 if(!samePlan(a,b))item.route++
 if(a.status==="ready"&&b.status!=="ready")item.help++
 if(b.status==="ready"&&a.status!=="ready")item.hurt++
 if(a.status==="ready"&&b.status==="ready"){
  if(a.orders<b.orders)item.manual++
  if(a.risk<b.risk)item.risk++
  if(a.seconds<b.seconds)item.pace++
  if(a.seconds>b.seconds)item.delay++
  if(a.stone<b.stone||a.mana<b.mana||a.remaining>b.remaining)item.price++
  if(a.units>b.units||a.quality>b.quality)item.quality++
 }
}
export function batchStudy(){
 const out={base:newSum(),before:newSum(),noArts:newSum(),bySize:{},byKind:{},byLevel:{},blood:{},orders:{},
  ability:Object.fromEntries(arts.map(a=>[a.code,abilityStats()])),often:{},usedPairs:{},jobs:{},spared:{},teams:0,deadline:{},
  beforeSkill:{},noCareer:{},noTraining:{},changes:{better:0,worse:0,choices:0},allocation:{},lost:{}}
 for(const n of sizes)for(const seed of seeds)for(const shuffle of [false,true]){
  const t=generatedTeam(n,seed,{shuffle,years:13,history:5})
  const noArts=clone(t)
  for(const h of noArts.roster)h.blocked=arts.map(a=>a.code)
  assert.deepEqual(t,loadTeam(saveTeam(t)))
  out.teams++
  for(const p of t.roster)tally(out.blood,p.folk)
  const quiet=new Set(keys(tracks).filter(k=>!t.roster.some(h=>grade(h,k))))
  const missing=new Set(keys(tracks).filter(k=>!t.roster.some(h=>h.focus===k)))
  for(const e of probes(seed)){
   const r=runEvent(t,e,{},false)
   verify(r,e)
   const prev=runEvent(t,e,{revision:"early"},false)
   collect(out.before,prev)
   if(r.replan){tally(out.allocation,r.replan.first_status);if(r.risk>r.replan.first_risk)tally(out.allocation,"riskier")}
   collect(out.base,r)
   if(r.status==="ready"&&prev.status!=="ready")out.changes.better++
   if(r.status!=="ready"&&prev.status==="ready")out.changes.worse++
   if(!samePlan(r,prev))out.changes.choices++
   collect(out.noArts,runEvent(noArts,e,{},false))
   collect(lookup(out.byKind,e.kind,newSum),r)
   collect(lookup(out.bySize,n,newSum),r)
   collect(lookup(out.byLevel,e.level,newSum),r)
   for(const k of missing)collect(lookup(out.noCareer,k,newSum),r)
   for(const k of quiet)collect(lookup(out.noTraining,k,newSum),r)
   for(const k of deadlines){
    const timed=k===100?r:runEvent(t,e,{deadline:k},false)
    const timely=timed.status==="ready"
    const name=String(k)
    const group=lookup(out.deadline,name,()=>({ready:0,missed:0,total:0}))
    group.total++
    group.ready+=Number(timely)
    group.missed+=Number(timed.status==="late")
    if(timed.replan)tally(group,"saved")
   }
   if(e.missing)tally(out.lost,e.kind+(r.absent.some(p=>p.why.startsWith("Выбыл"))?".removed":".absent"))
   const used=[...new Set(r.steps.filter(z=>z.code!=="basic").map(z=>z.code))]
   for(const z of r.steps){
    if(z.code==="basic")continue
    tally(out.often,z.code)
    if(z.autonomous)tally(out.spared,z.code)
    for(const [mark,source] of z.used)tally(out.usedPairs,source+" → "+z.code)
    tally(out.jobs,z.job)
   }
   // Поскольку решение детерминировано, запрет варианта, которого нет в плане,
   // ничего в расчёте не меняет. Повторяем только сработавшие варианты.
   for(const k of used){
    for(const h of t.roster)h.blocked=[k]
    const b=runEvent(t,e,{},false)
    gainControl(out.ability[k],r,b)
   }
   for(const h of t.roster)h.blocked=[]
  }
 }
 assert.equal(out.base.count,probes(0).length*seeds.length*sizes.length*2)
 assert.equal(out.base.ready,out.deadline[100].ready)
 assert.equal(keys(out.blood).length,keys(people).length)
 return out
}
export function ablationStudy(){
 const inputs=[
  [0,1,2,3,4,5],[0,2,4,5,11,8],[0,7,10,6,12,13],[11,8,2,6,4,3],[9,0,14,1,11,5],
  [5,13,6,3,2,4],[12,7,1,3,14,8],[8,2,1,13,4,11]
 ]
 const results=Object.fromEntries(keys(tracks).map(k=>[k,{...abilityStats(),cannot:new Set(),peak:0,still:0,had:0}]))
 const feasible=new Set()
 for(const ids of inputs)for(const seed of seeds.slice(0,5)){
  const s=sampleTeam({ids,years:16,seed})
  const events=jobs.map(k=>eventInput(k,seed))
  const initial=events.map(e=>runEvent(s,e,{},false))
  for(const k of keys(tracks)){
   const any=s.roster.some(h=>grade(h,k)>0)
   if(!any)continue
   const other=allWithout(k,s)
   const stats=results[k]
   events.forEach((e,i)=>{
    const a=initial[i]
    if(a.status!=="ready")return
    const b=runEvent(other,e,{},false)
    gainControl(stats,a,b)
    feasible.add(e.kind)
    if(b.status==="ready"){stats.still++;stats.cannot.add(e.kind)}
   })
  }
 }
 for(const v of Object.values(results))v.cannot=[...feasible].filter(k=>!v.cannot.has(k))
 return {results,feasible:[...feasible]}
}
const groups=[
 ["Стандарт",[0,1,2,3,4,5]],
 ["Малая школа",[0,7,3,4,5,10]],
 ["Две школы",[0,1,2,3,6,5]],
 ["Обоз",[9,14,1,11,2,5]],
 ["Резцы",[0,13,5,12,6,11]],
 ["Лёгкие",[7,10,2,3,8,11]],
 ["Мастерская",[5,4,8,11,12,13]],
 ["Два стража и резерв",[0,15,1,11,7,4]],
 ["Скрытый ход",[2,7,10,9,14,8]],
 ["Два мага и лекарь",[0,6,3,2,4,11]],
 ["Вынос",[1,0,5,12,4,3]],
 ["Смена",[11,10,13,2,6,1]]
]
function fastest(winners,key,players,weights){
 const min=Math.min(...players.map(weights))
 const first=players.filter(v=>weights(v)===min)
 for(const v of first)v.stats[key]++
 const tied=new Set(first.map(v=>v.name))
 if(!winners[key])winners[key]=tied
 else for(const name of winners[key])if(!tied.has(name))winners[key].delete(name)
}
const better=(a,b)=>{
 const harm=r=>[r.seconds,r.risk,r.orders,r.stone,r.mana,-r.remaining,r.left_g,-r.quality,-r.units]
 const u=harm(a),v=harm(b)
 return u.every((x,i)=>x<=v[i])&&u.some((x,i)=>x<v[i])
}
export function comboStudy(){
 const stats=Object.fromEntries(groups.map(([name,ids])=>[name,{ids,label:ids.map(i=>recruits[i][2]).join(" "),sum:newSum(),fast:0,safe:0,easy:0,pareto:0}]))
 const intersection={}
 let cells=0,workable=0,alternatives=0
 const samples=seeds.slice(0,6)
 const difficult={}
 for(const seed of samples){
  const pool=groups.map(([name,ids])=>({team:sampleTeam({ids,history:5,years:15,seed}),stats:stats[name],name}))
  for(const kind of jobs)for(const policy of policies){
   const event=eventInput(kind,seed)
   const runners=[]
   for(const p of pool){
    const result=runEvent(p.team,event,{policy},false)
    collect(p.stats.sum,result)
    if(result.status==="ready")runners.push({...p,r:result})
   }
   cells++
   if(!runners.length){tally(difficult,kind);continue}
   workable++
   fastest(intersection,"fast",runners,x=>x.r.seconds)
   fastest(intersection,"safe",runners,x=>x.r.risk)
   fastest(intersection,"easy",runners,x=>x.r.orders)
   const boundary=runners.filter(p=>!runners.some(q=>better(q.r,p.r)))
   if(boundary.length>1)alternatives++
   for(const p of boundary)p.stats.pareto++
  }
 }
 return {cells,workable,alternatives,stats,difficult,intersection:Object.fromEntries(keys(intersection).map(k=>[k,[...intersection[k]]]))}
}
export function artsStudy(){
 const pairs=arts.map(a=>{
  const before=compareMethod(a,{revision:"early"})
  const after=compareMethod(a)
  const w=findWitness(a)
  return {...after,before:before.picked,trial:w.kind,step:w.step,pay:w.cost,markers:w.markers,delta:w.delta}
 })
 assert(pairs.every(v=>v.picked&&v.reason))
 return pairs
}

export function dutyStudy(){
 const rows=[]
 for(const revision of ["early","current"])for(const policy of ["caution","trust"])for(const change of ["planned","free","off","hand"]){
  const tally=newSum()
  for(const seed of seeds){
   const t=sampleTeam({seed})
   for(const h of t.roster){
    if(change==="free")h.duty="auto"
    if(change==="off")h.blocked=arts.map(a=>a.code)
   }
   for(const kind of jobs){
    const r=runEvent(t,eventInput(kind,seed),{revision,policy,standing:change!=="hand"},false)
    collect(tally,r)
   }
  }
  rows.push({revision,policy,change,tally})
 }
 return rows
}
export function lineupsStudy(){
 const pairs=[]
 const list=[
  ["Один Велис и лекарь",[0,1,2,3,4,5],{}],
  ["Велис и Тектум",[0,1,2,3,6,5],{}],
  ["Два мага, камень в помощь",[0,1,2,3,6,5],{boost:true}],
  ["Тектум и лекарь",[0,1,2,6,4,5],{}],
  ["Оберег без мага",[0,1,2,11,4,5],{}],
  ["Без мага, один камень",[0,1,2,11,4,5],{crystals:1}],
  ["Без посоха и вещи",[0,1,2,7,4,5],{}]
 ]
 for(const [name,ids,options] of list)for(const d of [2,8,14]){
  const readings=seeds.map(seed=>{
   const t=sampleTeam({ids,years:17,seed})
   const e=eventInput("trek",seed,d)
   const r=runEvent(t,e,options,false)
   verify(r,e)
   return r
  })
  const command=newSum()
  for(const r of readings)collect(command,r)
  pairs.push({name,level:d,line:line(command),held:mean(readings.map(r=>sum(r.people,v=>v.held))),gaps:mean(readings.map(r=>r.unprotected)),
   shots:mean(readings.map(r=>r.steps.filter(z=>z.code.startsWith("T")).length))})
 }
 return pairs
}
export function folkStudy(){
 const rows=[]
 function run(name,t,e,who,job,options={}){
  const r=runEvent(t,e,{...options,prioritize:who.id,against:job})
  const z=r.steps.find(step=>step.job===job&&step.hero===who.id)
  const p=r.people.find(person=>person.id===who.id)
  assert(z,name)
  rows.push([name,z.code,z.seconds,z.risk,z.orders,z.mana,z.save,p.body.grams,p.body.step,p.body.longing,r.unprotected,r.stone])
  return r
 }
 // По одной замене. История службы, вещи и лица остальных постоянны.
 for(const folk of ["human","orc"]){
  const t=sampleTeam({ids:[0,1,2,3,4,5],years:15})
  const h=recruit(0,{id:t.roster[0].id,years:15,folk})
  t.roster[0]=h
  run("Страж · "+people[folk].name,t,eventInput("dara"),h,"guard")
  const enchanted=clone(t)
  for(const p of enchanted.roster)p.equipment=p.equipment.filter(k=>k!=="relic")
  const h2=enchanted.roster[0];h2.equipment=h2.equipment.filter(k=>k!=="horn");h2.equipment.push("relic")
  run("Ручная вещь · "+people[folk].name,enchanted,eventInput("trek"),h2,"guide",{protection:"relic"})
 }
 for(const native of [true,false]){
  const t=sampleTeam({years:17}),h=t.roster[2];h.native=native
  run(native?"Иссар · своя ступень":"Иссар · чужая",t,eventInput("anomaly"),h,"guide")
 }
 for(const dry of [true,false]){
  for(const nearby of [true,false]){
   const t=sampleTeam(),d=t.roster[5],h=t.roster[3]
   d.dry=dry;d.line=nearby?h.line:"right"
   run("Велис · "+(dry?"сухой":"насыщен")+(nearby?" рядом":" в стороне"),t,eventInput("scout"),h,"scout",{force:"V1"})
  }
 }
 for(const id of ["T1","H5"]){
  const w=findWitness(indexArts[id],true)
  const party=w.team,h=party.roster[0],d=recruit(5)
  party.roster.splice(1,0,d)
  const who=party.roster.find(p=>p.name==="Лада")
  for(const near of [true,false]){
   d.line=near?h.line:"left"
   const name=(id==="H5"?"Толчок":"Тектум")+" · гном "+(near?"рядом":"в стороне")
   const r=run(name,party,w.event,h,w.hit.job,{...w.control,lost:who.id})
   if(id==="T1")assert(r.steps.some(z=>z.code===id))
   else assert.equal(r.steps.some(z=>z.code===id),!near)
  }
 }
 for(const day of [false,true])for(const folk of ["human","half"]){
  const t=sampleTeam()
  const h=recruit(7,{folk,id:t.roster[1].id})
  h.mark="night";t.roster[1]=h
  const e=eventInput("scout",1847,day?0:3)
  run(people[folk].name+" · "+(day?"день":"тьма"),t,e,h,"scout")
 }
 for(const food of [true,false]){
  const t=sampleTeam({ids:[0,1,2,3,8,5]})
  const h=t.roster[4]
  if(!food)h.equipment=h.equipment.filter(k=>k!=="food")
  run("Сайвэ · "+(food?"есть пища":"без пищи"),t,eventInput("trek"),h,"camp")
 }
 for(const years of [0,5,21]){
  const t=sampleTeam({ids:[9,7,1,3,4,5],years,history:Math.min(years,5)})
  const h=t.roster[0]
  run("Тулл · стаж "+years,t,eventInput("caravan"),h,"supply",{policy:"save"})
  const deep=runEvent(t,eventInput("dara"))
  assert(!deep.people.some(p=>p.id===h.id))
  assert(!deep.leader)
 }
 return rows
}
export function extendedStudy(){
 const counts={},unforced={},refused=[],marks={},useful={}
 let n=0,acts=0
 const pairs={}
 for(const seed of seeds.slice(0,6))for(let variant=0;variant<9;variant++){
  const t=generatedTeam(7,seed+variant*291,{years:23,history:9,shuffle:variant%3===0})
  if(variant%2===1){
   t.roster[6]=recruit(0,{id:t.roster[6].id,years:0})
   t.links={}
   rehearse(t,1)
  }
  for(const h of t.roster){
   if(h.folk==="issar")h.native=variant%2===0
   if(h.folk==="dwarf")h.dry=variant%2===0
  }
  for(const k of jobs)for(const policy of policies){
   const e=eventInput(k,seed)
   const r=runEvent(t,e,{policy,signal:variant!==5,allowDrop:variant%2===0},false)
   n++
   for(const z of r.steps){
    if(z.code!=="basic")tally(counts,z.code)
    for(const [mark,source] of z.used){acts++;tally(marks,mark);tally(pairs,source+" → "+z.code)}
   }
  }
 }
 for(const a of arts){
  const w=findWitness(a,true)
  const act={...w.control,force:"",prioritize:"",against:""}
  for(const policy of policies){
   const r=runEvent(w.team,w.event,{...act,policy},false)
   if(r.steps.some(z=>z.code===a.code&&z.hero===w.team.leader)){
    unforced[a.code]=policy;break
   }
  }
  if(!unforced[a.code])refused.push(a.code)
 }
 return {counts,n,acts,marks,pairs,unforced,refused}
}
export function strainStudy(){
 const rows=[]
 const loadCases=[
  ["Шесть мест",sampleTeam()],
  ["Десять с поверхностным",makeTemplate("all").s],
  ["Десять со знатоком",sampleTeam({ids:[0,1,2,3,4,5,6,7,8,11],history:8,years:15})],
  ["Тяжёлые носильщики",sampleTeam({ids:[1,1,1,1,1,1,1,1,1,1],history:8,years:15})]
 ]
 for(const [name,t] of loadCases){
  for(const policy of ["caution","value"]){
   const e=eventInput("overload")
   const r=runEvent(t,e,{policy,replan:false})
   rows.push([name,policy,r.status,r.load_g,r.capacity_g,r.volume_ml,r.room_ml,r.overflow_g,r.seconds,r.orders,r.steps.map(z=>z.code).join(" / ")])
  }
 }
 return rows
}
export function commandRecord(){
 const t=sampleTeam({years:0,history:0})
 const veteran=recruit(1)
 const before=recruitment(t,veteran)
 const decline=recruitment(t,veteran,false)
 t.fame.rescue++
 const accepts=recruitment(t,veteran)
 const after=t.roster.map(h=>({id:h.id,career:h.career,command:grade(h,"K")}))
 return {before,decline,accepts,after}
}

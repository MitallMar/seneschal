import {test} from "node:test"
import assert from "node:assert/strict"
import {baseDraft,makeHero,passYears} from "./heroes.mjs"
import {people,dararequest,clone} from "./world.mjs"
import {arts} from "./arts.mjs"
import {cases,eventInput,recruit,sampleTeam} from "./cases.mjs"
import {templates,makeTemplate,rescueTrials,rescueParty} from "./variants.mjs"
import {sessionFor,changeCase,openSession,activeEvent,simulate,serialize,exchange,individual,readIndividual,installIndividual,normaliseDraft,setCustom,editRequest} from "./session.mjs"
import {rosterView,heroView,candidates} from "./roster.mjs"
import {trainingView,birthView} from "./school.mjs"
import {trialView,daraView,previewArt} from "./trials.mjs"
import {catalogView,archiveView,savePanel,installPanel,helpView} from "./archive.mjs"
const startState=()=>({target:"start",period:10,days:10,tutor:true,joint:true,saves:[],label:"Моя запись",query:"",sheet:0,show:"all",draft:baseDraft(),hireYears:13,sandbox:true,daraRows:[]})
function markup(text){
 assert(text.length>100)
 assert(!text.includes("undefined"))
 assert(!text.includes("NaN"))
 assert(!text.includes("<script>"))
}
test("Все экраны, народности и шаблоны отрисовываются, вход не меняется",()=>{
 for(const id of Object.keys(templates)){
  const {s:team,kind}=makeTemplate(id)
  const s=sessionFor(team,kind),u=startState()
  u.incoming=individual(team.roster[0],team.year)
  u.baseline=serialize(sessionFor())
  const before=serialize(s)
  for(const view of [rosterView,heroView,birthView,trainingView,trialView,catalogView,archiveView,savePanel,installPanel,helpView,candidates,daraView])markup(view(s,u))
  assert.equal(serialize(s),before)
  assert.deepEqual(openSession(before),s)
 }
 for(const k of Object.keys(people)){
  const u=startState()
  u.draft={...baseDraft(),folk:k}
  normaliseDraft(u.draft,3265)
  markup(birthView(sessionFor(),u))
 }
})
test("Книга и 112 учебных примеров",()=>{
 for(const a of arts)markup(previewArt(a.code))
})
test("Проверка всех заданий, своих условий и экранирования текста",()=>{
 const s=sessionFor()
 const u=startState()
 for(const k of Object.keys(cases)){
  changeCase(s,k)
  const before=simulate(s)
  const event=activeEvent(s)
  event.title="<script>невыполнимо</script>"
  setCustom(s,JSON.stringify(event))
  assert.equal(simulate(s).seconds,before.seconds)
  markup(trialView(s,u))
  assert.deepEqual(openSession(serialize(s)),s)
  assert(exchange(s).review_with_kit.length)
 }
 assert.throws(()=>setCustom(s,JSON.stringify({...activeEvent(s),steps:[]})))
 assert.throws(()=>setCustom(s,JSON.stringify({...activeEvent(s),steps:[{job:"unknown",seconds:1,risk:1}]})))
 changeCase(s,"dara")
 editRequest(s,JSON.stringify({...dararequest,report:"<script>это доклад</script>"}))
 const view=trialView(s,u)
 markup(view)
 assert(view.includes("&lt;script&gt;"))
 assert.throws(()=>setCustom(s,JSON.stringify({...activeEvent(s),level:4})))
})
test("Сохранение героя, его восстановление и отказ от испорченных записей",()=>{
 const s=sessionFor(),p=s.team.roster[1],record=individual(p,s.team.year)
 const v=readIndividual(record)
 assert.deepEqual(p,v.hero)
 assert.throws(()=>installIndividual(s,record,"add"))
 const newer=installIndividual(s,record,"own")
 assert.deepEqual(newer.team.roster[0],p)
 passYears(s.team,12)
 const next=individual(s.team.roster[3],s.team.year)
 assert.throws(()=>installIndividual(newer,next,"add"))
 for(const patch of [{focus:"Z"},{talent:"да"},{equipment:["relic","relic"]},{stats:{power:9}},{spells:["V2"]},{birth:9999},{id:"constructor"},{xp:{G:-1}}]){
  const broken=clone(s)
  Object.assign(broken.team.roster[1],patch)
  assert.throws(()=>openSession(serialize(broken)))
 }
})
test("Варианты Дары сопоставимы по годам и посадочным местам",()=>{
 const rows=rescueTrials()
 assert.equal(rows.length,12)
 const u=startState()
 for(const x of rows){
  const t=rescueParty(x.setup)
  assert.equal(t.roster.length,5)
  assert(t.roster.every(h=>h.years===23))
  const s=sessionFor(t),r=simulate(s)
  assert.deepEqual(openSession(serialize(s)),s)
  u.daraRows.push({...r,members:"пятеро",method:"опыт"})
 }
 markup(daraView(sessionFor(),u))
})

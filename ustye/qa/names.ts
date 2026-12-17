import assert from 'node:assert/strict'
import { NAMES_BASE, NAMES_PEOPLE, NAMES_TINT, RESERVED_NAMES } from '../../src/data/names'
import { gear, person, practice, team } from '../sim/core'
import { folk, roster } from '../sim/data'
import { bagOf, castIds, defaultSignature, otherSignature, rollNames, roots } from '../sim/heritage'
import { crowdedPair, fieldDelay, homeForecast, restAtHome, strain } from '../sim/strain'
import { defaults, newSeason } from '../sim/new'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { numbers, preview } from '../sim/forecast'
import { homeStory } from '../sim/settlers'
import { work } from '../sim/town'
import { sampleWin } from './sample-wins'

const varieties=Array.from({length:35},()=>new Set<string>())
let marks=0
for(let n=0;n<2000;n++){
  const start={...defaults,seed:'Имена '+n}
  const generated=rollNames(start)
  assert.deepEqual(rollNames(start),generated)
  const list=Object.values(generated)
  assert.equal(new Set(list).size,castIds.length)
  assert.ok(!list.includes(start.name))
  assert.ok(!list.some(k=>RESERVED_NAMES.includes(k)))
  for(const id of castIds){
    const who=generated[id]
    assert.ok(bagOf(id,start.seed).includes(who),id+' · '+who)
    if(roots[id].fixed)assert.equal(roots[id].fixed,who)
    varieties[id].add(who)
  }
  assert.ok(NAMES_PEOPLE.forest.f.includes(generated[13])&&generated[13]!==generated[19])
  assert.ok(NAMES_BASE.f.includes(generated[30]))
  if(NAMES_TINT.f.includes(generated[24]))marks++
}
assert.ok(marks>1100&&marks<1300)
assert.equal(castIds.length,33)
for(const id of castIds){
  if(roots[id].fixed)assert.equal(varieties[id].size,1)
  else assert.ok(varieties[id].size>=12,id+' only '+varieties[id].size)
}
assert.equal(roster.length,22)
assert.ok(roster.every(p=>roots[p.id]&&roots[p.id].kind!=='tull'))
assert.ok(folk(19).age>100)
for(const portrait of [8,9]){
  const start={...defaults,portrait,name:defaultSignature(portrait)}
  const bag=NAMES_BASE[portrait===8?'m':'f']
  assert.ok(bag.includes(start.name))
  const names=Object.values(rollNames(start))
  for(let n=0;n<90;n++){
    const name=otherSignature(start,n)
    assert.ok(bag.includes(name)&&!names.includes(name)&&name!==start.name)
  }
}
const s=newSeason(),g=team(s,0)
const ids=[13,14]
assert.deepEqual(crowdedPair(s,ids),[14,13])
const dry=()=>numbers(s,g,ids,2,'seek').lines
assert.ok(dry().some(x=>x.why.includes('слишком близко')&&x.add[1]===-1))
assert.ok(dry().some(x=>x.why.startsWith('Сайвэ')&&x.add[0]===1))
s.routes[2].weather='mist'
assert.ok(dry().some(x=>x.why.startsWith('Гномы')&&x.add[1]===1))
const withCord=act(s,'equip.3.0')
assert.equal(gear(withCord,g)[0].good,'cloak')
assert.ok(!numbers(withCord,g,ids,2,'seek').lines.some(x=>x.why.includes('слишком близко')))
practice(s,ids,2)
assert.deepEqual(crowdedPair(s,ids),[])
assert.ok(!dry().some(x=>x.why.includes('слишком близко')))
assert.deepEqual(crowdedPair(s,[14,30]),[])
s.t=1
s.routes[2].since=1
const kin=(lead:number)=>numbers(s,{...g,lead},g.members,2,'work')
assert.ok(kin(1).lines.some(x=>x.why.includes('чует сдвиг')))
assert.ok(!kin(0).lines.some(x=>x.why.includes('чует сдвиг')))
const base=preview(s,g).job
const trip=(id:number)=>strain(s,base,person(s,id),6,true)
assert.equal(trip(1).pull,5)
assert.equal(trip(3).pull,3)
assert.equal(trip(0).pull,4)
assert.equal(trip(2).pull,5)
assert.equal(trip(14).fatigue,3)
assert.equal(fieldDelay(s,3),1)
assert.equal(fieldDelay(act(s,'build.clinic'),3),0)
assert.equal(strain(s,{...base,supply:['seal']},person(s,1),6,true).pull,3)
assert.equal(strain(s,{...base,order:'light'},person(s,14),6,true).fatigue,2)
const forge=newSeason()
work(forge,'forge',15)
const two=applyPlan(forge,['buy.iron.store','buy.rope.store'])
assert.ok(two.kit.at(-2)!.source.includes(two.names[15]))
assert.ok(two.kit.at(-1)!.source.includes(two.names[32]))
for(let n=0;n<4;n++){
  const r=sampleWin(n)
  const again=play(parseRun(JSON.stringify(r)))
  assert.deepEqual(again.names,rollNames(r.start))
  for(const p of again.folks)assert.ok(!homeStory(again,p.id).includes('{'))
  assert.ok(!JSON.stringify(again).includes('{имя}'))
  assert.equal(again.end,'won')
  for(const t of again.tales)assert.deepEqual(t.strain.map(x=>x.id),t.people)
}
for(let n=0;n<36;n++){
  const start=newSeason({...defaults,seed:'Ожидание-'+n})
  const prepare=applyPlan(start,['build.clinic','reply.milen.ward','equip.1.0','equip.2.0','equip.3.0','order.0.2.work'])
  const prediction=homeForecast(prepare,preview(prepare,team(prepare,0)),3)
  const returned=finish(prepare)
  assert.deepEqual(restAtHome(returned),{pull:0,fatigue:0})
  for(const x of prediction){
    const p=person(returned,x.p.id)
    assert.equal(p.fatigue,x.fatigue)
    assert.ok(p.pull>=x.light&&p.pull<=x.heavy)
  }
}
console.log('Имена · 2 000 осеней × 33 записи · местный оттенок',marks+'/2000 · уникальность, цепочка имён, соседство, сдвиг, тяга, отдых и клеймо мастера')

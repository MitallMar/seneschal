import assert from 'node:assert/strict'
import { act, play, parseRun, finish } from '../sim/game'
import { pending } from '../sim/stories'
import { legacy } from '../sim/epilogue'
import { person, party, meetLeft } from '../sim/core'
import { makeJob } from '../sim/forecast'
import { rescuePower } from '../sim/travel'
import { resident } from '../sim/settlers'
import { bertTeaches, lessonGain, lessonPrice } from '../sim/people'
import { simulate } from './play'

const {run}=simulate('Холодная','risky')
const start={...run,turns:run.turns.slice(0,7)}
const s=play(start)
const bert=(q:typeof s)=>person(q,18)
assert.ok(pending(s).some(m=>m.id==='bert'))
assert.ok(bert(s).stake)
const taught=act(s,'reply.bert.teach'),watch=act(s,'reply.bert.watch'),later=act(s,'reply.bert.winter')
assert.equal(bert(taught).status,'retired')
assert.equal(bert(watch).status,'retired')
assert.ok(resident(bert(taught)))
assert.ok(resident(bert(watch)))
assert.equal(bert(later).status,'hired')
assert.equal(party(taught,18),undefined)
assert.equal(party(watch,16)!.members.length,party(later,16)!.members.length-1)
assert.equal(taught.exits,s.exits)
assert.equal(taught.trust.free,s.trust.free+3)
assert.equal(lessonGain(taught),lessonGain(later)+2)
assert.ok(bertTeaches(taught))
assert.equal(lessonPrice(taught),0)
const q=act(taught,'tutor.12.2')
assert.ok(!bertTeaches(q))
assert.equal(meetLeft(q),meetLeft(s))
assert.equal(q.cash,s.cash)
assert.equal(lessonPrice(q),3)
assert.ok(bertTeaches(finish(q)))
const v=finish(watch),n=finish(later)
const fakeSearch=(state:typeof s)=>{
  const g=state.teams[0]
  g.missing={route:7,extra:0,trouble:'',patient:g.members[0]} as NonNullable<typeof g.missing>
  return rescuePower(state,g).value
}
const job=(state:typeof s)=>makeJob(state,{...state.teams[0],route:7,order:'light',backup:true})
assert.equal(job(v).forecast[1],job(n).forecast[1]+1)
assert.equal(fakeSearch(v),fakeSearch(n)+3)
assert.throws(()=>act(s,'reply.bert.invalid'))
assert.throws(()=>act(taught,'reply.bert.winter'))
assert.ok(legacy(finish(finish(q))).portraits.some(x=>x.id===18))
const noYard=play({...simulate('Холодная','quick').run,turns:simulate('Холодная','quick').run.turns.slice(0,7)})
assert.throws(()=>act(noYard,'reply.bert.teach'),/учебный двор/)
const test={...start,draft:['reply.bert.teach','tutor.12.2']}
assert.deepEqual(play(parseRun(JSON.stringify(test))),q)
console.log('Берт · три ответа, состав, вклад, новый наставник, защита, поиск, эпилог и повтор')

import assert from 'node:assert/strict'
import { act, play, parseRun, finish } from '../sim/game'
import { newSeason } from '../sim/new'
import { compare } from '../sim/compare'
import { preview } from '../sim/forecast'
import { freeDay } from '../sim/master'
import { bond, person, sum, xpNeed } from '../sim/core'
import { simulate } from './play'

const {run}=simulate('Холодная','risky')
const at=(t:number)=>({...run,turns:run.turns.slice(0,t),draft:run.turns[t]})
const ready=(t:number)=>play(at(t))
assert.throws(()=>act(newSeason(),'day.ink.3'))
const s=ready(4),diff=(q:typeof s)=>preview(q,q.teams[0]).clear
const kit=(q:typeof s)=>q.kit.find(a=>a.id===4)!
assert.throws(()=>act(s,'day.ink.7')) // Dirr already pinned this route
assert.throws(()=>act(s,'day.other.0'))
const better=act(s,'day.craft.4')
assert.equal(kit(better).quality,kit(s).quality+1)
assert.equal(kit(better).max,kit(s).max+1)
assert.equal(kit(better).left,kit(s).left+1)
assert.equal(s.cash,better.cash)
assert.equal(s.master.sessions,better.master.sessions)
assert.ok(diff(better)>diff(s))
assert.ok(compare(s,s.teams[0]).list.some(x=>x.commands[0]==='day.craft.4'&&x.view.clear===diff(better)))
assert.throws(()=>act(better,'day.word.0'))
const later=finish(better)
assert.equal(freeDay(later),false)
assert.equal(freeDay(finish(later)),true)
assert.throws(()=>act(ready(5),'day.craft.4')) // away
const gathering=act(s,'day.word.0')
assert.equal(bond(gathering,0,2),bond(s,0,2)+1)
assert.ok(person(gathering,0).mood>=person(s,0).mood)
const winter=ready(6),anchored=act(winter,'day.ink.7')
const a=finish(winter),b=finish(anchored)
assert.notEqual(a.routes[7].weather,winter.routes[7].weather)
assert.equal(b.routes[7].weather,winter.routes[7].weather)
assert.ok(b.routes[7].permanent)
assert.deepEqual(b.teams[0].active!.signs,[winter.routes[7].weather])
assert.ok(a.teams[0].active!.signs.length>1)
const replay=at(6)
replay.draft=[...replay.draft,'day.ink.7']
assert.deepEqual(play(parseRun(JSON.stringify(replay))),anchored)
const m=b.master
assert.equal(sum(m.history.map(x=>x.value)),m.xp+sum(Array.from({length:m.level-1},(_,i)=>xpNeed(i+1))))
console.log('Личные дни · качество',diff(s),'→',diff(better),'· закреплённый путь',diff(winter),'→',diff(anchored),'· журнал опыта',sum(m.history.map(x=>x.value)))

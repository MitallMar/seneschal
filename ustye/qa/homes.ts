import assert from 'node:assert/strict'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { newSeason } from '../sim/new'
import { person, team } from '../sim/core'
import { addresses, openHouse, privateBeds, reserveMoney, saleIssue, searchLight } from '../sim/homes'
import { openStory } from '../sim/scenarios'
import { patience, quitTeam } from '../sim/people'
import { funds } from '../sim/wallets'
import { pivots } from '../sim/revisit'
import { rescuePower } from '../sim/travel'
import { roomCount } from '../sim/town'
import { simulate } from './play'

const q=openStory(0),start=play(q)
assert.throws(()=>act(newSeason(),'home.orchard.0'))
assert.throws(()=>act(start,'home.garden.0'))
assert.throws(()=>act(start,'home.shutters.0'))
assert.throws(()=>act(start,'home.oven.5'))
assert.throws(()=>act(start,'home.orchard.1'))
const a=act(start,'home.orchard.0')
assert.equal(a.cash,start.cash)
assert.equal(person(a,0).money,person(start,0).money-104)
assert.ok(person(a,0).money>=reserveMoney)
assert.equal(privateBeds(a),1)
assert.equal(roomCount(a),roomCount(start)+3)
assert.equal(patience(a,person(a,0)).limit,patience(start,person(start,0)).limit+1)
assert.throws(()=>act(a,'home.shutters.5'))
const b=finish(a)
assert.equal(b.transfers.filter(x=>x.use==='bed'&&x.id===0&&x.turn===3).length,0)
assert.throws(()=>act(b,'home.orchard.5'))
assert.throws(()=>act(b,'home.shutters.0'))
const c=act(b,'home.shutters.5')
assert.ok(finish(c).homes[1].help.some(r=>r.text.includes('Жилые дворы')))
const exit=structuredClone(c)
quitTeam(exit,team(exit,1),'Разошлись.')
assert.equal(openHouse(exit,'shutters'),undefined)
assert.equal(exit.homes.length,2)
assert.equal(privateBeds(exit),1)
const later=play(openStory(2))
const lamp=act(later,'home.lantern.5')
assert.equal(searchLight(lamp),2)
assert.equal(rescuePower(lamp,team(lamp,0)).value,rescuePower(later,team(later,0)).value+2)
assert.equal(person(finish(later),0).status,'dead')
const delayed=finish(lamp)
assert.equal(person(delayed,0).injured,4)
assert.equal(delayed.homes[0].help.length,1)
const warmed=finish(act(delayed,'home.oven.10'))
assert.equal(person(warmed,0).injured,person(finish(delayed),0).injured-1)
assert.equal(warmed.homes[1].help.length,1)
const plan=[['home.orchard.0'],['home.shutters.5'],['keep.0'],['home.oven.10'],['home.lantern.3'],[]]
const history={...q,turns:[...q.turns,...plan]}
let best=start
for(const commands of plan)best=finish(applyPlan(best,commands))
assert.equal(best.end,'won')
assert.equal(best.collected,216)
assert.equal(privateBeds(best),4)
assert.equal(funds(best).housing,564)
assert.ok(addresses.every(k=>openHouse(best,k)))
assert.deepEqual(play(parseRun(JSON.stringify(history))),best)
assert.ok(pivots(history,3)[0].choices.includes('home.orchard.5'))
const other=play({...history,turns:history.turns.map((list,i)=>i===5?[]:list)})
assert.equal(other.homes.length,4)
assert.equal(privateBeds(other),3)
assert.equal(openHouse(other,'orchard'),undefined)
for(const style of ['town','league'] as const){
  const r=simulate('Холодная',style).run
  const scene=play({...r,turns:r.turns.slice(0,4),draft:[]})
  const id=scene.bid!.id
  assert.ok(!saleIssue(scene,'orchard',person(scene,id)))
  const leaves=finish(finish(scene)),retained=finish(finish(act(scene,'home.orchard.'+id)))
  assert.equal(leaves.bid?.result,'left')
  assert.equal(retained.bid?.result,'stay')
}
console.log('Четыре частных двора · уплачено 564 личных, сезон выигран при 216. Удержание, пустой дом, койки, спасение и восстановление.')

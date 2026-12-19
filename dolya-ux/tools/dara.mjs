// Проверка предлагаемой границы пяти лабораторий по одному событию. Внешние модули только читаются.
// Параметр — родительская папка с локальными рабочими копиями u19-*. Состояния одноразовые в памяти.
import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
import {resolve} from 'node:path'
import {pathToFileURL} from 'node:url'

if (!process.argv[2]) throw Error('Укажите корень опытов Устья')
const file = (lab, rel) => resolve(process.argv[2], 'u19-' + lab, 'src', rel)
const get = (lab, rel) => import(pathToFileURL(file(lab, rel)))
const W = await get('world', 'expedition-lab/society/dara.mjs')
const classes = rel => get('classes', 'dolya/classes-lab/stage2/' + rel)
const C = await classes('cases.mjs')
const F = await classes('field.mjs')
const H = await classes('heroes.mjs')
const D = await get('depth', 'depth-lab/stage2/rescue.mjs')
const {lab: M} = await get('charts', 'chart-lab/stage2/lib.mjs')
const {default: S} = await get('prologue', 'dolya/prologue-lab/life/signal.cjs')
const r = JSON.parse(readFileSync(file('prologue', 'dolya/prologue-lab/life/message.json'), 'utf8'))
for (const other of [W.request, (await classes('world.mjs')).dararequest, D.request, M.REQUEST])
  assert.deepEqual(other, r)
const id = r.event_id, at = r.delivered_at_s, post = r.delivered_at_place, h = 3600
const cutoff = r.observed_at_s + W.incident.stock_s
const wait = W.incident.stock_s / h
assert.equal(wait, 18)
assert.equal(cutoff, 43*h)
assert.equal(C.parseDara(r).age, 5*h)
assert.equal(C.parseDara(r).late, 6*h)

// №07 получает просьбу в нужной точке. Решение и прибытие — разные записи.
assert.equal(S.hear(r, at-1, post), null)
assert.equal(S.hear(r, at, 'city'), null)
assert.deepEqual(S.hear(r, at, post), r)
assert.throws(() => S.decide(r, 'help', at-1, post))
const intent = S.decide(r, 'help', at, post)
assert.equal(intent.arrived_at_s, null)
const decline = S.decide(r, 'decline', at, post)
assert.throws(() => S.arrival(decline, id, at+1))
const silent = W.timeline(r, {...W.incident, relay:false})
assert.equal(W.playerView(silent, at).mail.length, 0)
assert.equal(S.hear(null, at, post), null)

function assist(decision, time) {
  assert.equal(decision.event_id, id)
  assert(time > decision.decided_at_s)
  return S.arrival(decision, id, time)
}
assert.throws(() => assist(intent, at))

// Одна проверка права на зачёт. Мир №03 здесь отвечает только за то, кто застал группу у развилки.
// Шестичасовой срок карты измеряет вынос на пост. У №05 берём только факт встречи и поднятия носилок.
function confirm(decision, world, health, path) {
  const fact = world.result
  assert.equal(decision.event_id, id)
  assert.equal(fact.event_id, id)
  assert.deepEqual(world.decision, decision)
  if (fact.outcome !== 'player_rescue') {
    assert(['patrol_rescue','withdrawal_with_injury'].includes(fact.outcome))
    return {event:id, contact:false, onPost:false, learn:false, actor:fact.outcome === 'patrol_rescue' ? 'патруль':'сами',
      news:world.learned_at_s}
  }
  assert.equal(decision.choice, 'help')
  assert.equal(decision.arrived_at_s, fact.resolved_at_s)
  assert.deepEqual(health.event, r)
  assert.deepEqual(health.decision, decision)
  assert.equal(health.result.event_id,id)
  assert.deepEqual(path.choice, decision)
  assert.equal(path.resolution.event_id,id)
  assert(path.resolution.resolved_at_s > fact.resolved_at_s)
  const atContact = health.log.filter(z => z.at_s === fact.resolved_at_s)
  assert(atContact.some(z => z.kind === 'contact' && z.who.includes('gart')))
  // При нехватке рук пример №06 остаётся планом. Не читаем, чем кончится весь подъём через много дней.
  const possible = atContact.some(z => z.kind === 'litter' && z.who.includes('gart'))
  const outcome = path.resolution.outcome
  assert(['evacuated','late_evacuation'].includes(outcome))
  const onPost = possible && path.location === post
  return {event:id, actor:'игрок', contact:true, onPost, learn:onPost,
    onTime:onPost && outcome === 'evacuated',
    news:onPost ? path.resolution.resolved_at_s : null}
}

function story(confirmed, time) {
  if (confirmed.news === null || time < confirmed.news) return null
  return {
    'патруль':'Людей Дары вывел дозор. Выручать их больше не нужно.',
    'сами':'Дара ушла в обход с раненым. С поста пришло подтверждение.',
    'игрок': confirmed.onTime ? 'Мы вывели раненого к посту в срок.' : 'Мы вывели раненого. К сроку на посту не успели.'
  }[confirmed.actor]
}
function signOff(team, work, result, time) {
  assert.equal(work.id, result.event)
  if (!result.learn || !result.onPost || !story(result,time)) return false
  return F.settle(team, work, {confirmed:true, rescued:true, paid:false})
}

function route(scout) {
  let s = M.newLab({scenario:'dara', world:'A', window:6*h})
  const step = (...cmd) => { s = M.command(s,'dara',...cmd) }
  step('help')
  assert.deepEqual(s.dara.choice,intent)
  if (scout) {
    step('scout','short')
    step('receive')
  }
  step('travel','relay')
  const decision = assist(intent,s.dara.choice.arrived_at_s)
  assert.deepEqual(decision,s.dara.choice)
  step('travel','relay')
  return s.dara
}
const summary = []
for (const [scout, enough] of [[false,true],[true,true],[false,false]]) {
  const team=C.sampleTeam()
  const plan=F.runEvent(team,C.eventInput('dara',1847,null,r))
  assert.equal(plan.status,'ready')
  assert.equal(F.receipt(plan).contact_confirmed,false)
  assert.equal(team.fame.rescue,0)
  const path=route(scout)
  const decision=path.choice
  const world=W.timeline(r,W.incident,decision)
  const health=D.rescue(r,decision,{holdH:wait,...(enough ? {} : {helpers:1,drop:false})})
  const t=confirm(decision,world,health,path)
  const changedLater={...health, result:{...health.result,outcome:'other'},
    log:[...health.log.filter(z => z.at_s<=path.now),{at_s:path.now+1,kind:'litter',who:['gart']}]}
  assert.deepEqual(t,confirm(decision,world,changedLater,path))
  assert.equal(t.contact,true)
  assert.equal(t.onPost,enough)
  assert.equal(t.onTime,!scout && enough)
  assert.equal(path.deadline-path.now,scout ? -2700 : 900)
  if (!enough) assert.equal(health.reason,'hands')
  assert(!story(t,path.now-1))
  assert(!signOff(team,plan,t,path.now-1))
  assert.equal(signOff(team,plan,t,path.now),enough)
  const restored=H.loadTeam(H.saveTeam(team))
  assert(!signOff(restored,plan,t,path.now+1))
  assert.deepEqual(restored,team)
  assert.equal(team.fame.rescue,+enough)
  assert.equal(team.fame.contracts,0)
  assert.throws(()=>confirm(decline,world,health,path))
  assert.throws(()=>confirm(decline,{...world,decision:decline},health,path))
  assert.throws(()=>confirm(decision,world,health,{...path,resolution:{...path.resolution,event_id:'other'}}))
  summary.push({scout,enough,work:plan.seconds,arrival:decision.arrived_at_s,post:t.news,merit:team.fame.rescue,
    line:story(t,path.now) ?? 'Нужны ещё руки. Вынос не подтверждён.'})
}

// До сообщения исход не выдаётся. Игрок может застать людей на границе срока.
// Одинаковое время не даёт победы над патрулём. Молчание не создаёт заслуги.
for (const [choice,time,patrol,actor] of [
  ['help',cutoff,false,'игрок'],['help',cutoff+1,false,'сами'],
  ['help',39*h,true,'патруль'],['decline',null,false,'сами'],['ignore',null,true,'патруль']
]) {
  const promise=S.decide(r,choice,31*h,post)
  const d=time ? assist(promise,time) : promise
  const world=W.timeline(r,{...W.incident,patrol},d)
  const health=D.rescue(r,d,{holdH:wait})
  if (!patrol) assert.equal(health.encounter,actor==='игрок')
  if (actor==='игрок'){
    assert.equal(world.result.outcome,'player_rescue')
    assert.equal(world.result.resolved_at_s,cutoff)
    continue
  }
  const t=confirm(d,world,health,null)
  assert.equal(t.actor,actor)
  assert(!t.learn && !story(t,t.news-1))
  assert(story(t,t.news))
  assert.equal(t.news,(patrol?47:61)*h)
}
console.table(summary)
console.log('PASS 5 requests · 3 handovers · 5 boundary cases · no duplicate awards')

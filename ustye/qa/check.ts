import assert from 'node:assert/strict'
import type { State } from '../sim/types'
import { act, applyPlan, finish, parseRun, play } from '../sim/game'
import { crews, deposit, person, pressure, sum, team, xpNeed } from '../sim/core'
import { defaults, newSeason } from '../sim/new'
import { siteName, junction, survey } from '../sim/maze'
import { preview, actual, demandAt } from '../sim/forecast'
import { ledger, lineUp, rescuePower } from '../sim/travel'
import { supply, work, roomCount } from '../sim/town'
import { xpWork } from '../sim/shops'
import { options } from '../sim/people'
import { simulate, styles } from './play'

export function invariant(s:State){
  const money=s.trades
  assert.equal(pressure(s).cash+sum(money.map(x=>x.amount)),s.cash,'cash')
  const gross=sum(money.map(x=>x.gross))
  assert.equal(s.collected*25,gross,'dues')
  assert.equal(s.toll*5,gross,'toll')
  assert.equal(sum(money.filter(x=>x.account==='take').map(x=>x.amount))*100,gross*6,'office')
  assert.ok(money.every(x=>Number.isSafeInteger(x.amount)&&x.gross%50===0&&x.gross>=0))
  assert.ok(s.debt>=0&&s.t<=9&&s.t>=0&&s.master.points>=0)
  assert.equal(s.t,s.reports.length)
  const m=s.master
  assert.equal(m.points+m.ink+m.word+m.craft,m.level)
  assert.equal(sum(m.history.map(x=>x.value)),m.xp+sum(Array.from({length:m.level-1},(_,i)=>xpNeed(i+1))))
  assert.equal(m.days.length,new Set(m.days.map(x=>Math.floor(x.turn/3))).size)
  if(s.end==='won')assert.ok(s.t===9&&s.collected>=s.quota&&!s.debt)
  const ids=crews(s).flatMap(g=>g.members)
  assert.equal(new Set(ids).size,ids.length,'duplicate person')
  for(const g of crews(s)){
    assert.ok(g.members.length&&g.members.length<=8&&g.members.includes(g.lead))
    assert.ok(!g.active||g.active.due===s.t||Boolean(s.end))
    if(g.active)for(const id of g.active.members)assert.ok(g.members.includes(id))
    if(g.missing)assert.ok(g.members.includes(g.missing.patient))
    assert.ok(s.routes[g.route].reveal)
  }
  for(const p of s.folks){
    assert.equal(p.status==='hired',ids.includes(p.id),'status '+p.id)
    assert.ok(p.money>=0&&p.xp>=0&&p.level<=8&&p.level>0&&p.condition>=0&&p.condition<=5&&p.injured>=0)
    assert.ok(p.mood>=0&&p.mood<=100)
  }
  for(const x of s.kit){
    assert.ok(x.left>0&&x.left<=x.max)
    if(x.owner!==null)assert.ok(!team(s,x.owner).gone)
  }
  for(const w of Object.values(s.street)){
    assert.ok(w.level>=0&&w.level<=5&&(!w.level||w.level===5||w.xp<xpWork[w.level]))
    assert.ok(w.earned>=0&&w.used>=0)
  }
  assert.ok(s.routes.every(p=>p.richness>=0&&p.richness<=3))
  assert.ok(!JSON.stringify(s).includes('undefined'))
  for(const x of Object.values(s.trust))assert.ok(Number.isInteger(x)&&x>=0&&x<=100)
}
export function forecasts(s:State){
  const list=lineUp(s)
  const before=structuredClone(s)
  let cases=0
  for(const r of list){
    const {view:p}=r
    if(p.stop||p.hold)continue
    for(const trial of p.trials){
      assert.ok(trial.harvest%50===0&&trial.harvest>=0)
      assert.ok(Number.isFinite(trial.gap))
      assert.ok(p.worst<=trial.harvest&&trial.harvest<=p.best)
      cases++
    }
    if(!r.due)continue
    const test=actual(s,p.job)
    assert.ok(p.trials.some(x=>x.climate===test.climate&&x.danger.code===test.danger.code&&x.kind===test.kind&&x.harvest===test.harvest))
  }
  assert.deepEqual(s,before,'preview must be pure')
  const range=ledger(s,list)
  const next=finish(s)
  const returns=next.tales.filter(x=>x.turn===s.t)
  for(const r of list.filter(x=>x.due)){
    const tale=returns.find(x=>x.team===r.g.id)!
    const o=actual(s,r.view.job)
    assert.equal(tale.result.danger.code,o.danger.code)
    assert.equal(tale.result.kind,o.kind)
    assert.deepEqual(tale.need,demandAt(r.view.job,o.climate))
  }
  const real=sum(returns.map(a=>a.gross))
  assert.ok(range.low<=real&&real<=range.high,'forecast '+[range.low,real,range.high])
  assert.ok(range.dist.curve.some(q=>q.volume===real&&q.probability>0),'return must have nonzero probability')
  assert.ok(Math.abs(sum(range.dist.curve.map(q=>q.probability))-1)<1e-8,'enumeration')
  invariant(next)
  return {next,cases}
}

function examples(){
  const s=newSeason(),g=s.teams[0]
  assert.equal(pressure(s).cash,s.cash)
  assert.equal(roomCount(s),8)
  const copy=structuredClone(s)
  assert.throws(()=>act(s,'order.1.0.work'))
  assert.throws(()=>act(s,'build.inn'))
  assert.throws(()=>act(s,'loan.-1'))
  assert.throws(()=>act(s,'focus.2.3'))
  assert.throws(()=>act(s,'order.0.7.work'))
  assert.throws(()=>act(s,'move.10.0'))
  assert.throws(()=>act(s,'buy.cloak.1'))
  assert.throws(()=>applyPlan(s,['build.lab','build.loom','build.bath']))
  assert.deepEqual(copy,s)
  const shy=act(s,'order.0.3.work')
  assert.match(preview(shy,shy.teams[0]).stop,/путь/i)
  const ready=act(shy,'equip.3.0')
  assert.equal(preview(ready,ready.teams[0]).stop,'')
  const shop=act(s,'buy.iron.0')
  assert.equal(shop.street.forge.jobs,1)
  assert.throws(()=>act(shop,'buy.rope.store'))
  work(shop,'forge',8,3)
  const expert=act(shop,'path.forge.two')
  assert.ok(supply(expert,'iron').quality>supply(shop,'iron').quality)
  assert.equal(expert.kit.find(x=>x.good==='iron')!.quality,1,'old gear must stay unchanged')
  assert.equal(g.members.length,4)
  const bond=applyPlan(s,['hire.12','hire.14','form.12.14'])
  assert.deepEqual(bond.teams[2].members,[12,14])
  assert.equal(bond.master.sessions,1)
  const advance=act(s,'weight.now')
  assert.equal(deposit(advance),12)
  assert.equal(advance.cash,s.cash)
  const after=finish(advance)
  assert.equal(after.trades.filter(x=>x.turn===0&&x.account==='credit').length,0)
  invariant(after)
  const roof=finish(act(s,'reply.milen.school'))
  assert.equal(person(roof,2).injured,0)
  assert.equal(roomCount(roof),6)
  assert.equal(roomCount(act(roof,'reply.roof.father')),8)
  const not=finish(s)
  assert.equal(person(not,2).injured,2)
  assert.equal(roomCount(not),8)
  const way=newSeason()
  const fork=junction(way,4,3)
  assert.ok(fork.some(x=>!x.closed))
  assert.ok(siteName(7).includes('VI'))
  survey(way,3)
  assert.throws(()=>survey(way,3))
  const stuck=newSeason()
  stuck.teams[0].missing={turn:-1,route:7,patient:3,trouble:'Осыпь',extra:0}
  const rescue=act(stuck,'rescue.0.2')
  assert.ok(rescuePower(rescue,rescue.teams[0]).deficit<=0)
  assert.equal(person(finish(stuck),3).status,'dead')
  assert.equal(person(finish(rescue),3).status,'hired')
  assert.ok(options(s,person(s,0)).need)
  let failed=newSeason()
  while(!failed.end)failed=finish(failed)
  assert.equal(failed.end,'lost')
  assert.ok(failed.exits>0)
  assert.throws(()=>finish(failed))
  assert.throws(()=>parseRun('{"version":45}'))
}
function run(){
  examples()
  let cases=0,steps=0,n=0,success=0
  for(const style of styles)for(let k=0;k<Number(process.argv[2]||4);k++){
    const seed=k?'Караул-'+k:defaults.seed
    const sample=simulate(seed,style,(['charter','home','iron'] as const)[k%3],(['ink','word','craft'] as const)[k%3])
    const r=sample.run
    const json=JSON.stringify(r)
    const clean=parseRun(json)
    let s=newSeason(r.start)
    invariant(s)
    for(const cmds of r.turns){
      const planned=applyPlan(s,cmds)
      const f=forecasts(planned)
      s=f.next;cases+=f.cases;steps++
    }
    assert.deepEqual(play(clean),sample.s,'reload')
    assert.deepEqual(s,sample.s,'same commands must produce same season')
    n++;if(sample.won)success++
  }
  assert.ok(success>0&&success<n)
  console.log({campaigns:n,steps,forecasts:cases,success,loss:n-success})
  console.log('OK · receipts, orders, loss, rescue, requirements, forecast, saves and replay')
}
run()

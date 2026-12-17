// Automated managers read published forecasts only. No calling actual(), peeking at
// future cards or reloading a turn. Used for regression and range finding, not fun metrics.
import type { Cmd, Mode, Order, Origin, Plot, Run, Site, Tactic, Team } from '../sim/types'
import { defaults, newRun, newSeason } from '../sim/new'
import { act, finish } from '../sim/game'
import { bench, crews, freeCash, gear, idle, lit, meetLeft, onBooks, party, person, team } from '../sim/core'
import { eligible } from '../sim/crews'
import { bellFree, costLeft } from '../sim/plots'
import { chance, preview } from '../sim/forecast'
import { options } from '../sim/people'
import { soon, vacancy } from '../sim/town'
import { pending } from '../sim/stories'
import { atlas } from '../sim/maze'
import { completed } from '../sim/forecast'
export type Style = 'pass'|'depth'|'town'|'league'|'quick'|'risky'
export const styles:Style[]=['pass','quick','town','league','depth','risky']
export interface Variant { plot?:Plot; tactic?:Tactic }
export function simulate(seed:string,style:Style,mode:Mode='charter',origin:Origin='ink',log=false,variant:Variant={}){
  const init={...defaults,seed,origin,mode}
  const run:Run=newRun(init)
  let s=newSeason(init)
  const deep=style==='depth'||style==='risky', wild=style==='risky', fast=style==='quick'
  const town=style==='town'
  let moves=0
  function go(cmd:Cmd){
    try{
      s=act(s,cmd)
      run.draft.push(cmd);moves++
      return true
    }catch{ return false }
  }
  function growth(){
    if(variant.tactic)for(const g of crews(s))if(eligible(g)&&idle(g))go('method.'+g.id+'.'+variant.tactic)
    if(!s.master.talent&&s.master.level>=3)go('talent.'+(deep?'pilot':town?'trade':'coach'))
    const preferences=deep?['ink','craft','word']:town?['craft','ink','word']:['word','ink','craft']
    for(let n=0;n<10&&s.master.points;n++){
      const target=preferences.find(k=>s.master[k as Origin]<(n===0?2:4))||preferences.find(k=>s.master[k as Origin]<4)
      if(!target||!go('study.'+target))break
    }
    for(const w of Object.values(s.street))if(soon(w)){
      const opt=['inn','market','homes','yard','forge'].includes(w.id)?'two':'one'
      go('path.'+w.id+'.'+opt)
    }
  }
  function hire(){
    for(const id of [12,14,11,13,4]){
      if(id===4&&!deep||s.folks.filter(p=>p.status==='camp').length>=2)continue
      if(freeCash(s)<13||!meetLeft(s)&&!s.stamps.intake)continue
      if(person(s,id).status==='loose'&&onBooks(s).length<(style==='league'?13:9))go('hire.'+id)
    }
    const ids=bench(s).map(x=>x.id)
    if(ids.length>=2)go('form.'+ids.join('.'))
    else if(ids.length===1&&s.t>=4)go('move.'+ids[0]+'.0')
  }
  function construct(id:Site,reserve=8){
    if(!lit(s,id)&&meetLeft(s)&&freeCash(s)>=reserve+10)return go('build.'+id)
    return false
  }
  function economics(){
    if(variant.plot){
      if(s.t>=3&&s.t<=5&&!s.deed)go('plot.'+variant.plot)
      if(s.t===6&&s.deed&&s.deed.paid<0){
        if(freeCash(s)<costLeft(s,s.deed.plot)+10&&s.policy!=='normal')go('weight.normal')
        if(freeCash(s)<costLeft(s,s.deed.plot)+10)go('loan.15')
        go('deed')
      }
    }
    if(town)for(const id of ['forge','loom','lab'] as Site[]){
      if(lit(s,id)>=2&&!s.street[id].refining)go('refine.'+id)
    }
    if(s.t===0){
      construct('clinic')
      if(!go('reply.milen.ward'))go('reply.milen.home')
      if(style==='league')hire()
      else if(deep)construct('lab')
      else go('agree.moss')
    }
    if(s.t===1){
      if(style==='league')go('agree.bed')
      if(deep)go('agree.moss')
      if(deep||style==='league')go('reply.stall.franchise')
      else construct('bath')
    }
    if(s.t===2&&!fast&&!town)hire()
    if(s.t===3){
      if(!go('reply.levy.beds'))go('reply.levy.load')
      go('agree.load')
    }
    if(s.t===4&&deep)go('reply.map.leaf')
    if(s.t===6)go(deep?'agree.white':'agree.teams')
    if(s.t===7&&freeCash(s)>=16)go('reply.last.iron')
    for(const p of onBooks(s)){
      if(!meetLeft(s))break
      if(freeCash(s)<15)break
      const request=options(s,p)
      if(p.injured>=2||p.pull>=6)go('healer.'+p.id)
      if(p.wait>=2&&request.need&&p.id!==16){
        if(!lit(s,request.id))construct(request.id)
        else if(request.left<=1&&party(s,p.id)?.type!=='free')go('keep.'+p.id)
      }
    }
    if(!fast){
      construct('bath')
      if(!deep&&s.t<=3)hire()
      if(s.t>=2||style!=='league')construct('yard')
      construct('lab',deep?3:12)
      construct('loom',town?6:15)
    }
    if(style==='league'&&s.t===5)hire()
    if(freeCash(s)>=28&&s.policy!=='now')go('weight.now')
    if(freeCash(s)<12&&s.policy!=='normal')go('weight.normal')
    if(s.t>=6&&freeCash(s)<12&&s.debt<10)go('loan.10')
    if(s.t>=6&&freeCash(s)>12&&s.debt)go('repay.99')
  }
  function setup(id:number){
    const g=team(s,id)
    if(g.missing){if(!go('rescue.'+id+'.2'))go('rescue.'+id+'.1');return}
    if(g.active){
      const p=preview(s,g)
      const weak=p.trials.slice().sort((x,y)=>x.gap-y.gap)[0].weak
      if(p.clear<100&&(bellFree(s)||meetLeft(s)&&freeCash(s)>8))go('signal.'+id+'.'+weak)
      return
    }
    if(!idle(g)||g.type==='free')return
    if(town&&s.t>=3)return
    if(id===0||!fast&&freeCash(s)>=20){
      if(s.t===0)for(const x of s.kit.filter(x=>x.owner===null))go('equip.'+x.id+'.0')
      if(deep&&id===0||freeCash(s)>24){
        for(const [good,site] of [['seal','lab'],['cloak','loom'],['iron','forge'],['rope','forge']] as const){
          if(!lit(s,site)||!vacancy(s,site)||freeCash(s)<12)continue
          const equipped=gear(s,team(s,id))
          if(equipped.length<3&&!equipped.some(x=>x.good===good))go('buy.'+good+'.'+id)
        }
      }
    }
  }
  function destination(g:Team){
    if(!idle(g)||g.type==='free')return
    const id=g.id
    let best=-200,pick='order.'+id+'.0.rest'
    const push=wild?['press','work','light']:fast?['work','light']:['work','light','press','seek']
    const high=deep&&id===0
    for(const a of s.routes){
      if(!a.reveal)continue
      if(style==='town'&&a.id>=5)continue
      for(const order of push as Order[]){
        if(order==='press'&&g.type!=='house')continue
        const plan={...g,order,route:a.id}
        const p=preview(s,plan)
        if(p.stop||p.hold||p.job.fee>freeCash(s))continue
        const long=p.job.due>s.t
        let score=chance(s,p.job)/(long?2:1)-p.injured*(wild?.4:4)-p.risk*(wild?1:6)
        if(!wild&&order==='press')score-=25
        if(!s.routes[4].reveal&&a.id>=2)score+=45
        if(high&&a.id>=4&&p.clear>=55)score+=atlas[a.id].tier*40
        if(high&&a.id===7)score+=wild?320:100
        if(style==='town'&&s.t<2&&a.id===2)score+=105
        if(s.t===3&&a.id===4)score+=30
        if(score>best){best=score;pick='order.'+id+'.'+a.id+'.'+order}
      }
    }
    go(pick)
    const goal=team(s,id).route
    if(goal>=3&&(!fast||s.master.ink>=2)&&preview(s,team(s,id)).clear<100&&
      (s.master.ink>=2||freeCash(s)>10))go('survey.'+goal)
  }
  while(!s.end){
    if(style!=='pass'){
      growth();economics();growth()
      const groups=crews(s).map(g=>g.id)
      for(const i of groups)setup(i)
      for(const i of groups)destination(team(s,i))
      if(pending(s).some(x=>x.id==='tihon'))go('reply.tihon.equal')
      growth()
    }
    if(log)console.log(s.t,run.draft.join(' '),'·',s.collected,' / ',s.cash)
    try{s=finish(s)}
    catch(e){
      if(!(e as Error).message.startsWith('Запас на'))throw e
      go('weight.normal')
      for(const g of crews(s))if(idle(g)&&g.type!=='free'&&g.route>=4)go('order.'+g.id+'.1.work')
      s=finish(s)
    }
    if(log)console.log(s.tales.filter(x=>x.turn===s.t-1).map(x=>[x.team,x.route,x.result.kind,x.gross,x.swap]).flat().join(' '),
      '·',s.records.filter(x=>x.turn===s.t-1&&x.tone==='down').map(x=>x.title).join(', '))
    run.turns.push(run.draft);run.draft=[]
  }
  const route6=s.tales.filter(t=>t.route===7)
  const score=s.collected
  return {s,run,score,won:s.end==='won',reached:route6.filter(t=>completed(t.result)).length,tries:route6.length,moves}
}

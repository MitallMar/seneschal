import {seeds} from '../../dolya/economy05/design.mjs'
import {society,run} from './society.mjs'
import {YEAR,DAY,docked} from './common.mjs'
import {balance} from './audit.mjs'
import {createHash} from 'node:crypto'
import assert from 'node:assert/strict'
import {setTimeout as rest} from 'node:timers/promises'

const cases={
  base:{},near:{},switch:{},dry:{growth:0},freeSurvey:{growth:0,rotate:false},
  spring:{growth:0,renew:10*YEAR+DAY},quietSpring:{growth:0,renew:10*YEAR+DAY,exchange:false},
  rich:{growth:20},fixed:{fixed:true},single:{targets:1},noJobs:{jobs:false},
  noExchange:{exchange:false},noHelp:{mutual:false},noWorks:{settle:false},noWard:{ward:0},loss:{fatal:true}
}
const long=['base','near','switch','dry','spring','loss']
function hash(w){return createHash('sha256').update(JSON.stringify(w)).digest('hex')}
const sum=(list,k)=>list.reduce((s,a)=>s+(a[k]||0),0)
function summary(w,variant,years,window){
  const active=w.active.map(id=>w.groups[id])
  const veterans=w.people.filter(p=>p.beginner&&p.commanded!=null)
  const oldest=w.groups.slice(0,10)
  const summary={variant,years,seed:w.seed,hash:hash(w),events:w.seq,
    kg:sum(w.groups,'cargoG')/1000,value:sum(w.groups,'value'),
    open:active.length,city:active.filter(a=>a.phase==='jobs').length,
    employed:sum(active,'sizeAtStart'),members:active.reduce((s,a)=>s+a.members.length,0),
    available:w.pool.length,retired:w.people.filter(p=>p.state==='city').length,
    promoted:veterans.length,life:veterans.filter(p=>p.state==='city').length,
    pct:100*w.totals.empty/w.totals.return,working:active.filter(a=>!docked(a)).length,
    daysInTownJobs:w.groups.reduce((s,a)=>s+a.jobHours+(a.idle==null?0:w.t-a.idle),0)/DAY,
    outposts:w.sites.filter(s=>s.stage===4).length,peakPost:w.sites.filter(s=>s.peak===4).length,
    abandoned:w.sites.filter(s=>s.peak>=3&&s.stage===0).length,
    stock:w.sites.map(s=>s.stock),sites:w.sites.map(s=>s.taken),
    ...w.totals,issued:w.supplies.issued,spoiled:w.supplies.spoiled,
    origin:oldest.map(a=>({id:a.id,status:a.phase,job:a.job,first:a.firstPause,
      returns:a.returned,success:a.lastSuccess,resumed:a.revivals,merged:a.absorbed??null,
      closed:a.closed,everStopped:a.stops>0})),
    delay:w.times.firstTake!=null?w.times.firstTake-w.c.renew:null,
    seen:w.times.discovery!=null?w.times.discovery-w.c.renew:null,
    lastYear:window}
  return summary
}
function simulate(seed,variant){
  const w=society(seed,cases[variant]),rows=[]
  const years=long.includes(variant)?50:20
  for(let y=1;y<=years;y++){
    const before={...w.totals},grams=sum(w.groups,'cargoG')
    for(let i=0;i<12;i++){
      const n=variant==='near'?'all':variant==='switch'?[-1,'all',1,4,0,-1][i%6]:-1
      // Switch at an arbitrary point including during travel.
      if(variant==='switch'){
        run(w,17+i,-1)
        run(w,730-17-i,n)
      }else run(w,730,n)
      balance(w)
    }
    balance(w,true)
    if([3,10,20,50].includes(y)){
      const delta={kg:(sum(w.groups,'cargoG')-grams)/1000}
      for(const k of ['return','empty','depart','rescue','camp','contract','resume','wound'])delta[k]=(w.totals[k]||0)-(before[k]||0)
      rows.push(summary(w,variant,y,delta))
    }
  }
  return rows
}
for(const seed of seeds){
  const reference=new Map()
  for(const name in cases){
    if(process.argv[2]&&Number(process.argv[2])!==seed)continue
    for(const r of simulate(seed,name)){
      if(name==='base')reference.set(r.years,r.hash)
      if(name==='near'||name==='switch')assert.equal(reference.get(r.years),r.hash)
      console.log(JSON.stringify(r))
    }
    await rest(50)
  }
}

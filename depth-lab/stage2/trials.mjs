import * as B from "./body.mjs";
import * as P from "./plans.mjs";
import * as C from "./career.mjs";
import * as R from "./rescue.mjs";
const {D,H,inspect,person,provision,home,travel,round}=B;
const {route,forecast,mission,leg}=P;
export const seeds=[3417,1847,25,1729,2026,...Array.from({length:43},(_,i)=>20001+97*i)];
export const drives=["off","memory","legacy"];
export const yearMarks=[30,40,50];
export function careerSeries(chosen=seeds){
  const rows=[];
  for(const name of Object.keys(C.jobs))for(const seed of chosen)for(const drive of drives){
    let c=C.begin(name,seed,drive);
    for(const horizon of yearMarks){
      c=C.continueCareer(c,horizon);
      rows.push({...C.summary(c),horizon});
    }
  }
  return rows;
}
export function distribution(values){
  const v=values.slice().sort((x,y)=>x-y);
  return [10,50,90].map(p=>v[Math.round(p*(v.length-1)/100)]);
}
function total(rows,key){return rows.reduce((a,r)=>a+r[key],0);}
function sumBy(rows,f){return rows.reduce((a,r)=>a+f(r),0);}
function mean(rows,key){return round(total(rows,key)/rows.length);}
function describe(rows){
  const hist={};
  for(const r of rows)hist[r.reason??"active"]=(hist[r.reason??"active"]??0)+1;
  const stats={n:rows.length,reasons:hist};
  for(const key of ["trips","active","workH","deep","excess","forecast","sleep","need","wait","peakPull"]){
    stats[key]=distribution(rows.map(r=>r[key]));
  }
  for(const key of ["early","missing","stops","surprise","unrealized","requests","volunteer","pressure",
    "returns","restBroken","assisted","waves","events","saved","failedHelp"]){
    stats[key]=total(rows,key);
  }
  stats.sumTrips=total(rows,"trips");
  stats.sumExcess=total(rows,"excess");
  stats.sumForecast=total(rows,"forecast");
  return stats;
}
export function cohorts(rows){
  return yearMarks.flatMap(horizon=>Object.keys(C.jobs).flatMap(name=>drives.map(drive=>({
    horizon,name,drive,...describe(rows.filter(r=>r.horizon===horizon&&r.name===name&&r.drive===drive))
  }))));
}
export function matched(rows,horizon=50){
  return Object.keys(C.jobs).map(name=>{
    const f=rows.filter(r=>r.horizon===horizon && r.name===name);
    const group=drive=>f.filter(r=>r.drive===drive);
    const base=group("off");
    const diffs={name};
    for(const drive of ["memory","legacy"]){
      const pairs=group(drive).map(r=>{
        const b=base.find(v=>v.seed===r.seed);
        return {trips:r.trips-b.trips,excess:r.excess-b.excess,missing:r.missing-b.missing,active:r.active-b.active};
      });
      diffs[drive]={n:pairs.length,meanTrips:mean(pairs,"trips"),meanExcess:mean(pairs,"excess"),
        lost:total(pairs,"missing"),meanActive:mean(pairs,"active"),
        more:pairs.filter(r=>r.trips>0).length,fewer:pairs.filter(r=>r.trips<0).length,
        same:pairs.filter(r=>r.trips===0).length};
    }
    return diffs;
  });
}
// Matched opportunities and the same profile/gear. Two objectives and two
// captain policies. Greater depth is counted separately; no assumed prices.
export function strategies(chosen=seeds){
  const result=[];
  for(const style of ["near","regular","cautious","intense"]){
    const rows=[];
    for(const seed of chosen){
      const drive=style==="cautious"?"off":"memory";
      const calendar=(name,s,y,i)=>{
        const x=C.opportunity(name,s,y,i);
        return {...x,target:style==="near"?4:x.target,invited:style==="intense" || x.invited};
      };
      const a=C.continueCareer(C.begin("pro",seed,drive),50,null,calendar);
      rows.push(C.summary(a));
    }
    result.push({style,...describe(rows)});
  }
  return result;
}
const readiness=r=>r===null?null:round(r/D);
export function details(a){
  const v=inspect(a);
  return {poison:round(v.poison),tired:round(v.tired),wound:round(v.wound),adapt:v.adapt,
    pull:round(v.pull,1),legacy:round(v.legacyPull,1),sleep:round(v.poorSleep,1),
    load:round(v.load),control:round(v.coordination),work:round(v.work),fight:round(v.fight),
    walk:v.mobility,after:round(v.after),pending:round(v.pending),lasting:round(v.lasting),mark:v.mark,
    possible:v.possible,clear:v.clear,dead:v.dead};
}
export function profileTrial(p={},visits=0){
  const a=P.gart({history:visits,p});
  const b=home(a,6*D);
  const c=provision(a,{aidS:4*D}), healed=home(c,4*D,{care:"healer"});
  const plan=route(), model=provision(b,{wardS:14*D});
  const port=travel(person(p),[leg(2,7*D,"rush")],{preview:true});
  return {atHome:details(a),afterSix:details(b),afterHealer:details(healed),
    porter:round(inspect(port.state).fatigue),full:readiness(B.ready(a).clearS),
    ready:P.waitFor(a,plan),wish:P.desire(b).reason,repeat:round(forecast(model,plan).load)};
}
export function factors(){
  return [["base",{}],["lower resistance",{resistance:15}],["higher resistance",{resistance:85}],
    ["older",{age:61}],["orc",{folk:"orc"}],["issar",{folk:"issar"}],
    ["issar away",{folk:"issar",native:false}],["fitness",{fitness:85}],["talent",{talent:85}],
    ["sensitive",{sensitivity:170}],["trained",{},24]].map(([name,p,h])=>({name,...profileTrial(p,h)}));
}
// Four control routes are a training fixture, not a progression system.
export function lifeCourse(prefix=true){
  let s=person({age:20},{skill:50}),index=0;
  const rows=[];
  const point=(phase,level)=>{
    rows.push({index,timeD:round(s.core.time/D),phase,level,...details(s)});
  };
  const walk=(l,wait,phase)=>{
    const p=route(l),start=provision(s,{wardS:14*D});
    const site=travel(start,[...p.down,p.work]).state;
    s=site;index++;point("mine",l);
    const back=travel(s,p.back,{arrive:true});
    B.need(!back.stopped,"training fixture");
    s=back.state;point(phase,l);
    s=home(s,wait*D);point("rest",l);
  };
  if(prefix)for(const l of [1,3,4,6])walk(l,22,"training");
  for(let n=0;n<100;n++)walk(8,11,"dock");
  let previous=0;
  for(const t of [30,90,180,360,720,1080]){
    s=home(s,(t-previous)*D);previous=t;point("retired",0);
  }
  walk(8,11,"return");
  return rows;
}
// Surface alternatives use caller-supplied prices; the ledger is a quote only.
export const services={
  room:{},house:{bed:"house"},bunk:{bed:"bunk"},family:{family:true},food:{food:"rich"},
  poor:{food:"poor"},healer:{care:"healer"},temple:{care:"temple"},
  medicine:{care:"medicine"},elixir:{care:"elixir"},light:{work:"light"},heavy:{work:"heavy"}
};
export function household(dock,settings={},offer={}){
  const contract={cash:44,fee:0,daily:3,wage:0,obligation:21,due:10,...offer};
  for(const x of Object.values(contract))B.count(x,10000000);
  const v=inspect(dock), days=contract.due;
  B.count(days,90);
  let balance=contract.cash-contract.fee, worked=0,a=dock, first=null, gone=null;
  for(let d=0;d<days;d++){
    const current=inspect(a);
    const trade=settings.work;
    const canWork=trade==="light"?current.mobility!=="critical" && current.wound<=4 && current.poorSleep<72:
      trade==="heavy" && current.work>.8 && current.poorSleep<44;
    if(canWork){balance+=contract.wage;worked++;}
    balance-=contract.daily;
    a=home(a,D,{...settings,work:canWork?trade:"none"});
    const t=inspect(a);
    if(t.possible)first??=d+1;
    if(t.clear)gone??=d+1;
  }
  balance-=contract.obligation;
  const quote={cash:Math.max(0,balance),obligation:Math.max(0,-balance),dueInS:0,daily:contract.daily};
  const paid=contract.fee+contract.daily*days;
  return {start:details(dock),end:details(a),days,worked,balance,spent:paid,
    first:v.possible?0:first,clear:v.clear?0:gone,pressure:balance<0,
    motive:P.desire(a,{quote}).reason,manaUsed:round((v.manaS-a.core.manaS)/H),
    stockLeft:a.stock,after:a};
}
export function careGrid(){
  const price={room:0,house:4,bunk:0,family:0,food:4,poor:0,healer:16,temple:9,medicine:6,elixir:11};
  const rows=[];
  for(const wound of [0,12]){
    const dock=provision(B.injury(mission(person(),route()).state,wound*D),
      {aidS:10*D,medicineS:6*D,elixirS:4*D});
    for(const [name,settings] of Object.entries(services)){
      const quote={fee:price[name]??0,daily:name==="bunk"||name==="poor"?2:3,
        wage:name==="light"?2:name==="heavy"?4:0};
      const {after,start,...money}=household(dock,settings,quote);
      rows.push({wound,name,...money});
    }
  }
  return rows;
}
export function extreme(mode,days=16){
  const a=person({}, {}, {mode});
  const occupancies=[];
  let s=a;
  for(let d=1;d<=days;d++){
    const t=travel(s,[leg(8,D,"camp")]);
    s=t.state;occupancies.push({time:round(s.core.time/D),...details(s)});
    if(t.stopped)break;
  }
  // An external rescue convoy attempts a last short crossing via an
  // artificial direct link; only relevant to isolating post-exposure effects.
  const exit=s.dead?null:travel(s,[{...leg(1,H),role:"patient"}],{arrive:true});
  const follow=exit && !exit.stopped?[0,1,2,7,30,90,360,720].map(day=>
    ({day,...details(home(exit.state,day*D))})):[];
  return {mode,days,occupancies,evacuated:!!follow.length,follow};
}
export function earlySeries(days,max=16){
  const rows=[];
  let s=person();
  for(let i=1;i<=max;i++){
    const a=provision(s,{wardS:14*D});
    if(!inspect(a).possible){rows.push({i,order:"physical-veto",...details(a)});break;}
    const f=forecast(a,route()),r=mission(a,route(),{escort:true});
    rows.push({i,order:f.ok?"ok":"override",forecast:round(f.load),actual:round(r.peak),
      returned:r.returned,...details(r.state)});
    if(!r.returned)break;
    s=home(r.state,days*D);
  }
  return rows;
}

// Can a captain decide from a statement and a coarse examination alone?
// Evaluate separately against a known envelope and against an unforeseen delay.
export function blindTrial(){
  const stats={total:0,physicallyFit:0,allowed:0,selectedTarget:0,selectedNear:0,
    missedTarget:0,unsafeOrders:0,roundedOut:0,selfReportAttempts:0,
    selfReportOver:0,unfitRequests:0,unexpectedOver:0,unexpectedStops:0};
  for(const previous of [0,5,24])for(const sensitivity of [80,140]){
    const dock=P.gart({history:previous,p:{sensitivity}});
    for(let d=3;d<=13;d++)for(const protection of [0,9,14])for(const bias of [-2,0,2]){
      const a=provision(home(dock,d*D),{wardS:protection*D});
      const view=P.brief(a,{exam:{bias}});
      const action=P.blind(cloneVisible(view));
      const available=inspect(a).possible;
      stats.total++;
      if(!available){
        B.need(action==="wait","blind physical gate");
        if(P.desire(a).wants)stats.unfitRequests++;
        continue;
      }
      stats.physicallyFit++;
      const f=forecast(a,route());
      if(f.ok)stats.allowed++;
      if(action==="risk")stats.selectedTarget++;
      if(action==="short")stats.selectedNear++;
      if(f.ok && action!=="risk")stats.missedTarget++;
      if(f.load*100<view.target.range[0] || f.load*100>view.target.range[1])stats.roundedOut++;
      if(P.desire(a).wants){stats.selfReportAttempts++;if(!f.ok)stats.selfReportOver++;}
      if(action==="wait")continue;
      const plan=action==="short"?route(4):route();
      if(!forecast(a,plan).ok)stats.unsafeOrders++;
      const r=mission(a,plan,{delayS:3*D,escort:true});
      if(r.peak>1)stats.unexpectedOver++;
      if(r.interrupted)stats.unexpectedStops++;
    }
  }
  return stats;
}
function cloneVisible(v){return JSON.parse(JSON.stringify(v));}
export const forks=[
  ["typical","help",24,{}],["without-ward","help",24,{transferH:0}],
  ["late","help",96,{}],["silent","ignore",null,{}],["declined","decline",null,{}],
  ["never","help",null,{}],["carry","help",24,{helpers:1,drop:false}],
  ["drop","help",24,{helpers:1}],["scout","help",24,{split:true,path:"quick",ambush:true}],
  ["cut","help",24,{path:"quick",ambush:true}],["fast","help",24,{path:"quick"}],
  ["bleak","ignore",null,{holdH:360,mode:"fatal"}],
  ["solo","decline",null,{woundDays:9,bandage:true,self:true,carry:false}],
  ["no-aid","decline",null,{woundDays:9,bandage:false,self:true,carry:false}]
];
export function rescueCases(){
  return forks.map(([name,choice,h,options])=>{
    const {states,...result}=R.rescue(R.request,R.order(R.request,choice,h),options);
    return {name,options,...result};
  });
}
export function noSupport(chosen=seeds){
  return Object.keys(C.jobs).map(name=>{
    const calendar=(...args)=>({...C.opportunity(...args),support:null});
    return {name,...describe(chosen.map(seed=>C.summary(C.continueCareer(C.begin(name,seed,"memory"),50,null,calendar))))};
  });
}
// Discrete trade-off between protecting the patient now and retaining
// the ability to evacuate later. Each row replays both participants.
export function wardSweep(){
  return Array.from({length:97},(_,transferH)=>{
    const options={transferH};
    const sample=R.rescue(undefined,undefined,options);
    const {dara,gart}=sample.participants;
    const {last,lastSafe,firstUnsafe,over}=R.windowHours(undefined,options);
    return {transferH,last,lastSafe,firstUnsafe,over,at24:{dara:dara.peak,gart:gart.peak,
      max:Math.max(dara.peak,gart.peak),withinReserve:sample.withinReserve}};
  });
}
export function measures(rows,chosen=seeds){
  return {version:"depth.trials.2",seeds:chosen,cohorts:cohorts(rows),paired:matched(rows),strategies:strategies(chosen),unassisted:noSupport(chosen),
    factors:factors(),blind:blindTrial(),care:careGrid(),wards:wardSweep(),
    limits:[{}, {transferH:0},{transferH:48},{helpers:1},{path:"quick"},{helpers:1,drop:false},
      {path:"quick",ambush:true},{path:"quick",split:true,ambush:true}].map(options=>({options,...R.windowHours(undefined,options)})),
    early:[3,7,9,10,14].map(days=>({days,rows:earlySeries(days)}))};
}

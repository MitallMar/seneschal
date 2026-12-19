// Independent oracles, cohort accounting and split-run checks.
// Core and file checks have no dependencies. The optional generator uses
// the project's already installed fast-check rather than fetching packages.
import assert from "node:assert/strict";
import {createRequire} from "node:module";
import {readFileSync} from "node:fs";
import {resolve,join} from "node:path";
import * as V1 from "../depth.mjs";
import * as B from "./body.mjs";
import * as P from "./plans.mjs";
import * as C from "./career.mjs";
import * as T from "./trials.mjs";
import * as R from "./rescue.mjs";
const {equal,deepStrictEqual:eq,ok,throws}=assert;
const folder=resolve(process.argv[2]??"../../../out/stage2");
const read=name=>JSON.parse(readFileSync(join(folder,name+".json"),"utf8"));
const {D,H,YEAR}=B;
const close=(a,b,tol=1e-8)=>ok(Math.abs(a-b)<tol,JSON.stringify({a,b}));
const copy=x=>JSON.parse(JSON.stringify(x));
const rows=read("careers"), stats=read("measures");
const index=new Map();
for(const r of rows){
  const key=[r.name,r.seed,r.drive].join("-");
  const prev=index.get(key);
  if(prev){
    ok(prev.horizon<r.horizon);
    for(const k of ["trips","workH","excess","active","stops","saved","events","deep"])ok(r[k]>=prev[k]);
    if(prev.missing)eq({...prev,horizon:r.horizon},r);
  }
  index.set(key,r);
  equal(r.excess-r.surprise,r.forecast-r.unrealized);
  equal(r.trips,r.events+r.missing);
  equal(r.stops,r.saved+r.missing);
  ok(r.missing<=1 && r.stops<=r.trips && r.early<=r.trips);
  ok(r.deep<=r.trips && r.active<=r.years && r.years<=r.horizon);
  ok(r.sleep>=0 && r.sleep<=100 && r.peakPull>=0 && r.peakPull<=100);
  if(r.drive==="off")equal(r.requests,0);
}
equal(rows.length,3024);equal(index.size,1008);
for(const c of stats.cohorts){
  const cohort=rows.filter(v=>v.name===c.name && v.drive===c.drive && v.horizon===c.horizon);
  equal(new Set(cohort.map(r=>r.seed)).size,48);
  for(const [k,total] of [["trips","sumTrips"],["excess","sumExcess"],["saved","saved"],["missing","missing"]])
    equal(cohort.map(r=>r[k]).reduce((a,b)=>a+b),c[total]);
}
const l=read("life-3417"), replay=C.resumeCareer(l.checkpoint);
equal(l.events.filter(e=>e.returned).length,replay.counts.homecomings);
let end=0;
for(const e of l.events){
  ok(e.at>=end);
  if(e.reportedAt){ok(e.reportedAt>e.at);end=e.reportedAt;}
}
const cache=read("depth-03");
eq(B.restore(cache.checkpoint),P.gart());
eq(cache.example,R.rescue());
for(const item of read("depth-07").timeline)eq(item.visible,R.information(cache.example,item.at_s));
for(const r of read("rescue-cases")){
  const t=r.result.resolved_at_s;
  ok(t>=r.decision.decided_at_s && r.event.event_id===r.result.event_id);
  for(const who of ["dara","gart"]){
    const v=r.participants[who];
    if(r.result.outcome==="evacuated"){
      equal(v.last_at_s,t);equal(v.end.level,0);ok(v.day90);
    }else equal(v.day90,null);
  }
  if(r.decision.choice!=="help")ok(!r.encounter);
}
equal(stats.wards.length,97);
for(const {transferH,lastSafe,last,firstUnsafe,at24} of stats.wards){
  ok(lastSafe<=last);equal(lastSafe+1,firstUnsafe);
  const rescue=h=>R.rescue(undefined,R.order(undefined,"help",h),{transferH});
  ok(rescue(lastSafe).withinReserve);
  ok(!rescue(firstUnsafe).withinReserve);
  equal(rescue(24).withinReserve,at24.withinReserve);
  equal(rescue(last).result.outcome,"evacuated");
  equal(rescue(last+1).result.outcome,"blocked");
}
for(const {options,last,refused} of stats.limits){
  if(last)equal(R.rescue(undefined,R.order(undefined,"help",last),options).result.outcome,"evacuated");
  if(refused)ok(R.rescue(undefined,R.order(undefined,"help",refused),options).result.outcome!=="evacuated");
}
// End-to-end analytic first-order response vs independent hourly recurrence.
let fast=0,slow=0,wardH=336;
for(const l of P.legs(P.route())){
  const flux=[0,.01,.02,.03,.06,.14,.28,.54,1][l.level];
  for(let i=0;i<l.seconds/H;i++){
    const pressure=l.level>=6 && wardH-->0 ? .8*flux:flux;
    fast+=(pressure-fast)*(1-Math.exp(-1/504));
    slow+=(pressure-slow)*(1-Math.exp(-1/12960));
  }
}
const one=P.mission(B.person(),P.route()).state;
const observed=B.inspect(one);
close(fast,observed.fast);close(slow,observed.slow);
close(100-100*Math.exp(-1.55*fast-3.7*slow),observed.pull);
eq(one.core,V1.forecast(V1.create(),V1.month()).state);
const x=B.inspect(B.home(one,540*D));
close(x.slow,slow/Math.E);
for(const m of B.variants){
  const tree=T.extreme(m,16);
  ok(tree.evacuated);equal(tree.follow[1].after,0);ok(tree.follow[2].after>0);
  equal(tree.follow.at(-1).possible,m!=="disability");
  equal(T.extreme(m,22).occupancies.at(-1).dead,m==="fatal");
}
// Return after six days is physically possible. Only one party arrives.
const off=replay.annual[7];
equal(off.retired,"family");
equal(off.leave.at(-1).pull,off.pull);
equal(off.leave.at(-1).sleep,off.sleepAtEnd);
ok(off.leave[0].pull>off.leave.at(-1).pull);
for(const year of replay.annual)if(year.retired==="missing")equal(year.leave,null);
const g=P.gart();
const a=P.captain(g,{choice:"risk",days:6,escort:false});
const b=P.captain(g,{choice:"risk",days:6,escort:true});
ok(!a.actual.returned && b.actual.returned);
const broken=P.mission(B.person(),P.route(),{injuryS:16*D});
const x1=C.attemptPickup(broken,{support:{porters:1,waitS:H,pacePct:120},field:100});
equal(x1.returned,false);
const x2=C.attemptPickup(broken,{support:{porters:2,waitS:H,pacePct:120},field:100});
ok(x2.returned && x2.elapsedS>broken.elapsedS+H);
eq(B.restore(copy(x2.state)),x2.state);
throws(()=>B.travel(B.person(),[P.leg(8,D)],{arrive:true}));
const wrong=copy(C.begin("pro"));wrong.cfg.seed=0;throws(()=>C.resumeCareer(wrong));
console.log("PASS: 3024 readings / 1008 careers, pairs, timing, observer, exchange, cutoffs, replay, independent memory integral");
if(process.argv.includes("--fuzz")){
  const require=createRequire(import.meta.url);
  const fc=require(process.env.FAST_CHECK??"C:/Polyana/Tools/Seneschal/node_modules/fast-check");
  const years=fc.integer({min:18,max:72}), seconds=fc.integer({min:1,max:4*D});
  const arbitrary=fc.record({level:fc.integer({min:1,max:15}),seconds,activity:fc.constantFrom("march","camp","work","rush"),
    fieldPct:fc.integer({min:0,max:155}),cut:seconds});
  const generator=fc.tuple(fc.array(arbitrary,{minLength:2,maxLength:14}),years,seconds,
    fc.constantFrom("healer","temple","medicine","elixir","none"),
    fc.constantFrom("recover","lasting","permanent","disability"),fc.constantFrom(...B.types));
  fc.assert(fc.property(generator,([items,age,t,care,mode,folk])=>{
    const seed=B.provision(B.person({age,folk},{wardS:t},{mode}),{medicineS:t,aidS:t,elixirS:t});
    const legs=items.map(({cut,...l})=>l).concat(P.leg(1,63));
    const split=items.flatMap(({cut,...l})=>[{...l,seconds:cut%l.seconds},{...l,seconds:l.seconds-cut%l.seconds}]).concat(P.leg(1,63));
    const full=B.travel(seed,legs,{preview:true,arrive:true});
    const half=B.travel(seed,split,{preview:true,arrive:true});
    eq(half.state,full.state);
    close(half.peak,full.peak);close(full.gross-full.relief,B.inspect(full.state).poison);
    const stop=B.travel(seed,legs), again=B.travel(seed,split);
    eq(again.state,stop.state);
    const settings={bed:"house",family:true,care,work:"light"};
    const patient=B.injury(half.state,3*t);
    const after=B.home(patient,9*t,settings);
    eq(B.home(B.restore(copy(B.home(patient,t,settings))),8*t,settings),after);
    eq(B.restore(copy(after)),after);
    const dates=B.ready(patient,settings);
    if(dates.clearS!==null){
      ok(B.inspect(B.home(patient,dates.clearS,settings)).clear);
      ok(!B.inspect(B.home(patient,dates.clearS-1,settings)).clear);
    }
  }),{seed:3417,numRuns:1000,verbose:0});
  console.log("PASS: 1000 generated split routes / care / arbitrary saves (seed 3417)");
}

import test from "node:test";
import assert from "node:assert/strict";
import * as V1 from "../depth.mjs";
import * as B from "./body.mjs";
import * as P from "./plans.mjs";
import * as R from "./rescue.mjs";
import * as C from "./career.mjs";
const {D,H,home,inspect,travel,person,provision,restore}=B;
const {leg,route,forecast,mission}=P;
const {equal,deepStrictEqual:eq,throws,ok}=assert;
const near=(x,y)=>ok(Math.abs(x-y)<1e-8, x+" vs "+y);
const clone=x=>JSON.parse(JSON.stringify(x));
const p=route(), s=person(), r=mission(s,p), dock=r.state;
test("v1 baseline, stock, ready, original unaffected",()=>{
  const base=V1.forecast(V1.create(),V1.month());
  eq(dock.core,base.state);
  eq(B.ready(dock),{possibleS:556131,clearS:901731});
  equal(P.waitFor(dock,p),10);
  eq(home(dock,5*D).core,V1.rest(base.state,5*D));
  eq(s,person());
});
test("migration in a mine and at home retains acute state",()=>{
  const x=V1.run(V1.create(),[...p.down,p.work].map(({fieldPct,...l})=>l));
  const mid=B.migrate(JSON.stringify(x.state));
  const result=travel(mid,p.back,{arrive:true});
  eq(result.state.core,dock.core);
  eq(B.migrate(dock.core).core,dock.core);
  eq(inspect(mid).slow,0);
});
test("v2 splits exact at arbitrary seconds, across ward, wave and birthdays",()=>{
  let t=person({age:41},{wardS:133777});
  const legs=[leg(6,775001),leg(8,1500101,"camp"),leg(3,71993,"camp"),leg(1,1111)];
  const all=travel(t,legs,{arrive:true,preview:true});
  for(const l of legs){
    for(let n=0;n<l.seconds;n+=19331){
      t=restore(clone(travel(t,[{...l,seconds:Math.min(19331,l.seconds-n)}],{preview:true}).state));
    }
  }
  t=travel(t,[],{arrive:true}).state;
  eq(t,all.state);
  t=B.injury(provision(t,{aidS:9*D}),1112009);
  const care={bed:"bunk",food:"poor",care:"healer",work:"light"};
  for(const time of [33379,2*D,31*D,400*D]){
    const x=Math.floor(time*.389);
    eq(home(restore(clone(home(t,x,care))),time-x,care),home(t,time,care));
  }
});
test("no refill by visiting or transferring back and forth",()=>{
  const a=travel(person({},{},{id:"depth-a"}),[leg(7,D)]).state;
  const b=travel(person({},{},{id:"depth-b"}),[leg(7,D)]).state;
  const [x,y]=B.transfer(a,b,H), [bb,aa]=B.transfer(y,x,H);
  eq(aa,a);eq(bb,b);throws(()=>B.transfer(a,a,H));
  throws(()=>B.transfer(x,b,x.core.wardS+1));
  throws(()=>provision(x,{wardS:99*D}));throws(()=>home(x,D));
  const n=provision(dock,{aidS:D});
  eq(home(n,0,{care:"healer"}),n);
  eq(home(n,D,{care:"healer"}).stock.aidS,0);
  eq(home(dock,D,{care:"healer"}).core,home(dock,D).core);
});
test("healer and elixir spend the patient's reserve, medicine targets wounds",()=>{
  const wound=B.injury(dock,12*D);
  const a=provision(wound,{aidS:6*D,medicineS:6*D,elixirS:6*D});
  const spend=care=>home(a,D,{care});
  const healed=spend("healer"), temple=spend("temple"), drug=spend("medicine"), elixir=spend("elixir");
  equal(healed.core.manaS,3*D);equal(elixir.core.manaS,3*D);equal(temple.core.manaS,4*D);
  near(inspect(drug).poison,inspect(spend("none")).poison);
  ok(inspect(drug).wound<11 && inspect(healed).poison<inspect(temple).poison);
  eq(inspect(home(provision(person(),{aidS:D}),D,{care:"healer"})).manaS,4*D);
  throws(()=>home(a,D,{care:"healer+temple"}));
});
test("transfer, camp, kit and carry are different interventions",()=>{
  const g=R.scene(R.request,"recover",9);
  const [helper,patient]=B.firstAid(g.dara,g.gart);
  equal(helper.stock.kits,0);equal(inspect(patient).mobility,"assisted");
  equal(inspect(g.gart).mobility,"carry");
  ok(inspect(patient).tired<inspect(g.gart).tired && inspect(patient).poison>inspect(g.gart).poison);
  throws(()=>B.firstAid(helper,patient));
  throws(()=>B.transfer(helper,g.gart,H));
});
test("unassisted movement and work stop before the untraversed suffix",()=>{
  const a=travel(s,[leg(8,20*D,"work"),leg(1,D)],{arrive:true});
  ok(a.stopped && a.remaining.length===2 && a.state.core.level===8);
  const b=travel(s,[leg(8,a.elapsedS-1,"work")]);
  ok(!b.stopped && inspect(b.state).work>0 && inspect(a.state).work===0);
  const wounded=mission(s,p,{injuryS:16*D});
  ok(!wounded.returned && wounded.state.core.level>0);
  throws(()=>home(wounded.state,D));
});
test("negative and zero field, fatigue and symptoms",()=>{
  const x=mission(s,route(8,5,D,0));
  const v=inspect(x.state);
  equal(v.poison,0);equal(v.pull,0);equal(v.adapt,0);ok(v.tired>0);
  eq(travel(s,[leg(8,0)]).state,s);
  throws(()=>travel(s,[leg(8,-1)]));throws(()=>travel(s,[leg(18,D)]));
  const low=inspect(travel(s,[leg(8,3*D)]).state),high=inspect(travel(s,[leg(8,12*D,"camp")]).state);
  ok(low.coordination>high.coordination && low.fight>0 && high.fight===0);
});
test("different sensitivities affect desire, not poison",()=>{
  const one=mission(person({sensitivity:10}),p),two=mission(person({sensitivity:190}),p);
  eq(one.state.core,two.state.core);
  ok(!P.desire(one.state).wants && P.desire(two.state).wants && !P.desire(two.state,{drive:"off"}).wants);
});
test("family, cost, work, physical ability, prognosis and order are distinct",()=>{
  const g=P.gart();
  const c=P.captain(g,{days:6,choice:"risk"});
  equal(c.view.target.advice,"wait");equal(c.view.short.advice,"go");
  equal(P.blind(c.view),"short");
  equal(P.captain(g,{days:3,choice:"risk"}).blocked,"not-fit");
  ok(!c.expected.ok && c.actual.returned && inspect(c.actual.state).pending>0);
  const early=P.captain(g,{days:6,choice:"risk",delayS:0});
  ok(early.actual.peak<c.actual.peak);
  const sub=P.captain(g,{days:6,choice:"replace"});
  ok(sub.traveller!==sub.original.id && inspect(sub.original).poison===0);
  const short=P.captain(g,{days:6,choice:"short"});ok(short.expected.ok);
  ok(P.captain(g,{days:6,choice:"wait"}).departureDay>6);
  equal(P.desire(g,{drive:"off",quote:{cash:2}}).reason,"expenses");
  equal(P.desire(g,{drive:"off",quote:{cash:100,obligation:150,dueInS:D}}).reason,"debt");
  ok(inspect(home(g,3*D,{family:true})).poison<inspect(home(g,3*D,{work:"light"})).poison);
});
test("past visits protect below and make home harder, relief is not a cure",()=>{
  const a=P.gart(), v=inspect(a);
  ok(v.poison<inspect(dock).poison && v.pull>inspect(dock).pull);
  ok(v.legacyPull>95 && v.pull<80);
  const back=travel(home(a,10*D),[leg(8,D)]).state;
  ok(inspect(back).pull<5 && inspect(back).homePull>30);
  const long=inspect(home(a,3*B.YEAR));
  ok(long.pull<10 && long.adapt===0);
});
test("delayed response arrives once, alternatives are opt-in, terminal death",()=>{
  const load=(mode,days=16)=>travel(person({},{},{mode}),[leg(8,days*D,"camp"),{...leg(1,H),role:"patient"}],{arrive:true});
  const r=load("recover").state;
  ok(inspect(r).pending>0);equal(inspect(home(r,2*D-1)).after,0);
  ok(inspect(home(r,2*D)).after>0);
  equal(home(r,2*D).waveAt,0);
  equal(inspect(home(load("lasting").state,90*D)).lasting,270);
  equal(home(load("permanent").state,B.YEAR).mark,1);
  const disabled=home(load("disability").state,B.YEAR);
  equal(disabled.mark,2);ok(!inspect(disabled).possible);
  const dead=load("fatal",22);
  ok(dead.stopped && dead.state.dead && dead.state.core.level===8);
  throws(()=>home(dead.state,D));throws(()=>travel(dead.state,[]));
  ok(!load("recover",22).state.dead);
});
test("invalid packets rejected at the boundary",()=>{
  for(const patch of [{version:"depth.v1"},{epoch:-1},{mode:"instant"},{waveAt:D,waveQ:0},
    {memory:{...s.memory,quick:NaN}},{stock:{...s.stock,aidS:-1}},{core:{...s.core,loose:[0]}}])
    throws(()=>restore({...s,...patch}));
});
test("Dara: chronology and observation privacy",()=>{
  const e=R.request, r=R.rescue();
  equal(R.information(r,86399).stage,"none");
  equal(R.information(r,90000).stage,"overdue");
  equal(R.information(r,108000).stage,"message");
  ok(!("outcome" in R.information(r,r.result.resolved_at_s-1)));
  equal(R.information(r,r.result.resolved_at_s).outcome,"evacuated");
  eq(Object.keys(r.result),["event_id","resolved_at_s","outcome"]);
  for(const patch of [{decided_at_s:105000},{arrived_at_s:0},{choice:"decline"},{event_id:"other"}])
    throws(()=>R.rescue(e,{...R.order(),...patch}));
});
test("Dara: trade-offs and exact hour when Dara cannot walk",()=>{
  const a=R.rescue(),b=R.rescue(undefined,undefined,{transferH:0});
  ok(a.participants.gart.end.poison<b.participants.gart.end.poison);
  ok(a.participants.dara.end.poison>b.participants.dara.end.poison);
  equal(a.participants.gart.day90.poison,0);
  equal(R.windowHours().last,88);
  equal(R.windowHours(undefined,{transferH:0}).last,102);
  const failed=R.rescue(undefined,R.order(undefined,"help",89));
  equal(failed.result.outcome,"blocked");equal(failed.cause,"dara");
  const times=failed.log.findLast(l=>l.kind.startsWith("level-")).who.map(k=>failed.states[k].core.time);
  equal(new Set(times).size,1);equal(failed.participants.gart.day90,null);
});
test("Dara: litter, abandoned cargo, separate scouting, hazard and no reply",()=>{
  const run=o=>R.rescue(undefined,undefined,o);
  equal(run({helpers:1,drop:false}).reason,"hands");
  equal(run({helpers:1,drop:true}).result.outcome,"evacuated");
  const ambush=run({ambush:true,path:"quick"});
  equal(ambush.forecast.outcome,"evacuated");equal(ambush.result.outcome,"blocked");
  equal(run({ambush:true,path:"quick",split:true}).result.outcome,"evacuated");
  equal(run({carry:false,woundDays:9,bandage:false}).reason,"no-walk");
  equal(run({carry:false,woundDays:9,bandage:true}).result.outcome,"evacuated");
  for(const choice of ["ignore","decline","help"]){
    const no=R.rescue(undefined,R.order(undefined,choice,null));
    equal(no.result.outcome,"unreached");equal(no.participants.gart.day90,null);
    ok(!("outcome" in R.information(no,100*D)));
  }
});
test("scene from checkpoint, other id and asymmetric delays",()=>{
  const e={...R.request,event_id:"depth-other",delivered_at_s:126000};
  const one=R.rescue(e,R.order(e),{},clone(R.scene(e)));
  eq(one,R.rescue(e,R.order(e)));
  equal(one.result.event_id,e.event_id);
  ok(one.participants.gart.departure.tired<one.participants.gart.start.tired);
});
test("deterministic career replay, involuntary end and retired return",()=>{
  const a=C.career("pro",3417,"memory",20);
  eq(C.continueCareer(C.resumeCareer(JSON.stringify(a)),50),C.career("pro",3417,"memory",50));
  const fake=clone(a);fake.counts.trips++;throws(()=>C.resumeCareer(fake));
  const events=[];
  const h=C.career("retired",3417,"memory",50,events);
  equal(h.counts.returns,1);ok(events.length>0);
  const x=C.continueCareer(C.begin("bound",3417,"memory"),50,null,
    (...args)=>({...C.opportunity(...args),support:null}));
  const rescued=C.career("bound",3417,"memory",50);
  equal(rescued.counts.evacuations,2);
  equal(rescued.ended,"sleep");
  equal(x.ended,"missing");ok(x.year<50 && x.body.core.level>0);
  throws(()=>C.yearStep(x));
  equal(C.career("bound",3417,"off",50).counts.requests,0);
});
test("a local order does not foresee the arrival of help",()=>{
  const o={self:true,carry:false,woundDays:9};
  const a=R.rescue(undefined,R.order(undefined,"ignore",null),o);
  const b=R.rescue(undefined,R.order(undefined,"help",96),o);
  equal(a.result.outcome,"evacuated");
  equal(b.encounter,false);
  eq(a.states.gart,b.states.gart);
  eq(a.states.dara,b.states.dara);
  equal(a.log.find(x=>x.kind==="on-foot").at_s,R.request.observed_at_s+12*H);
  const close=R.rescue(undefined,R.order(undefined,"help",4),o);
  ok(close.encounter);
  equal(R.windowHours(undefined,o).last,6);
});
test("meeting ETA is independent of observed delay",()=>{
  const a=R.rescue(),b=R.rescue(undefined,R.order(undefined,"help",96));
  eq(a.forecast,b.forecast);
  equal(a.result.outcome,"evacuated");equal(b.result.outcome,"blocked");
  eq(R.information(a,111600),R.information(b,111600));
});

test("incapable traveller stays at the origin until support is assigned",()=>{
  const broken=mission(s,p,{injuryS:16*D});
  equal(broken.phase,"return");
  equal(broken.state.core.level,8);
  equal(broken.elapsedS,16*D);
  eq(broken.remaining,p.back);
  const retry=travel(broken.state,[leg(2,H)]);
  ok(retry.stopped);equal(retry.elapsedS,0);eq(retry.state,broken.state);
  const assisted=travel(retry.state,[{...leg(7,H),role:"patient"}]);
  ok(!assisted.stopped);equal(assisted.elapsedS,H);
  const blocked=mission(s,{...p,down:[leg(8,28*D)]});
  const help={support:{porters:2,waitS:H,pacePct:115},field:100};
  equal(blocked.phase,"approach");ok(blocked.interrupted);eq(C.attemptPickup(blocked,help),blocked);
});
test("reserve alone is not permission to mine or fight",()=>{
  for(const role of ["mine","fight"]){
    const l={...leg(8,20*D,"work"),role};
    const lost=travel(s,[l]);
    const task={...l,seconds:lost.elapsedS};
    const plan={down:role==="fight"?[task]:[],work:role==="fight"?leg(8,0,"work"):task,back:[leg(1,1)],delayS:0};
    const f=forecast(s,plan);
    ok(f.load<1 && !f.ok && f.reason==="task");
    eq(f.normal.firstUnavailable,{index:0,role,level:8});
    equal(P.opinion(s,plan).advice,"task");
    ok(mission(s,plan).interrupted);
    task.seconds--;
    ok(forecast(s,plan).ok && mission(s,plan).completed);
  }
});


test("Dara: protecting the patient buys reserve but can shorten the physical window",()=>{
  const full=R.windowHours(), own=R.windowHours(undefined,{transferH:0});
  equal(full.lastSafe,25);equal(full.firstUnsafe,26);
  equal(own.lastSafe,14);equal(own.firstUnsafe,15);
  eq(full.over,["gart"]);ok(own.last>full.last);
  const at=h=>R.rescue(undefined,R.order(undefined,"help",h));
  ok(at(25).withinReserve && !at(26).withinReserve && !at(89).withinReserve);
  equal(at(26).result.outcome,"evacuated");
  ok(at(26).participants.gart.over);
  ok(at(24).participants.gart.peak>at(24).participants.gart.end.load);
  const bad=at(96);ok(bad.forecast.withinReserve && !bad.withinReserve);
});

test("rest, litter or a guard shift cannot be reported as mining",()=>{
  for(const override of [{activity:"camp"},{activity:"march"},{role:"fight"},{role:"patient"}]){
    const fake={...p,work:{...p.work,...override}};
    throws(()=>mission(s,fake));throws(()=>forecast(s,fake));
  }
  throws(()=>B.travel(s,[{...p.work,role:"walk"}]));
  throws(()=>B.travel(s,[{...p.work,role:"mine",activity:"march"}]));
  const saved=clone(s), next=travel(s,[leg(1,D)]).state;
  next.p.talent=1;next.core.loose[1]=0;next.stock.kits=1;next.memory.quick=1;
  eq(s,saved);
});

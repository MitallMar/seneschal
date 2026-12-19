import {example} from "./example.mjs";
import test from "node:test";
import assert from "node:assert/strict";
import {create,status,signs,restore,run,rest,injure,equip,month,forecast,decision,workWindow,recovery,DAY,HOUR,LIMIT} from "./depth.mjs";
import {legacy,shallow,grid,career} from "./experiment.mjs";
const s=create(),p=month(),r=forecast(s,p), dock=r.state;
const leg=(level,seconds=DAY,activity="march")=>({level,seconds,activity});
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-8,[x,y].join(" != "));
const equal=assert.deepStrictEqual;
test("independent legacy calculation and snapshot",()=>{
  const cost=legs=>legs.reduce((a,x)=>a+[0,1,2,4,6,9,12,16,20][x.level]*x.seconds/HOUR,0);
  equal([cost(p.down),cost([p.work]),cost(p.back)],[2232,2400,2400]);
  equal((3000-2232)/20,38.4);
  equal(legacy(p),{dose:7032,remaining:7032,restHours:1407,wakeHours:1386,flat:10.655,sum:11.41});
});
test("zero and empty routes, no step at zero time",()=>{
  equal(run(s,[]).state,s);
  equal(run(s,[leg(12,0)]).state,s);
  equal(rest(s,0,"healer"),s);
  const a=forecast(create({fieldPct:0}),p);
  equal([a.gross,a.relief,a.wardSpentS,a.end.poison,a.end.tier,a.end.pull],[0,0,0,0,0,0]);
  assert.ok(a.end.fatigue>0);
});
test("same time, same maximum, different exposure",()=>{
  const a=run(s,[leg(8),leg(1,29*DAY)]), b=run(s,[leg(8,30*DAY)]);
  assert.ok(b.gross>a.gross*10 && b.end.poison>30 && !b.ok);
  near(run(s,[leg(1,30*DAY)]).gross,30*.02*1.35*.90);
});
test("timing, protection, actual ascent, peak before arrival",()=>{
  equal(r.state.time,30*DAY); equal(r.wardSpentS,13*DAY);
  equal(r.peak.level,5);near(r.end.poison,10.4367);
  near(r.gross-r.relief,r.end.poison);
  assert.ok(r.relief>0 && r.peak.poison>r.end.poison && r.ok);
  const a=forecast(create({reliefPct:0}),p);
  equal(a.relief,0);near(a.gross,r.gross);
  const b=forecast(s,{...p,back:[...p.back].reverse()});
  assert.ok(b.end.poison>r.end.poison);
});
test("last shift is evaluated from the site and also at home",()=>{
  const c=decision(s,p);
  equal(c.action,"return");assert.ok(c.now.ok && c.next.normal.ok && !c.next.delayed.ok);
  assert.ok(c.next.worst.end.load<1 && c.next.worst.peak.load>1);
  equal(c.next.worst.peak.level,5);
  const start=run(s,[...p.down,p.work]).state;
  const local=decision(start,{...p,down:[],work:leg(8,0,"work")});
  equal(local.action,c.action);equal(local.next.delayed.state,c.next.delayed.state);
  for(const [days,action] of [[4,"work"],[6,"reserve"],[7,"assist"]])
    equal(decision(s,{...p,work:leg(8,days*DAY,"work")}).action,action);
});
test("a delay cannot mask forced march, external budget is binding",()=>{
  const hard={...p,back:p.back.map(l=>({...l,activity:"rush"}))};
  equal(decision(s,hard).reason,"fatigue");
  const x=decision(s,{...p,availableS:30*DAY});
  equal([x.action,x.reason,x.now.delayed.slackS],["reserve","time",-DAY]);
  assert.throws(()=>decision(s,{...p,back:[]}));
  equal(recovery(dock,hard,{wardS:s.wardS}).readyDay,null);
});
test("exact dates for all forms of care and the next objective",()=>{
  for(const aid of ["none","temple","healer"]){
    const t=recovery(dock,p,{wardS:s.wardS,aid});
    for(const [seconds,key] of [[t.possibleS,"possible"],[t.fullS,"clear"]]){
      assert.ok(!status(rest(dock,seconds-1,aid))[key]);
      assert.ok(status(rest(dock,seconds,aid))[key]);
    }
    assert.ok(t.possibleS<t.readyDay*DAY && t.readyDay*DAY<t.fullS);
    equal(t.readyDay,aid==="none"?10:9);
  }
  equal(recovery(dock,shallow(),{wardS:s.wardS}).readyDay,7);
  equal(recovery(dock,p,{wardS:0}).readyDay,null);
  equal(recovery(dock,p,{wardS:s.wardS,horizon:9}).readyDay,null);
});
test("wounds overlap, cannot be dismissed at camp or treated as poison",()=>{
  const hurt=injure(dock,20*DAY), t=recovery(hurt,p,{wardS:s.wardS,aid:"healer"});
  equal([t.fullS,t.possibleS,t.readyDay],[20*DAY,20*DAY,20]);
  equal(status(hurt).poison,r.end.poison);
  equal(status(rest(hurt,DAY,"healer")).wound,19);
  const camp=run(hurt,[leg(8,DAY,"camp")]);
  equal(camp.end.wound,20);equal(camp.reason,"wound");
  assert.ok(camp.end.fatigue<r.end.fatigue && camp.end.poison>r.end.poison);
  assert.throws(()=>rest(camp.state,DAY,"temple"));
  assert.throws(()=>equip(camp.state,DAY));
});
test("no visit spam, no hidden mana reset, no fresh ward on load",()=>{
  let x=dock;
  for(let i=0;i<100;i++) x=rest(rest(restore(JSON.stringify(x)),0,"healer"),0,"temple");
  equal(x,dock);
  x=rest(x,4*DAY,"healer");equal(x.manaS,0);
  near(status(rest(x,DAY,"healer")).poison,status(rest(x,DAY)).poison);
  equal(rest(x,DAY).manaS,DAY);
  equal(run(x,[leg(8,2*DAY)]).wardSpentS,DAY);
});
test("up/down pumping cannot wash the bound fraction",()=>{
  const a=run(s,[leg(8,5*DAY)]).state;
  const b=run(a,Array.from({length:200},()=>[leg(7,1),leg(8,1)]).flat());
  assert.ok(b.state.bound>a.bound && b.end.poison>status(a).poison && b.end.fatigue>3);
  const high=run(a,[leg(1,DAY)]);
  assert.ok(high.end.poison<status(a).poison && high.state.bound>a.bound);
  equal(run(a,[leg(1,0)]).state,a);
});
test("intensity, skill, ward, adaptation fade and pull after acute recovery",()=>{
  assert.ok(forecast(create({skill:0}),p).gross>r.gross);
  assert.ok(forecast(create({skill:100}),p).gross<r.gross);
  assert.ok(forecast(create({wardS:0}),p).gross>r.gross);
  const healthy=rest(dock,11*DAY);
  assert.ok(status(healthy).clear && status(healthy).pull>0);
  const adapted=rest(run(s,[leg(8,20*DAY)],{land:true}).state,25*DAY);
  assert.ok(forecast(equip(adapted,s.wardS),p).gross<r.gross);
  equal(status(rest(adapted,420*DAY)).tier,0);
});
test("valid replay covers detailed legs, daily skips and saved partial seconds",()=>{
  const legs=[...p.down,p.work,...p.back];
  for(const step of [DAY,6*HOUR,1379]) {
    let a=s;
    for(const l of legs) for(let t=0;t<l.seconds;t+=step)
      a=run(restore(JSON.stringify(a)),[{...l,seconds:Math.min(step,l.seconds-t)}]).state;
    equal(run(a,[],{land:true}).state,dock);
  }
  equal(s,create());
});
test("random routes, exact split under non-hourly saves and care",()=>{
  let seed=3417;
  const draw=n=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed%n;};
  for(let k=0;k<200;k++){
    const a=create({skill:draw(101),fieldPct:draw(201),wardS:draw(999999),wardPct:draw(61),reliefPct:draw(201)});
    const legs=Array.from({length:14},()=>leg(1+draw(15),draw(250000),["camp","march","work","rush"][draw(4)]));
    const split=legs.flatMap(l=>{const t=draw(l.seconds+1);return [{...l,seconds:t},{...l,seconds:l.seconds-t}];});
    const big=run(a,legs,{land:true}), small=run(a,split,{land:true});
    equal(small.state,big.state);equal(small.peak.load,big.peak.load);
    near(big.gross-big.relief,big.end.poison);
    const t=draw(2000000), u=draw(2000000);
    for(const aid of ["none","healer","temple"])
      equal(rest(rest(big.state,t,aid),u,aid),rest(big.state,t+u,aid));
  }
});
test("reject invalid snapshots, time travel, phantom help and free jumps",()=>{
  for(const patch of [{version:"v0"},{level:16},{time:-1},{wardS:1.5},{manaS:99*DAY},
    {bound:NaN},{loose:[]},{woundS:Infinity},{ghost:1}]) assert.throws(()=>restore({...dock,...patch}));
  for(const l of [leg(0),leg(16),leg(1,-1),leg(1,.5),leg(8,DAY,"home")]) assert.throws(()=>run(s,[l]));
  assert.throws(()=>rest(s,-1));assert.throws(()=>rest(s,DAY,"both"));assert.throws(()=>create({wardPct:100}));
});
test("extreme overload is visible, not clamped to two weeks",()=>{
  const x=run(s,[leg(15,20*DAY)],{land:true});
  assert.ok(x.end.wear>0 && x.peak.magic>LIMIT.magic*5);
  assert.ok(recovery(x.state,p).fullS>60*DAY);
});
test("729 scenarios flag false comfort at surface",()=>{
  const g=grid();
  equal([g.total,g.ok,g.unsafeButHomeBelowLimit,g.over14],[729,443,169,0]);
});
test("calendar, early repeats and long-term recovery",()=>{
  for(const years of [10,20,30]) {
    const safe=career(years,"ready"), rushed=career(years,"first"), forced=career(years,"forced");
    equal(safe.time,years*360*DAY);
    equal(safe.unsafe,0);equal(rushed.impossible,0);equal(rushed.firstUnsafe,2);
    equal(rushed.unsafe,rushed.trips-1);assert.ok(forced.impossible>0);
    assert.ok(safe.lastTier===10 && safe.lastPull>90 && safe.afterYear[1]===0);
  }
});
test("first refused hour, fresh vs depleted ward, window in a save",()=>{
  equal(workWindow(s,p),{hours:139,firstRejected:140,reason:"magic",level:5});
  const site=run(s,[...p.down,p.work]).state;
  const local={...p,down:[],work:leg(8,0,"work")};
  equal(workWindow(JSON.stringify(site),local).hours,19);
  equal(workWindow(equip(s,0),p).hours,89);
  equal(workWindow(s,{...p,availableS:26*DAY}).hours,0);
  equal(workWindow(s,{...p,availableS:20*DAY}).hours,null);
  equal(workWindow(s,p,24).firstRejected,null);
});
test("independent hourly integration of the prepared route",()=>{
  // Rates for this fixture precomputed once with decimal arithmetic.
  const rate=[0,243,486,851,1458,2916,3888,6026,10692];
  const later=[0,241,481,842,1443,2887,3849];
  let total=0, peak=0, released=0, hour=0;
  const loose=Array(9).fill(0);
  for (const l of [...p.down,p.work,...p.back]) {
    const k=l.level;
    for(let i=0;i<l.seconds/HOUR;i++){
      const n=(hour>=19*24?later:rate)[k];
      total+=n;
      loose[k]+=Math.round(n*(.04+k*.008));
      for(let j=k+1;j<=8;j++){
        const loss=Math.min(loose[j],200*(j-k));
        loose[j]-=loss;released+=loss;
      }
      peak=Math.max(peak,total-released);
      hour++;
    }
  }
  equal(hour,720);near(total/240000,r.gross);near(released/240000,r.relief);near(peak/240000,r.peak.magic);
});
test("three independent people, observations and proposals survive the transfer",()=>{
  const [a,b,c]=example();
  equal([a.choice,b.choice,c.choice],["return","reserve","assist"]);
  equal(a.observation.pull,"quiet");
  equal(signs(dock).pull,"noticeable");
  equal(c.alternative.level,8);
  equal(c.reason,"wound");
  equal([a.schedule.readyDay,b.schedule.readyDay,c.schedule.readyDay],[10,null,20]);
  equal(c.atHome.poison,a.atHome.poison);
  assert.ok(!Object.hasOwn(a.observation,"poison"));
  const old=JSON.stringify(a.checkpoint);
  const x=restore(a.checkpoint.site);
  x.loose[8]=0;
  equal(JSON.stringify(a.checkpoint),old);
});

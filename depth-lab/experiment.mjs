// Reproducible, read-only experiments. The legacy module is only an oracle.
import {create,rest,equip,injure,status,forecast,month,decision,recovery,DAY,HOUR} from "./depth.mjs";
import {exposure} from "../world-perf/snapshot/exposure/sim.mjs";
import {pathToFileURL} from "node:url";

const round=x=>Number(x.toFixed(4));
export function legacy(p) {
  const legs=[...p.down,p.work,...p.back].map(({level,seconds})=>({level,hours:seconds/HOUR}));
  const old=exposure(legs,"none","base");
  const field=[0,.02,.04,.07,.12,.24,.40,.62,1.10];
  const measure=ls=>ls.reduce((a,l)=>a+field[l.level]*l.seconds/DAY,0);
  return {...old,wakeHours:Math.max(24,6*Math.ceil((old.remaining-120)/30)),
    flat:round(measure(p.down)+measure([p.work])+.75*measure(p.back)),
    sum:round(measure(p.down)+measure([p.work])+measure(p.back))};
}
export function shallow() {
  const p=month();
  p.down=p.down.slice(0,3);
  p.work.level=4;
  p.back=p.back.slice(-3);
  return p;
}
export function sample(name,options={},p=month(),aid="none",injuryDays=0) {
  const start=create(options), trip=forecast(start,p);
  const dock=injure(trip.state,injuryDays*DAY);
  const policy=decision(start,p);
  const times=recovery(dock,p,{aid,wardS:start.wardS});
  return {name, gross:round(trip.gross), relief:round(trip.relief), debt:round(trip.end.poison),
    fatigue:round(trip.end.fatigue),pull:round(trip.end.pull),peak:round(trip.peak.load*100),
    reserve:round(policy.now.worst.peak.load*100),decision:policy.action,
    possible:round(times.possibleS/DAY),ready:times.readyDay,full:round(times.fullS/DAY)};
}
function alter(days,level=8){const p=month();p.work.seconds=days*DAY;p.work.level=level;return p;}
export function sensitivity() {
  const longer=month();
  longer.down[2].seconds+=DAY;
  longer.down[5].seconds+=DAY;
  longer.down[6].seconds+=DAY;
  const faster=month();
  faster.back=[...faster.down].reverse();
  const rush=month();
  for(const l of rush.back) l.activity="rush";
  return [
    sample("standard"),sample("L4",{},shallow()),sample("33 days",{},longer),sample("27 days",{},faster),
    sample("work 4",{},alter(4)),sample("work 6",{},alter(6)),sample("work 7",{},alter(7)),
    sample("no ward",{wardS:0}),sample("8 days ward",{wardS:8*DAY}),sample("40% ward",{wardPct:40}),
    sample("novice",{skill:0}),sample("veteran",{skill:100}),
    sample("no relief",{reliefPct:0}),sample("half relief",{reliefPct:50}),
    sample("zero field",{fieldPct:0}),sample("-10% field",{fieldPct:90}),sample("+10% field",{fieldPct:110}),
    sample("healer",{},month(),"healer"),sample("temple",{},month(),"temple"),
    sample("leg",{},month(),"none",20),sample("rush",{},rush),sample("L12 stress",{},alter(5,12))
  ];
}
export function grid(){
  const stats={total:0,ok:0,min:Infinity,max:0,over14:0,unsafeButHomeBelowLimit:0};
  for(const skill of [25,50,75]) for(const wardPct of [10,20,30])
    for(const wardDays of [7,14,21]) for(const fieldPct of [90,100,110])
      for(const work of [4,5,6]) for(const delay of [0,1,2]){
        const p=alter(work);p.delayS=delay*DAY;
        const s=create({skill,wardPct,wardS:wardDays*DAY,fieldPct});
        const a=decision(s,p).now;
        stats.total++;
        if(!a.ok) {
          if(a.normal.end.load<=1) stats.unsafeButHomeBelowLimit++;
          continue;
        }
        const t=recovery(a.normal.state,p,{wardS:s.wardS});
        stats.ok++;
        stats.min=Math.min(stats.min,t.readyDay);
        stats.max=Math.max(stats.max,t.readyDay);
        if(t.readyDay===null || t.readyDay>14) stats.over14++;
      }
  return stats;
}
// Fixed intentions, no automatic change of destination, no economic feedback.
// Count complete journeys only. The remaining calendar tail is time at home.
export function career(years,policy) {
  const horizon=years*360*DAY, p=month();
  const supply=14*DAY;
  let s=create(),trips=0,unsafe=0,impossible=0,firstUnsafe=null,peak=0,totalWait=0,waits=0;
  let end=status(s),lastWait=0;
  while(s.time+30*DAY<=horizon) {
    const start=equip(s,supply);
    const check=decision(start,p).now;
    if(!status(start).possible) impossible++;
    if(!check.ok) {unsafe++;firstUnsafe??=trips+1;}
    peak=Math.max(peak,check.worst.peak.load);
    const trip=check.normal;
    s=trip.state;
    end=trip.end;
    trips++;
    const wait=policy==="quarter"?60:policy==="early"?7:policy==="forced"?3:
      policy==="first"?Math.ceil(recovery(s,p,{wardS:supply}).possibleS/DAY):
      recovery(s,p,{wardS:supply}).readyDay;
    if(wait===null) throw Error("unreachable plan");
    lastWait=wait;
    if(s.time+(wait+30)*DAY>horizon) break;
    totalWait+=wait; waits++;
    s=rest(s,wait*DAY);
  }
  const after=status(rest(s,360*DAY));
  return {policy,years,trips,unsafe,impossible,firstUnsafe,
    meanWait:round(totalWait/Math.max(1,waits)),lastWait,peak:round(peak*100),
    lastPoison:round(end.poison),lastPull:round(end.pull),lastTier:end.tier,lastWear:round(end.wear),
    afterYear:[round(after.poison),round(after.pull),after.tier,round(after.wear)],
    time:rest(s,horizon-s.time).time};
}
export function report(){
  return {baseline:legacy(month()),scenarios:sensitivity(),grid:grid(),
    series:[10,20,30].flatMap(y=>["quarter","ready","first","early","forced"].map(p=>career(y,p)))};
}
if(process.argv[1] && import.meta.url===pathToFileURL(process.argv[1]).href)
  console.log(JSON.stringify(report(),null,2));

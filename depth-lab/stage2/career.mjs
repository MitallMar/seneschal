import * as B from "./body.mjs";
import {route,forecast,mission,desire} from "./plans.mjs";
const {D,H,YEAR,count,round,inspect,need}=B;
// Calendar offers, external funds and helpers are fixtures. They never mutate the world.
export const jobs=Object.freeze({
  worker:{name:"Промысловик",levels:[3,4],age:22,skill:42,ward:0,tie:10,margin:0,regular:4},
  pro:{name:"Профессионал",levels:[6,7,8,8],age:25,skill:55,ward:20,tie:0,margin:.04,regular:6},
  hunter:{name:"Охотник за редкостями",levels:[8,9,10],age:26,skill:78,ward:36,tie:2,margin:.12,regular:5},
  debtor:{name:"Должник",levels:[6,7,8],age:26,skill:50,ward:16,tie:4,margin:.14,regular:5},
  bound:{name:"Одержимый",levels:[7,8,8],age:23,skill:54,ward:20,tie:-5,margin:.17,regular:5},
  veteran:{name:"Обеспеченный ветеран",levels:[7,8],age:39,skill:82,ward:27,tie:12,margin:0,regular:4},
  retired:{name:"Отставник",levels:[6,7,8],age:31,skill:62,ward:23,tie:1,margin:.04,regular:5}
});
// One independent address per opportunity, no extra draws on alternate branches.
export function draw(seed,year,slot,tag){
  let n=(seed^Math.imul(year+1,174763)^Math.imul(slot+1,1597334677)^Math.imul(tag+2,3812015801))>>>0;
  n=Math.imul(n^(n>>>16),0x7feb352d);n=Math.imul(n^(n>>>15),0x846ca68b);
  return ((n^(n>>>16))>>>0)/4294967296;
}
export function opportunity(name,seed,y,i){
  const job=jobs[name],r=k=>draw(seed,y,i,k);
  const target=job.levels[Math.floor(r(0)*job.levels.length)];
  const days=(target>=9?2:target===8?5:6)+(r(1)<.27?1:0);
  const field=94+Math.floor(14*r(2));
  const poor=name==="debtor" && r(3)<.66;
  const quote={cash:poor?9:100,daily:2,wage:poor?1:0,obligation:poor?25:0,dueInS:7*D};
  const delayS=r(4)<.15?(2+Math.floor(3*r(5)))*D:r(4)<.42?D:0;
  const injuryS=r(6)<.038?(1+Math.floor(3*r(7)))*D:0;
  const timing=36*i+Math.floor(4*r(8));
  return {i,target,days,field,poor,quote,delayS,injuryS,at:y*YEAR+timing*D,
    invited:i<job.regular,consent:r(9),wardS:(r(10)<.12?9:14)*D,
    support:{porters:r(11)<.92?2:1,waitS:H*(3+Math.floor(25*r(12))),pacePct:115},
    conditions:{bed:name==="veteran"?"house":poor?"bunk":"room",
      food:name==="veteran"?"rich":poor?"poor":"normal",
      family:["worker","veteran","retired"].includes(name),
      work:poor?"light":"none",care:name==="veteran"?"temple":"none"}};
}
function optionsFor(name,seed,drive){
  need(Object.hasOwn(jobs,name) && ["off","legacy","memory"].includes(drive),"career");
  count(seed,2147483647);
  const j=jobs[name];
  return {name,seed,drive,p:{age:j.age,sensitivity:name==="bound"?170:100,
    resistance:45+Math.floor(draw(seed,0,9,1)*11),fitness:44+Math.floor(draw(seed,0,9,2)*13)}};
}
const counters=["trips","safeStarts","refused","early","forecastOver","actualOver","surprise",
  "unrealized","stops","homecomings","unfinished","wave","yearsActive","daysAway","waitDays","waitN",
  "workHours","deep","declined","requests","volunteer","pressure","poorSleep","sleepSum","events","returns","clearDays","clearN","activeDays","timeOffered","restBroken","arrivalsWithHelp","evacuations","failedHelp","waitRescueS"];
export function begin(name,seed=3417,drive="memory"){
  const cfg=optionsFor(name,seed,drive), j=jobs[name];
  const body=B.person(cfg.p,{skill:j.skill,wardPct:j.ward},{id:"depth-"+name});
  return {version:"depth.career.2",cfg,body,year:0,retired:null,off:null,
    ended:null,annual:[],counts:Object.fromEntries(counters.map(k=>[k,0])),
    lastDock:null,worst:0,firstLeave:null,peakPull:0,reasons:{}};
}
function note(events,e){if(events)events.push(e);}
function quit(c,reason,temporary=false){
  c.retired=reason;c.off=c.year;
  c.firstLeave??=c.year;
  c.reasons[reason]=(c.reasons[reason]??0)+1;
  c.ended=temporary?null:reason;
}
function yearsOff(c){
  const {name,seed}=c.cfg;
  const age=inspect(c.body).age;
  if(c.retired){
    if(c.ended)return;
    const invitation=draw(seed,c.year,10,5);
    if(c.year-c.off>=3 && age<62 && invitation<.65){
      c.retired=null;c.off=null;c.counts.returns++;
    }
    return;
  }
  if(name==="retired" && !c.counts.returns && c.year===7){quit(c,"family",true);return;}
  if(name==="veteran" && c.year>=8 && draw(seed,c.year,10,0)<.24){quit(c,"secure");return;}
  if(age>=64+Math.floor(draw(seed,1,10,1)*8)){quit(c,"age");return;}
  const recent=c.annual.slice(-3);
  if(recent.length===3){
    const warnings=recent.reduce((n,r)=>n+r.excess,0);
    const badSleep=recent.reduce((n,r)=>n+r.poorSleep,0);
    if(warnings>3 && draw(seed,c.year,10,2)<.3){quit(c,"overload");return;}
    if(badSleep>11 && draw(seed,c.year,10,3)<.11){quit(c,"sleep");return;}
    if(!recent.some(y=>y.trips) && c.year>3){quit(c,"other-trade");return;}
  }
}
// External support is a finite opportunity at a real interruption. The
// distressed person waits on that level and still has to survive the road.
// Ability of the bearers is a caller guarantee here; see rescue.mjs for a
// separate explicit multi-person calculation.
export function attemptPickup(r,x){
  const supply=x.support;
  // A cut-off approach only has a path to the mine. A rescue must
  // receive a separate way out from the owner of the map.
  if(r.returned || r.phase!=="return" || !supply || r.state.dead || !r.state.core.level || !r.remaining)return r;
  count(supply.porters,8);count(supply.waitS,5*D);count(supply.pacePct,180,100);
  if(supply.porters<2)return r;
  const waiting=B.travel(r.state,[{level:r.state.core.level,seconds:supply.waitS,activity:"camp",fieldPct:x.field}]);
  const suffix=r.remaining.map(l=>({...l,role:"patient",activity:"march",
    seconds:Math.ceil(l.seconds*supply.pacePct/100)}));
  const carried=waiting.stopped?null:B.travel(waiting.state,suffix,{arrive:true});
  const end=carried??waiting;
  return {...r,phase:end.stopped?"return":"home",returned:!end.stopped,state:end.state,elapsedS:r.elapsedS+waiting.elapsedS+(carried?.elapsedS??0),
    peak:Math.max(r.peak,waiting.peak,carried?.peak??0),pickup:true,waitS:waiting.elapsedS,remaining:end.remaining};
}
// Actual time advances only once. The caller can substitute a new calendar
// by supplying the same deterministic opportunity function on every replay.
export function yearStep(input,events=null,offer=opportunity){
  const c={...input,counts:{...input.counts},reasons:{...input.reasons},annual:[...input.annual]};
  const {name,seed,drive}=c.cfg, job=jobs[name], n=c.counts, y=c.year;
  need(c.ended!=="missing","unresolved");
  count(y,49);
  const before={...n};
  yearsOff(c);
  const breakDay=inspect(c.body);
  // Only after an actual decision to stop. No fictitious recovery if a
  // person went missing underground, no extra advance of the live clock.
  const leave=c.retired && c.off===y?[0,7,30,90,360].map(day=>{
    const v=inspect(B.home(c.body,day*D));
    return {day,pull:round(v.pull),sleep:round(v.poorSleep),fit:v.possible,
      adapt:v.adapt,poison:round(v.poison),wound:round(v.wound)};
  }):null;
  let conditions={};
  if(!c.retired)for(let i=0;i<9;i++){
    const x=offer(name,seed,y,i);
    need(x.at>=y*YEAR && x.at<(y+1)*YEAR,"offer time");
    if(x.at<c.body.core.time){n.refused++;continue;}
    const restS=x.at-c.body.core.time;
    const at=B.home(c.body,restS,conditions);
    const s=B.provision(at,{wardS:x.wardS,aidS:name==="veteran"?8*D:0});
    const v=inspect(s);
    const wish=desire(s,{drive,quote:x.quote,invited:x.invited,homeTie:job.tie});
    const plan=route(x.target,x.days,D,x.field);
    const proposal={year:y+1,slot:i+1,at:x.at,level:x.target,pull:round(v.pull),
      reason:wish.reason,desire:wish.wants,fit:v.possible};
    if(wish.urge)n.requests++;
    if(wish.volunteers)n.volunteer++;
    if(wish.pressure)n.pressure++;
    n.timeOffered++;
    if(!wish.wants || !v.possible){
      if(!wish.wants)n.declined++;else n.refused++;
      note(events,{...proposal,order:wish.wants?"unfit":"stay"});
      continue;
    }
    const f=forecast(s,plan);
    const takeChance=(wish.pressure || wish.urge || name==="hunter") &&
      x.consent<(wish.volunteers?.92:.68) && f.load<=1+job.margin;
    if(!f.ok && !takeChance){
      n.refused++;note(events,{...proposal,order:"veto",prediction:round(f.load)});continue;
    }
    const maxReturn=x.at+f.normal.elapsedS+x.delayS;
    need(maxReturn<(y+1)*YEAR,"cross-year offer");
    const raw=mission(s,plan,{delayS:x.delayS,injuryS:x.injuryS,escort:true});
    const result=attemptPickup(raw,x);
    need(result.state.core.time<=(y+1)*YEAR,"evacuation after calendar end");
    if(result.pickup){
      n.waitRescueS+=result.waitS;
      if(result.returned)n.evacuations++;else n.failedHelp++;
    }
    c.body=result.state;
    const end=inspect(c.body),actualOver=result.peak>1;
    n.trips++;n.daysAway+=result.elapsedS/D;n.workHours+=result.minedS/H;
    if(x.target>=8)n.deep++;
    if(v.poison>.01 || v.tired>.01)n.early++;
    if(!v.clear)n.restBroken++;
    if(c.lastDock!==null){n.waitDays+=(x.at-c.lastDock)/D;n.waitN++;}
    // A task veto below the danger line is distinct from a predicted overload.
    const predictedOver=f.load>1;
    if(predictedOver)n.forecastOver++;
    if(f.ok)n.safeStarts++;
    if(actualOver)n.actualOver++;
    if(actualOver && !predictedOver)n.surprise++;
    if(!actualOver && predictedOver)n.unrealized++;
    if(result.interrupted)n.stops++;
    if(end.pending)n.wave++;
    n.events++;n.sleepSum+=end.poorSleep;if(end.poorSleep>50)n.poorSleep++;
    c.worst=Math.max(c.worst,result.peak);c.peakPull=Math.max(c.peakPull,end.homePull);
    conditions=x.conditions;
    c.lastDock=result.returned?end.time:null;
    const recovery=result.returned?B.ready(c.body,conditions):null;
    if(recovery?.clearS!=null){n.clearN++;n.clearDays+=recovery.clearS/D;}
    if(result.returned && end.mobility==="assisted")n.arrivalsWithHelp++;
    note(events,{...proposal,order:f.ok?"go":"override",prediction:round(f.load),delayS:x.delayS,
      injuryS:x.injuryS,actual:round(result.peak),reportedAt:end.time,returned:result.returned,
      interrupted:result.interrupted,minedH:round(result.minedS/H),poison:round(end.poison),
      sleep:round(end.poorSleep),wardH:round(end.wardS/H),pending:round(end.pending),
      pickup:!!result.pickup,waitRescueS:result.waitS??0,actualOver,predictedOver,needDays:recovery?.clearS==null?null:round(recovery.clearS/D)});
    if(!result.returned){
      n.unfinished++;quit(c,"missing");break;
    }
    n.homecomings++;
  }
  if(n.trips>before.trips)n.yearsActive++;
  if(c.ended!=="missing"){
    c.body=B.home(c.body,(y+1)*YEAR-c.body.core.time,conditions);
  }
  if(!c.retired || c.ended==="missing")n.activeDays+=(c.body.core.time-y*YEAR)/D;
  const last=inspect(c.body);
  c.annual.push({year:y+1,age:breakDay.age,trips:n.trips-before.trips,
    excess:n.actualOver-before.actualOver,forecastOver:n.forecastOver-before.forecastOver,
    stops:n.stops-before.stops,poorSleep:n.poorSleep-before.poorSleep,retired:c.retired,
    pull:round(last.pull),poison:round(last.poison),skill:last.adapt,slow:round(last.slow),
    sleepAtEnd:round(last.poorSleep),fit:last.possible,leave});
  c.year++;
  return c;
}
export function continueCareer(input,years,events=null,offer=opportunity){
  count(years,50,input.year);
  let c=input;
  while(c.year<years && c.ended!=="missing")c=yearStep(c,events,offer);
  return c;
}
export function career(name,seed,drive,years=50,events=null){
  return continueCareer(begin(name,seed,drive),years,events);
}
export function summary(c){
  const n=c.counts;
  return {name:c.cfg.name,drive:c.cfg.drive,seed:c.cfg.seed,years:c.year,active:n.yearsActive,
    trips:n.trips,deep:n.deep,workH:round(n.workHours),events:n.homecomings,
    forecast:n.forecastOver,excess:n.actualOver,surprise:n.surprise,unrealized:n.unrealized,
    missing:n.unfinished,stops:n.stops,saved:n.evacuations,failedHelp:n.failedHelp,early:n.early,wait:round(n.waitDays/Math.max(1,n.waitN)),
    need:round(n.clearDays/Math.max(1,n.clearN)),restBroken:n.restBroken,activeDays:round(n.activeDays),assisted:n.arrivalsWithHelp,
    sleep:round(n.sleepSum/Math.max(1,n.events)),waves:n.wave,peakPull:round(c.peakPull),
    finalPull:round(inspect(c.body).pull),pressure:n.pressure,requests:n.requests,volunteer:n.volunteer,
    firstLeave:c.firstLeave,reason:c.retired,returns:n.returns,worst:round(c.worst)};
}
// For the stock calendar verify a compact save by replay instead of trusting
// user-supplied states or accepting a duplicate hit, ward allocation or order.
export function resumeCareer(packet){
  const c=typeof packet==="string"?JSON.parse(packet):packet;
  need(c?.version==="depth.career.2","career version");
  const {name,seed,drive}=c.cfg;
  const rebuilt=career(name,seed,drive,count(c.year,50));
  need(JSON.stringify(rebuilt)===JSON.stringify(c),"career diverged");
  return rebuilt;
}

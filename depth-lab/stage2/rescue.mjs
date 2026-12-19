import * as B from "./body.mjs";
import {leg,route} from "./plans.mjs";
const {D,H,count,need,inspect,travel,home,round}=B;
export const request=Object.freeze({
  event_id:"dara-8-01",kind:"help_request",captain_id:"dara",party_id:"dara-party",
  messenger_id:"scout-1",level:8,last_known_place:"fork-8",delivered_at_place:"outpost",
  due_at_s:86400,observed_at_s:90000,delivered_at_s:108000,
  report:"Обратный путь перекрыт, нужна помощь"
});
export function order(event=request,choice="help",hours=24){
  const decided_at_s=event.delivered_at_s+H;
  return {event_id:event.event_id,choice,decided_at_s,
    arrived_at_s:choice==="help" && hours!==null?decided_at_s+count(hours,240,1)*H:null};
}
export function checkEvent(e,c){
  B.fields(e,Object.keys(request));
  for(const key of ["event_id","captain_id","party_id","messenger_id","last_known_place","delivered_at_place","report"])
    need(typeof e[key]==="string" && e[key].length>0 && e[key].length<=1024,"event");
  need(e.kind==="help_request" && e.level===8 && e.captain_id!==e.messenger_id,"fork");
  count(e.due_at_s);count(e.observed_at_s);count(e.delivered_at_s);
  need(e.observed_at_s<=e.delivered_at_s,"chronology");
  B.fields(c,["event_id","choice","decided_at_s","arrived_at_s"]);
  need(e.event_id===c.event_id && ["help","decline","ignore"].includes(c.choice),"choice");
  count(c.decided_at_s);need(c.decided_at_s>=e.delivered_at_s,"early decision");
  if(c.arrived_at_s!==null){
    count(c.arrived_at_s);
    need(c.choice==="help" && c.arrived_at_s>c.decided_at_s,"false arrival");
  }
}
// Number of carriers and times are supplied cases, not calculations of cargo or food.
export const defaults=Object.freeze({
  transferH:72,bandage:true,drop:true,split:false,carry:true,path:"detour",
  woundDays:16,ambush:false,helpers:2,self:false,holdH:168,mode:"recover"
});
function conditions(input){
  const {roads,...opts}=input;
  B.fields(opts,Object.keys(defaults));
  const o={...defaults,...opts};
  for(const k of ["bandage","drop","split","carry","ambush","self"])need(typeof o[k]==="boolean",k);
  count(o.transferH,96);count(o.helpers,2,1);count(o.woundDays,100);count(o.holdH,720,6);
  need(B.variants.includes(o.mode) && ["quick","detour"].includes(o.path),"path or experiment");
  return {...o,roads:roads??{
    quick:[leg(7,18*H,"rush"),leg(6,D,"rush"),leg(5,D),leg(4,D),leg(3,D),leg(2,D),leg(1,D)],
    detour:[leg(7,36*H),leg(6,36*H),leg(5,36*H),leg(4,2*D),leg(3,2*D),leg(2,2*D),leg(1,2*D)]
  }};
}
export function scene(event=request,mode="recover",woundDays=16){
  const p=route(8,5.75);
  const known=[...p.down,p.work];
  const start=(id,skill,wardS,used)=>{
    const a=B.person({}, {skill},{id,mode});
    const v=travel(a,used);
    need(!v.stopped,"starting history");
    // Unique grant at the scenario boundary, no replenishment mid-rescue.
    v.state.core.wardS=wardS;return v.state;
  };
  const dara=start(event.captain_id,80,96*H,known);
  dara.stock.kits=1;
  const gart=B.injury(start("depth-gart",42,0,known),count(woundDays,100)*D);
  const scout=start(event.messenger_id,68,72*H,known);
  const helper=(id)=>start(id,65,6*D,[leg(2,dara.core.time-2*D),leg(7,2*D)]);
  const group={dara,gart,scout,left:helper("depth-left"),right:helper("depth-right")};
  need(new Set(Object.values(group).map(a=>a.id)).size===5,"duplicate person");
  return group;
}
function point(a){
  const v=inspect(a);
  return {poison:round(v.poison),tired:round(v.tired),load:round(v.load),walk:v.mobility,
    pull:round(v.pull,1),wound:round(v.wound),wardH:round(v.wardS/H,1),after:round(v.after),
    delayed:round(v.pending),mark:v.mark,lasting:round(v.lasting),dead:v.dead,level:v.level};
}
function record(group){return Object.fromEntries(Object.entries(group).map(([k,a])=>[k,point(a)]));}
function run(event,c,o,initial){
  const at=event.observed_at_s, msg=event.delivered_at_s;
  B.fields(initial,["dara","gart","scout","left","right"]);
  const g=Object.fromEntries(Object.entries(initial).map(([k,v])=>[k,B.restore(v)]));
  need(g.dara?.id===event.captain_id && g.scout?.id===event.messenger_id &&
    new Set(Object.values(g).map(a=>a.id)).size===5 && g.gart?.core.level===event.level &&
    g.dara.core.level===event.level,"scene");
  need(Object.values(g).every(a=>a.mode===o.mode && !a.dead),"mode of saved scene");
  const roads=o.roads;
  for(const name of ["quick","detour"]){
    const road=roads[name];
    need(Array.isArray(road) && road.length>0 && road.every(l=>l.seconds>0) &&
      road[0].level===7 && road[0].seconds>=6*H && road.at(-1).level===1,"escape route");
  }
  const epoch=g.dara.core.time;
  need(Object.values(g).every(a=>a.core.time===epoch),"common clock");
  const log=[];
  // Only committed seconds count. In particular a speculative full leg
  // cut short by another person's stop cannot increase anyone's peak.
  const peaks=new Map(Object.values(g).map(a=>[a.id,inspect(a).load]));
  function commit(r){
    const a=r.state;
    peaks.set(a.id,Math.max(peaks.get(a.id),r.peak,inspect(a).load));
    return a;
  }
  function atCamp(a,s){
    return s===0||a.dead?a:commit(travel(a,[leg(a.core.level,s,"camp")]));
  }
  let now=at, encounter=false, scouted=false, reason="", cause="", advanceReport=null;
  function note(kind,keys,when=now){
    log.push({at_s:when,kind,who:keys});

  }
  const clockOf=a=>at+a.core.time-epoch;
  note("request",["dara","gart","scout"]);
  // The messenger's journey is common to all interventions.
  const reportRun=travel(g.scout,[leg(7,msg-at)]);
  g.scout=commit(reportRun);
  need(!reportRun.stopped && clockOf(g.scout)===msg,"messenger did not reach outpost");
  note("delivered",["scout"],msg);
  const pair=["dara","gart"];
  if(o.transferH){
    [g.dara,g.gart]=B.transfer(g.dara,g.gart,o.transferH*H);
    note("ward",pair);
  }
  if(o.bandage && g.gart.core.woundS){
    [g.dara,g.gart]=B.firstAid(g.dara,g.gart);
    for(const k of pair)commit({state:g[k],peak:0});
    now+=2*H;note("first-aid",pair);
  }
  // A prearranged departure time cannot depend on a future arrival.
  const cutoff=at+Math.min(o.holdH,o.self?12:o.holdH)*H;
  const comes=c.arrived_at_s!==null && c.arrived_at_s<=cutoff;
  const own=o.self && !comes;
  const moveAt=comes?Math.max(now,c.arrived_at_s):cutoff;
  for(const k of pair)g[k]=atCamp(g[k],moveAt-now);
  now=moveAt;

  note("decision",[],c.decided_at_s);
  let crew=[...pair], hands=[];
  const helpers=o.helpers===1?["left"]:["left","right"];
  const endMain=()=>Math.max(...pair.map(k=>clockOf(g[k])));
  if(comes){
    // Outpost and a neighbouring expedition are assumed to be on level 7.
    // The scouts at the outpost remain separate from the two relief bearers.
    for(const k of helpers){
      g[k]=atCamp(g[k],c.decided_at_s-at);
      const approach=travel(g[k],[leg(8,c.arrived_at_s-c.decided_at_s)]);
      need(!approach.stopped,"arrival needs another approach");
      g[k]=atCamp(commit(approach),now-c.arrived_at_s);
    }
    crew.push(...helpers);encounter=true;note("contact",crew);
    if(o.split){
      const lead=helpers.at(-1);
      const ahead=travel(g[lead],[leg(7,6*H,"rush")]);
      g[lead]=commit(ahead);
      crew=crew.filter(k=>k!==lead);
      for(const k of crew)g[k]=atCamp(g[k],6*H);
      now+=6*H;
      note("advance-scout",[lead]);
      if(!ahead.stopped){
        scouted=true;
        const road=o.roads[o.path];
        const detached=travel(g[lead],[leg(7,Math.max(0,road[0].seconds-6*H)),...road.slice(1)],{arrive:true});
        g[lead]=commit(detached);
        if(!detached.stopped)advanceReport=clockOf(g[lead]);
        note("separate-route",[lead],clockOf(g[lead]));
      }
    }
  }
  const departure=record(g);
  // A separate convoy escorts the messenger by the supplied detour from
  // level 7. It cannot provide hands at the fork or confirm the party's fate.
  const courier=travel(g.scout,o.roads.detour.map(l=>({...l,role:"assisted"})),{arrive:true});
  g.scout=commit(courier);
  note("messenger-return",["scout"],clockOf(g.scout));
  const helpersReady=()=>crew.filter(k=>k!=="gart" && inspect(g[k]).mobility==="walk");
  const available=(()=>{const list=helpersReady();return o.drop?list:list.slice(1);})();
  if(!comes && !own)reason="no-contact";
  else if(pair.some(k=>g[k].dead))reason="death";
  else if(crew.some(k=>inspect(g[k]).mobility==="critical"))reason="critical";
  else if(o.carry && available.length<2)reason="hands";
  else if(!o.carry && ["carry","disabled"].includes(inspect(g.gart).mobility))reason="no-walk";
  else if(!o.carry && inspect(g.gart).mobility==="assisted" && available.length===0)reason="escort";
  if(!reason){
    hands=o.carry?available.slice(-2):[];
    note(o.carry?"litter":"on-foot",crew);
    const road=o.roads[o.path];

    for(let i=0;i<road.length;i++){
      const legFor=k=>({...road[i],role:hands.includes(k)?"porter":k==="gart"&&o.carry?"patient":"assisted",
        activity:k==="gart" && o.carry?"march":road[i].activity});
      const runLeg=(k,n)=>travel(g[k],[{...legFor(k),seconds:n}]);
      const results=crew.map(k=>runLeg(k,road[i].seconds));
      const seconds=Math.min(...results.map(r=>r.elapsedS));
      const blocked=results.findIndex(r=>r.stopped && r.elapsedS===seconds);
      for(let j=0;j<crew.length;j++){
        const k=crew[j];
        g[k]=commit(results[j].elapsedS===seconds?results[j]:runLeg(k,seconds));
      }
      now+=seconds;
      note("level-"+road[i].level,crew);
      if(blocked!==-1){
        reason=results[blocked].reason;cause=crew[blocked];break;
      }
      // A replaceable injury supplied by a combat scenario, no combat rolls.
      if(i===0 && o.ambush && o.path==="quick" && !scouted){
        const hurt=hands[0]??"dara";
        g[hurt]=B.injury(g[hurt],18*D);
        note("obstacle",[hurt]);reason="casualty";cause=hurt;break;
      }
    }
    if(!reason){
      for(const k of crew)g[k]=commit(travel(g[k],[],{arrive:true}));
      note("surface",crew);
    }
  }
  const resolved=Math.max(c.decided_at_s,endMain());
  const outcome=pair.some(k=>g[k].dead)?"loss":!reason?"evacuated":encounter?"blocked":"unreached";
  const result={event_id:event.event_id,resolved_at_s:resolved,outcome};
  const participants={};
  for(const k of Object.keys(g)){
    if(!pair.includes(k) && k!=="scout" && !(encounter && helpers.includes(k)))continue;
    const a=g[k],landed=!a.core.level && !a.dead;
    participants[k]={id:a.id,start:point(initial[k]),departure:departure[k],end:point(a),last_at_s:clockOf(a),
      peak:round(peaks.get(a.id),6),over:peaks.get(a.id)>1,
      deltaP:round(inspect(a).poison-inspect(initial[k]).poison),
      ready:landed?B.ready(a):null,day90:landed?point(home(a,90*D)):null};
  }
  const over=Object.keys(participants).filter(k=>participants[k].over);
  const withinReserve=outcome==="evacuated" && !over.length;
  return {result,reason,cause,encounter,hands,participants,over,withinReserve,log:log.sort((a,b)=>a.at_s-b.at_s),
    report_at_s:outcome==="evacuated"?resolved:null,advance_at_s:advanceReport,
    states:Object.fromEntries(Object.keys(participants).map(k=>[k,g[k]]))};
}
export function rescue(event=request,decision=order(event),input={},snapshot=null,expectedHours=24){
  checkEvent(event,decision);
  const o=conditions(input), start=snapshot??scene(event,o.mode,o.woundDays);
  const eta=decision.choice==="help"?decision.decided_at_s+count(expectedHours,240,1)*H:null;
  const estimate=run(event,{...decision,arrived_at_s:eta},{...o,ambush:false},start);
  const actual=o.ambush || eta!==decision.arrived_at_s?run(event,decision,o,start):estimate;
  return {event,decision,forecast:{eta_at_s:eta,outcome:estimate.result.outcome,withinReserve:estimate.withinReserve,people:estimate.participants},
    ...actual};
}
export function information(r,time){
  count(time);
  const e=r.event;
  if(time<e.delivered_at_s)return time>=e.due_at_s?{stage:"overdue"}:{stage:"none"};
  const report={stage:"message",event_id:e.event_id,report:e.report,observed_at_s:e.observed_at_s,
    delivered_at_s:e.delivered_at_s,last_known_place:e.last_known_place};
  if(time>=r.decision.decided_at_s)report.choice=r.decision.choice;
  if(r.advance_at_s!==null && time>=r.advance_at_s)report.advance="seen-at-fork";
  if(r.report_at_s!==null && time>=r.report_at_s)return {...report,stage:"confirmed",outcome:r.result.outcome};
  return report;
}
// First rejected arrival under the specified conditions, not a deadline imposed by the event.
export function windowHours(event=request,input={},max=168){
  count(max,240,1);
  const o=conditions(input), initial=scene(event,o.mode,o.woundDays);
  let firstUnsafe=null,over=[];
  for(let h=1;h<=max;h++){
    const r=run(event,order(event,"help",h),o,initial);
    if(firstUnsafe===null && (!r.encounter || !r.withinReserve)){firstUnsafe=h;over=r.over;}
    if(!r.encounter || r.result.outcome!=="evacuated")return {last:h-1,refused:h,
      reason:!r.encounter?"no-contact":r.reason,lastSafe:firstUnsafe-1,firstUnsafe,over};
  }
  return {last:max,refused:null,reason:null,lastSafe:firstUnsafe===null?max:firstUnsafe-1,firstUnsafe,over};
}

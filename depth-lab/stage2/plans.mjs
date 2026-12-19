import * as B from "./body.mjs";
const {D,H,inspect,need,count,clamp,round}=B;
export function leg(level,seconds,activity="march"){return {level,seconds,activity};}
// Replaceable estimates of occupancy, not a pathfinder.
export function route(level=8,days=5,delayS=D,fieldPct=100){
  count(level,15,1);count(delayS);count(fieldPct,200);
  const down=[],back=[];
  for(let j=1;j<level;j++){
    down.push({...leg(j,j<=3?D:2*D),fieldPct});
    back.unshift({...leg(j,2*D),fieldPct});
  }
  return {down,work:{...leg(level,count(Math.round(days*D)),"work"),fieldPct},back,delayS};
}
export function legs(plan,delayS=0){
  B.fields(plan,["down","work","back","delayS","availableS"]);
  const {down,work,back}=plan;
  need(work?.activity==="work" && [undefined,"mine"].includes(work.role),"mine requires work");
  if(plan.availableS!==undefined)count(plan.availableS);
  count(plan.delayS??0);
  need(Array.isArray(down) && Array.isArray(back) && (work.level===1 || back.some(x=>x.seconds>0)),"return missing");
  return [...down,work,...(count(delayS)?[{...leg(work.level,delayS,"camp"),fieldPct:work.fieldPct}]:[]),...back];
}
export function forecast(a,plan){
  const v=inspect(a), normal=legs(plan),delayed=legs(plan,plan.delayS);
  const f=ls=>{
    const r=B.travel(a,ls,{arrive:true,preview:true});
    const slack=(plan.availableS??Infinity)-r.elapsedS;
    const ok=r.peak<=1 && slack>=0 && !r.stopped && !v.wound && !r.firstUnavailable;
    const reason=slack<0?"time":v.wound?"wound":r.peak<=1 && r.firstUnavailable?"task":r.reason;
    return {ok,load:r.peak,elapsedS:r.elapsedS,reason,firstUnavailable:r.firstUnavailable,
      poison:inspect(r.state).poison};
  };
  const n=f(normal),d=plan.delayS?f(delayed):n;
  const worse=!n.ok && d.ok?n:n.ok===d.ok && n.load>=d.load?n:d;
  return {ok:n.ok && d.ok,normal:n,delayed:d,load:worse.load,reason:worse.reason};
}
export function mission(a,plan,{delayS=0,log=false,injuryS=0,escort=false}={}){
  count(delayS);count(injuryS);need(typeof escort==="boolean","escort");
  legs(plan,delayS);
  const start=inspect(a);
  need(start.possible,"physical gate");
  const out=B.travel(a,[...plan.down,plan.work],{log});
  const stop=out.stopped, hit=injuryS>0 && !stop;
  const s=hit?B.injury(out.state,injuryS):out.state;
  const done=out.index===plan.down.length+1;
  const minedS=done?plan.work.seconds:out.index===plan.down.length?
    Math.max(0,out.elapsedS-plan.down.reduce((x,l)=>x+l.seconds,0)):0;
  // A work interruption can leave under its own power. A halted approach
  // has no implied escape route. Ask the owner for a real route or rescue.
  if(out.state.dead || out.index<plan.down.length)
    return {...out,phase:"approach",completed:false,returned:false,minedS,interrupted:true};
  const homeward=legs(plan,stop?0:delayS).slice(plan.down.length+1).map(l=>
    escort && !l.role && ["march","rush"].includes(l.activity??"march") ? {...l,role:"assisted"}:l);
  const back=B.travel(s,homeward,{arrive:true,log});
  return {state:back.state,phase:back.stopped?"return":"home",completed:!stop && !back.stopped,returned:!back.stopped,
    interrupted:stop || back.stopped,reason:hit?"wound":back.stopped?back.reason:out.reason,
    elapsedS:out.elapsedS+back.elapsedS,minedS,peak:Math.max(out.peak,back.peak),
    points:log?[...out.points,...back.points]:[],remaining:back.remaining};
}
export function waitFor(a,plan,options={},wardS=14*D,horizon=60){
  count(horizon,730);
  for(let d=0;d<=horizon;d++){
    const s=B.provision(B.home(a,d*D,options),{wardS});
    if(inspect(s).possible && forecast(s,plan).ok)return d;
  }
  return null;
}
export function pressure(input){
  // Values are quoted by the caller in copper coins. No transfers here.
  const x={cash:100,daily:2,wage:0,obligation:0,dueInS:30*D,fee:0,...input};
  B.fields(x,["cash","daily","wage","obligation","dueInS","fee"]);
  for(const n of Object.values(x))count(n);
  const days=Math.min(14,Math.ceil(x.dueInS/D));
  const balance=x.cash+(x.wage-x.daily)*days-(x.dueInS<=14*D?x.obligation:0)-x.fee;
  return {balance,days,urgent:balance<0,reason:balance<0?(x.dueInS<=14*D && x.obligation?"debt":"expenses"):"none"};
}
export function desire(a,{drive="memory",quote={},invited=false,homeTie=0}={}){
  const v=inspect(a), funds=pressure(quote);
  need(["off","memory","legacy"].includes(drive),"drive");
  const motive=drive==="off"?0:drive==="legacy"?v.legacyPull:v.pull;
  const urge=motive>=36+homeTie, money=funds.urgent;
  const reason=money?funds.reason:urge?"pull":invited?"invitation":"rest";
  const wants=money || urge || invited;
  return {wants,reason,urge,pressure:money,volunteers:urge && motive>50+homeTie,score:motive,
    line:money?"Мне скоро платить. Дай место в следующем выходе.":
      urge?"Завтра я в строю. Здесь всё равно не усну.":invited?"Если лекарь отпустит, пойду.":"Дайте ещё пару тихих ночей."};
}
export function visible(a){
  const v=inspect(a);
  return {walking:v.mobility,wound:v.wound>0,sign:v.dead?"lost":v.magic>1.1?"changed":v.poison>=8?"shake":
    v.poison>2?"taste":"none",sleep:v.poorSleep>=35?"broken":v.poorSleep>=18?"short":"quiet",
    hands:v.coordination<.82?"unsteady":"steady"};
}
// The healer sees a coarse measurement of projected strain. Conditional on
// the supplied route and delay envelope; exact model values stay private.
export function opinion(a,plan,{uncertainty=5,bias=0}={}){
  count(uncertainty,20,3);count(bias,uncertainty-3,3-uncertainty);
  const v=inspect(a);
  if(!v.possible)return {advice:"rest",range:null};
  const f=forecast(a,plan), bucket=5*Math.round((100*f.load+bias)/5);
  const range=[Math.max(0,bucket-uncertainty),bucket+uncertainty];
  return {advice:f.reason==="time"?"time":f.reason==="task"?"task":range[1]<=100?"go":range[0]>100?"wait":"uncertain",range};
}
export function brief(a,{plan=route(),short=route(4),intent={},exam={}}={}){
  const wish=desire(a,intent);
  return {words:wish.line,signs:visible(a),target:opinion(a,plan,exam),short:opinion(a,short,exam)};
}
export function blind(view){
  if(view.target.advice==="go")return "risk";
  if(view.short.advice==="go")return "short";
  return "wait";
}
export function gart({history=24,p={},mode="recover",id="depth-gart"}={}){
  count(history,250);
  const plan=route();
  let s=B.person(p,{}, {id,mode});
  for(let i=0;i<=history;i++){
    const r=mission(B.provision(s,{wardS:14*D}),plan);
    need(r.returned,"history cannot be replayed");
    s=i<history?B.home(r.state,11*D):r.state;
  }
  return s;
}
export function captain(dock,{choice="wait",days=7,conditions={},delayS=D,wardS=14*D,
    drive="memory",quote={},plan=route(),short=route(4),replacement=null,escort=true}={}){
  need(["wait","short","risk","replace"].includes(choice),"captain");
  count(days,180);count(delayS,30*D);
  const equip=s=>B.provision(s,{wardS});
  const tomorrow=equip(B.home(dock,days*D,conditions));
  const view=brief(tomorrow,{plan,short,intent:{drive,quote}});
  let traveller=tomorrow, departureDay=days;
  if(choice==="wait"){
    const d=waitFor(tomorrow,plan,conditions,wardS);
    if(d===null)return {choice,view,blocked:"no-window",tomorrow};
    traveller=equip(B.home(tomorrow,d*D,conditions));departureDay+=d;
  }else if(choice==="replace"){
    const other=replacement??B.person({},{},{id:"depth-replacement"});
    need(other.id!==dock.id,"same person");
    traveller=equip(other);
  }
  const routeNow=choice==="short"?short:plan, possible=inspect(traveller).possible;
  if(!possible)return {choice,view,blocked:"not-fit",tomorrow};
  const expected=forecast(traveller,routeNow), actual=mission(traveller,routeNow,{delayS,log:true,escort});
  const left=choice==="replace"?B.home(tomorrow,actual.elapsedS,conditions):actual.state;
  return {choice,view,tomorrow,departureDay,traveller:traveller.id,expected,actual,original:left,
    rest:actual.returned?B.ready(actual.state):null};
}

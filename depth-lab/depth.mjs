// №05. One human, one clock. Gameplay hypotheses for an old labyrinth.
// All persistent quantities are integers. No real-time timers or random rolls.
export const DAY = 86400, HOUR = 3600;
const Q = 10000, D = DAY * Q;
const OLD = 100 * 365 * DAY;
export const LIMIT = Object.freeze({magic:12.5, fatigue:3, depart:4});
export const FIELD = Object.freeze([0, .02,.04,.07,.12,.24,.40,.62,1.10,
  1.48,1.95,2.50,3.10,3.75,4.45,5.2]); // 9..15 are stress fixtures only
const EXERTION = Object.freeze({march:360, work:850, camp:-5000, rush:3400});
const HABIT = [0,-5,-4,0,2,8,17,31,56,70,80,90,100,110,120,130];
const TIER = 40 * DAY; // 4 ticks/s at L8. One tier per 10 deep days.
function check(ok, field) {
  if (!ok) throw new RangeError("depth.v1 / " + field);
}
function integer(n, key, max=OLD, min=0) {
  check(Number.isSafeInteger(n) && n >= min && n <= max, key);
  return n;
}
function record(x, keys) {
  check(x && Object.getPrototypeOf(x)===Object.prototype &&
    Object.keys(x).every(k=>keys.includes(k)), "unknown property");
}
function sum(a) { return a.reduce((x,y)=>x+y,0); }
function clamp(x,max) { return Math.min(max,Math.max(0,x)); }
function validate(s) {
  record(s, ["version","time","level","skill","wardPct","wardS","fieldPct","reliefPct",
    "bound","loose","fatigue","woundS","adapt","habit","wear","manaS"]);
  check(s.version==="depth.v1","version");
  integer(s.time,"clock");
  integer(s.level,"level",15);
  integer(s.skill,"skill",100);
  integer(s.wardPct,"wardPct",60);
  integer(s.wardS,"wardS");
  integer(s.fieldPct,"fieldPct",200);
  integer(s.reliefPct,"reliefPct",200);
  integer(s.bound,"bound",OLD*Q*20);
  check(Array.isArray(s.loose) && s.loose.length===16 && s.loose[0]===0,"loose");
  for (const x of s.loose) integer(x,"loose[]",OLD*Q);
  check(s.bound+sum(s.loose)<=OLD*Q*20,"total");
  integer(s.fatigue,"fatigue",OLD*Q*20);
  integer(s.woundS,"woundS");
  integer(s.adapt,"adapt",10*TIER);
  integer(s.habit,"habit",1000*DAY);
  integer(s.wear,"wear",30*D);
  integer(s.manaS,"manaS",4*DAY);
  return s;
}
export function create(options={}) {
  record(options,["skill","wardPct","wardS","fieldPct","reliefPct","manaS"]);
  return validate({version:"depth.v1",time:0,level:0,skill:50,wardPct:20,
    wardS:14*DAY,fieldPct:100,reliefPct:100,bound:0,loose:Array(16).fill(0),
    fatigue:0,woundS:0,adapt:0,habit:0,wear:0,manaS:4*DAY,...options});
}
export function restore(data) {
  const s = validate(typeof data === "string" ? JSON.parse(data) : data);
  return {...s,loose:[...s.loose]};
}
// Explicit allocation by world owner. Replaces remaining seconds, never adds.
export function equip(state,wardS) {
  const s=restore(state);
  check(s.level===0,"equip on surface");
  s.wardS=integer(wardS,"wardS");
  return s;
}
export function injure(state,seconds) {
  const s=restore(state);
  s.woundS=integer(s.woundS+integer(seconds,"seconds"),"woundS");
  return s;
}
function burden(s) { return s.bound+sum(s.loose); }
function read(s,p=burden(s)) {
  const poison=p/D, fatigue=s.fatigue/D, wear=s.wear/(10*D);
  const wound=s.woundS/DAY;
  const magic=poison+wear;
  const load=Math.max(magic/LIMIT.magic,fatigue/LIMIT.fatigue);
  const reason=wound ? "wound" : magic/LIMIT.magic>=fatigue/LIMIT.fatigue ? "magic" : "fatigue";
  const pull=Math.min(100,(s.habit/(10*DAY)+wear*6)*Math.max(0,1-s.level/8));
  return {poison, fatigue, wound, wear, magic, pull, load, reason,
    tier:Math.floor(s.adapt/TIER), wardS:s.wardS, level:s.level, time:s.time,
    possible:!s.level && !wound && poison<=LIMIT.depart && fatigue<=.75,
    clear:!s.level && !wound && !p && !s.fatigue};
}
export function status(state) { return read(validate(state)); }
// No instant discount. Ward time, mana and time spent in care are conserved.
function drain(s,amount) {
  for (let l=15;l>0 && amount;l--) {
    const n=Math.min(s.loose[l], amount);
    s.loose[l]-=n;
    amount-=n;
  }
  s.bound=Math.max(0,s.bound-amount);
}
export function rest(state,seconds,aid="none") {
  const s=restore(state);
  check(s.level===0,"rest on surface");
  check(["none","healer","temple"].includes(aid),"aid");
  integer(seconds,"seconds");
  s.time=integer(s.time+seconds,"clock");
  const healing = aid==="healer" ? Math.min(seconds,s.manaS,Math.ceil(burden(s)/13000)) : 0;
  // Only actual days outside healer care replenish personal reserve.
  s.manaS=Math.min(4*DAY, s.manaS-healing+(aid==="healer" ? 0 : seconds));
  drain(s, seconds*(aid==="temple"?11000:Q)+healing*3000);
  s.fatigue=Math.max(0,s.fatigue-Q*seconds);
  s.woundS=Math.max(0,s.woundS-seconds);
  s.habit=Math.max(0,s.habit-20*seconds);
  s.adapt=Math.max(0,s.adapt-seconds);
  s.wear=Math.max(0,s.wear-2000*seconds);
  return s;
}
function cross(s,to) {
  // One shock for each actual boundary. Applies to a direct jump as well.
  for (let l=Math.max(to,s.level);l>Math.min(to,s.level);l--)
    s.fatigue+=Math.round(240*l*(1-s.skill/125))*Q;
  s.level=to;
}
function advanceField(s,leg,observe,totals) {
  const {level,seconds,activity="march"}=leg;
  record(leg,["level","seconds","activity"]);
  integer(level,"level",15,1);
  check(typeof activity==="string" && Object.hasOwn(EXERTION,activity),"activity");
  if (!integer(seconds,"seconds")) return;
  cross(s,level);
  observe();
  const gain = s.fieldPct===0 ? 0 : clamp(level-4,4);
  let remaining=seconds;
  while (remaining>0) {
    const shield=level>=6 && s.wardPct>0 && s.wardS>0 && s.fieldPct>0;
    const tier=Math.floor(s.adapt/TIER);
    let span=shield ? Math.min(remaining,s.wardS) : remaining;
    if (gain && tier<10) span=Math.min(span,Math.ceil(((tier+1)*TIER-s.adapt)/gain));
    const rate=Math.round(Q*FIELD[level]*1.35*(s.fieldPct/100)*
      (1-s.skill/500)*(1-tier/100)*(shield?1-s.wardPct/100:1));
    const mobile=Math.round(rate*Math.min(.35,.04+.008*level));
    // Stop exactly at each change of slope, even for non-hourly saves.
    const loss=[];
    for (let l=level+1;l<=15;l++) {
      if (!s.loose[l] || !s.reliefPct) continue;
      const speed=(l-level)*2*s.reliefPct;
      span=Math.min(span,Math.max(1,Math.floor(s.loose[l]/speed)));
      loss.push([l,speed]);
    }
    const before=burden(s);
    for (const [l,speed] of loss) {
      const n=Math.min(s.loose[l],speed*span);
      s.loose[l]-=n;
      totals.relief+=n;
    }
    s.bound+=(rate-mobile)*span;
    s.loose[level]+=mobile*span;
    totals.gross+=rate*span;
    // Wear tracks positive changes above the acute limit.
    const after=burden(s);
    s.wear=Math.min(30*D,s.wear+Math.max(0,after-Math.max(LIMIT.magic*D,before)));
    s.adapt=Math.min(10*TIER,s.adapt+gain*span);
    const habitRate=HABIT[level];
    s.habit=clamp(s.habit+span*(habitRate>0 ?
      Math.round(habitRate*s.fieldPct/100*(shield?1-s.wardPct/100:1)) : habitRate),1000*DAY);
    s.fatigue=Math.max(0,s.fatigue+EXERTION[activity]*span);
    if (shield) s.wardS-=span;
    s.time=integer(s.time+span,"clock");
    remaining-=span;
    observe();
  }
}
// Route legs occupy actual levels. land=true explicitly crosses to the surface.
export function run(state,legs,{land=false,trace=false}={}) {
  const s=restore(state), initialWard=s.wardS, totals={gross:0,relief:0}, points=[];
  check(Array.isArray(legs) && typeof land==="boolean" && typeof trace==="boolean","route");
  const start=read(s);
  let peak=start;
  function observe() {
    const v=read(s);
    if (trace) points.push(v);
    if (v.load>peak.load) peak=v;
  }
  if (trace) points.push(start);
  for (const leg of legs) advanceField(s,leg,observe,totals);
  if (land && s.level) {cross(s,0);observe();}
  const end=read(validate(s));
  return {state:s,start,end,peak,points,ok:!s.woundS && peak.load<=1,
    reason:s.woundS?"wound":peak.reason, gross:totals.gross/D,relief:totals.relief/D,
    wardSpentS:initialWard-s.wardS};
}

// A plan consists of the known approach, one optional work interval,
// a return route and an optional delay at the site before returning.
export function month() {
  const leg = (level,days)=>({level,seconds:days*DAY,activity:"march"});
  return {down:[1,1,1,2,2,2,2].map((d,i)=>leg(i+1,d)),
    work:{level:8,seconds:5*DAY,activity:"work"},
    back:[7,6,5,4,3,2,1].map(l=>leg(l,2)), delayS:DAY};
}
export function forecast(state,plan,{extraS=0,reserve=false,trace=false}={}) {
  record(plan,["down","work","back","delayS","availableS"]);
  const {down,work,back,delayS=0,availableS=OLD}=plan;
  check(Array.isArray(down) && Array.isArray(back) && back.some(l=>l.seconds>0),"return required");
  integer(delayS,"delayS");
  integer(availableS,"availableS");
  integer(work.seconds,"work.seconds");
  const legs=[...down,{...work,seconds:work.seconds+integer(extraS,"extraS")}];
  if (reserve) legs.push({level:work.level,seconds:delayS,activity:"camp"});
  const result=run(state,[...legs,...back],{land:true,trace});
  const slackS=availableS-(result.state.time-result.start.time);
  if (slackS<0) { result.ok=false; result.reason="time"; }
  return {...result,slackS};
}
// Assess both an uneventful trip and a delay: camp can *reduce* fatigue.
function assess(state,plan,extraS=0) {
  const normal=forecast(state,plan,{extraS});
  const delayed=plan.delayS?forecast(state,plan,{reserve:true,extraS}):normal;
  const worst=(!normal.ok && delayed.ok) || (normal.ok===delayed.ok &&
    normal.peak.load>=delayed.peak.load) ? normal : delayed;
  return {ok:normal.ok && delayed.ok,normal,delayed,worst};
}
export function decision(state,plan,shiftS=DAY) {
  integer(shiftS,"shiftS",OLD,1);
  const now=assess(state,plan);
  const next=assess(state,plan,shiftS);
  const action=!now.normal.ok?"assist":!now.ok?"reserve":!next.ok?"return":"work";
  return {action,now,next,reason:(now.ok?next:now).worst.reason};
}
// Exact physical dates, then scan calendar departures. Immunity can fade
// during a long wait, so a failed route is not assumed to be monotone.
export function recovery(state,plan,{aid="none",wardS=0,horizon=90}={}) {
  const s=rest(state,0,aid);
  integer(wardS,"wardS");
  integer(horizon,"horizon",730);
  function timeFor(target) {
    const n=Math.max(0,burden(s)-target*D);
    if (aid==="temple") return Math.ceil(n/11000);
    const t=aid==="healer"?Math.min(s.manaS,Math.ceil(n/13000)):0;
    return t+Math.max(0,Math.ceil((n-13000*t)/Q));
  }
  const physical=(maxP,maxF)=>Math.max(0,timeFor(maxP),s.woundS,
    Math.ceil((s.fatigue-maxF*D)/Q));
  const possibleS=physical(LIMIT.depart,.75);
  const fullS=physical(0,0), poisonS=timeFor(0), fatigueS=Math.ceil(s.fatigue/Q);
  let readyDay=null, lastRejectedReason=null;
  for(let day=Math.ceil(possibleS/DAY);day<=horizon;day++) {
    const candidate=equip(rest(s,day*DAY,aid),wardS);
    const result=assess(candidate,plan);
    if(result.ok) {readyDay=day;break;}
    lastRejectedReason=result.worst.reason;
    // Without adaptation, wear or acute burden, waiting cannot help the route.
    if(candidate.wear===0 && read(candidate).clear && candidate.adapt===0) break;
  }
  return {possibleS,readyDay,fullS,poisonS,fatigueS,woundS:s.woundS,lastRejectedReason};
}

// Scan whole-hour options from zero, stopping at the first missed return.
// At an actual site use the current state and down:[] to avoid double charge.
export function workWindow(state,plan,maxHours=336) {
  integer(maxHours,"maxHours",1440);
  for(let h=0;h<=maxHours;h++){
    const choice=assess(state,{...plan,work:{...plan.work,seconds:h*HOUR}});
    if(!choice.ok) return {hours:h===0?null:h-1,firstRejected:h,
      reason:choice.worst.reason,level:choice.worst.reason==="wound"?choice.worst.start.level:
        choice.worst.reason==="time"?null:choice.worst.peak.level};
  }
  return {hours:maxHours,firstRejected:null,reason:null,level:null};
}

// A suggested qualitative layer for #03/#06, separate from the private save.
// No path knowledge, fortunes, illnesses or irreversible actions are inferred.
export function signs(state) {
  const v=status(state);
  return {
    magic:v.magic>LIMIT.magic?"changed":v.poison>=8?"tremor":v.poison>=.6?"taste":"none",
    pull:v.pull>=65?"insistent":v.pull>=25?"noticeable":"quiet",
    fatigue:v.fatigue>LIMIT.fatigue?"exhausted":v.fatigue>.75?"tired":"steady",
    injured:v.wound>0, wardActive:v.level>=6 && v.wardS>0 && state.wardPct>0 && state.fieldPct>0
  };
}

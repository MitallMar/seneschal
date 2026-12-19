// Stage 2. Deterministic state of ONE fictional character. No routing or money.
import * as V1 from "../depth.mjs";
export const D=V1.DAY, H=V1.HOUR, YEAR=360*D;
const Q=10000, U=D*Q, MAX=100*365*D;
const stimulus=[0,1,2,3,6,14,28,54,100,116,132,147,160,171,180,190];
export const types=["human","orc","issar"];
export const variants=["recover","lasting","permanent","disability","fatal"];
export function need(ok,why){if(!ok)throw new RangeError("depth.v2 / "+why);}
export function count(n,max=MAX,min=0){
  need(Number.isSafeInteger(n) && n>=min && n<=max,"integer "+n);return n;
}
export function fields(obj,keys){
  need(obj && Object.getPrototypeOf(obj)===Object.prototype &&
    Object.keys(obj).every(k=>keys.includes(k)),"object fields");
}
export function clamp(n,min,max){return Math.max(min,Math.min(max,n));}
export const round=(n,d=3)=>Number(n.toFixed(d));
const traits={age:24,folk:"human",native:true,fitness:50,resistance:50,talent:50,sensitivity:100};
function profile(p){
  fields(p,Object.keys(traits));
  count(p.age,95,16);count(p.fitness,100);count(p.resistance,100);
  count(p.talent,100);count(p.sensitivity,200);
  need(types.includes(p.folk) && typeof p.native==="boolean","folk or native");
  return p;
}
const stock={aidS:0,medicineS:0,elixirS:0,kits:0};
const blank={version:"depth.v2",id:"depth-gart",mode:"recover",progress:0,epoch:0,crest:0,
  waveAt:0,waveQ:0,afterQ:0,lastingS:0,mark:0,dead:false,splint:false};
export function migrate(snapshot,p={},options={}){
  const core=V1.restore(snapshot);
  fields(options,["id","mode"]);
  const carry=V1.status(core);
  // A v1 snapshot has no lifetime history. Retain the old fast signal
  // as a proxy and do not invent slow attachment or past events.
  return restore({...blank,...options,p:profile({...traits,...p}),core,epoch:core.time,
    crest:core.level?Math.round(carry.poison*1e6):0,
    memory:{since:core.time,input:0,quick:core.habit/(1000*D),deep:0},stock:{...stock}});
}
export function person(p={},init={},options={}){return migrate(V1.create(init),p,options);}
export function restore(packet){
  const a=typeof packet==="string"?JSON.parse(packet):packet;
  fields(a,[...Object.keys(blank),"core","p","memory","stock"]);
  need(a.version===blank.version && typeof a.id==="string" && /^[a-z0-9-]{1,60}$/.test(a.id),"id/version");
  const core=V1.restore(a.core), p=profile(a.p);
  need(variants.includes(a.mode) && typeof a.splint==="boolean" && typeof a.dead==="boolean","mode");
  count(a.progress,core.woundS?9999:0);count(a.epoch,core.time);count(a.crest,1e12);count(a.mark,2);
  count(a.waveAt);count(a.afterQ,100*U);count(a.waveQ,100*U);count(a.lastingS);
  need((!a.waveAt && !a.waveQ)||(a.waveAt>core.time && a.waveQ>0),"wave");
  need(!a.dead || a.mode==="fatal","terminal");
  need(!a.splint || core.woundS,"bandage");
  need(core.level || !a.crest,"surface peak");
  fields(a.stock,Object.keys(stock));
  for(const k of Object.keys(stock))count(a.stock[k],k==="kits"?100:MAX);
  const m=a.memory;
  fields(m,["since","input","quick","deep"]);
  count(m.since,core.time,a.epoch);
  for(const x of [m.quick,m.deep,m.input])need(Number.isFinite(x) && x>=0 && x<=4,"memory");
  return {...a,core,p:{...p},stock:{...a.stock},memory:{...m}};
}
function copy(a){return {...a,p:{...a.p},core:{...a.core,loose:[...a.core.loose]},stock:{...a.stock},memory:{...a.memory}};}
function live(a){need(!a.dead,"life ended");}
export function provision(a,items){
  live(a);need(!a.core.level,"surface only");
  fields(items,["wardS",...Object.keys(stock)]);
  const b=copy(a);
  for(const [k,n] of Object.entries(items)){
    if(k==="wardS") b.core.wardS=count(n);
    else b.stock[k]=count(n,k==="kits"?100:MAX);
  }
  return b;
}
export function injury(a,seconds){
  live(a);if(!count(seconds))return copy(a);
  return {...copy(a),core:V1.injure(a.core,seconds),splint:false};
}
export function transfer(donor,recipient,seconds){
  live(donor);live(recipient);
  const x=donor.core,y=recipient.core;
  need(donor.id!==recipient.id && x.time===y.time && x.level===y.level && x.level>0,"meeting");
  need(x.wardPct===y.wardPct && x.wardPct>0,"incompatible wards");
  count(seconds,x.wardS,1);
  const a=copy(donor), b=copy(recipient);
  a.core.wardS-=seconds;b.core.wardS=count(y.wardS+seconds);
  return [a,b];
}
function memoryAt(a,time){
  const {input,since,quick,deep}=a.memory, d=(time-since)/D;
  return {quick:input+(quick-input)*Math.exp(-d/21),deep:input+(deep-input)*Math.exp(-d/540)};
}
function sense(a,input){
  if(a.memory.input!==input){
    const time=a.core.time;
    a.memory={since:time,input,...memoryAt(a,time)};
  }
}
function ageAt(a,t){return a.p.age+Math.floor((t-a.epoch)/YEAR);}
function birthday(a){return a.epoch+(ageAt(a,a.core.time)-a.p.age+1)*YEAR;}
function capacity(a,t){
  const age=Math.max(0,ageAt(a,t)-40), fit=(a.p.fitness-50)/100;
  const frail=(a.lastingS>0?.06:0)+a.mark*.09;
  return {physical:clamp(1+.55*fit-.006*age-frail,.48,1.35),
    arcane:clamp(1-.002*age-frail,.60,1)};
}
function assessPoint(a,v){
  const cap=capacity(a,v.time);
  const magic=(v.magic+.32*a.afterQ/U)/(12.5*cap.arcane);
  const fatigue=v.fatigue/(3*cap.physical);
  const load=Math.max(magic,fatigue);
  const leg=v.wound>(a.splint?10:4);
  const mobility=a.dead?"dead":a.mark===2?"disabled":
    magic>=1.48 || fatigue>=1.7?"critical":
    leg || magic>=1.22 || fatigue>=1.32?"carry":
    v.wound>0 || load>=1.10 || a.afterQ>U?"assisted":load>=1?"slow":"walk";
  const coordination=clamp(1-.55*Math.max(0,magic-.55)-.25*Math.max(0,fatigue-.35)-.08*a.mark,0,1);
  const fit=mobility==="walk";
  const work=fit && load<.98?clamp(1-.55*Math.max(0,load-.6)-.2*a.afterQ/U,0,1):0;
  const fight=fit && load<.93?coordination:0;
  return {magic,fatigue,load,mobility,coordination,work,fight,
    reason:leg?"wound":a.mark===2?"disability":magic>=fatigue?"magic":"fatigue"};
}
export function inspect(a){
  const v=V1.status(a.core), z=assessPoint(a,v), m=memoryAt(a,v.time);
  const sensitivity=a.p.sensitivity/100*(a.p.folk==="issar"?(a.p.native?1.32:1.55):1);
  const homePull=100*(1-Math.exp(-sensitivity*(1.55*m.quick+3.7*m.deep+.08*v.wear)));
  const pull=homePull*(1-.96*Math.min(1,v.level/8));
  const poorSleep=clamp(1.7*v.poison+.7*pull+4*a.afterQ/U+7*a.mark,0,100);
  const possible=v.possible && !a.dead && a.mark<2 && !a.waveAt && a.afterQ<=U && z.fatigue<=.25;
  return {time:v.time,level:v.level,age:ageAt(a,v.time),poison:v.poison,tired:v.fatigue,
    wound:v.wound,adapt:v.tier,wear:v.wear,legacyPull:v.pull,pull,homePull,poorSleep,
    fast:m.quick,slow:m.deep,after:a.afterQ/U,pending:a.waveQ/U,lasting:a.lastingS/D,mark:a.mark,
    possible,clear:v.clear && !a.afterQ && !a.waveAt && !a.dead,dead:a.dead,
    wardS:v.wardS,manaS:a.core.manaS,...z};
}
function activate(a){
  if(a.waveAt && a.core.time>=a.waveAt){
    a.afterQ=Math.min(100*U,a.afterQ+a.waveQ);
    a.waveQ=0;a.waveAt=0;
  }
}
function cross(a,l){
  const c=a.core;
  const k=a.p.folk==="issar"?(a.p.native?.1:.8):1;
  for(let j=Math.max(l,c.level);j>Math.min(l,c.level);j--)
    c.fatigue+=Math.round(240*j*(1-c.skill/125)*k)*Q;
  c.level=l;
}
function land(a){
  // Record the last actual peak, never a forecast. A wave is not postponed
  // by a second visit to the gate. Long effects are explicit experiments.
  cross(a,0);sense(a,0);
  const high=a.crest/1e6;
  if(high>12.5){
    const delay=Math.round(U*Math.min(35,(high-12.5)*1.8));
    a.waveQ=Math.min(100*U,a.waveQ+delay);
    a.waveAt=a.waveAt||a.core.time+2*D;
    if(high>=14 && a.mode==="lasting")a.lastingS=Math.max(a.lastingS,360*D);
    if(high>=15 && a.mode==="permanent")a.mark=Math.max(a.mark,1);
    if(high>=16 && a.mode==="disability")a.mark=2;
  }
  a.crest=0;
}
function exposurePct(a,base){
  const p=a.p;
  const rate=(p.folk==="orc"?.73:1)*(1-(p.resistance-50)/250)*(1-(p.folk==="orc"?0:p.talent-50)/500);
  return Math.min(200,Math.max(base>0?1:0,Math.round(base*rate)));
}
function fails(z,role){
  if(role==="camp")return false;
  if(role==="patient")return z.mobility==="critical";
  if(role==="assisted")return !["walk","slow","assisted"].includes(z.mobility);
  if(role==="mine")return !z.work;
  if(role==="fight")return !z.fight;
  if(role==="porter")return z.mobility!=="walk" || z.load>=1;
  return z.mobility!=="walk" && z.mobility!=="slow";
}
function legCheck(l){
  fields(l,["level","seconds","activity","fieldPct","role"]);
  count(l.level,15,1);count(l.seconds);
  if(l.fieldPct!==undefined)count(l.fieldPct,200);
  need(["camp","work","march","rush"].includes(l.activity??"march"),"activity");
  need(!l.role || (l.role==="camp")===(l.activity==="camp"),"camp role");
  if(l.role==="mine")need(l.activity==="work","mining effort");
  if(l.activity==="work")need([undefined,"mine","fight"].includes(l.role),"work role");
  need([undefined,"walk","porter","mine","fight","patient","camp","assisted"].includes(l.role),"role");
}
function sample(a,l,span,role,preview){
  const b=copy(a), t=b.core.time;
  const base=l.fieldPct??a.core.fieldPct, power=exposurePct(a,base);
  const old=b.core.fieldPct;
  b.core.fieldPct=power;
  const guard=b.core.wardS && l.level>=6 && base && b.core.wardPct ? 1-b.core.wardPct/100:1;
  sense(b,stimulus[l.level]*base/10000*guard);
  cross(b,l.level);
  const path=V1.run(b.core,[{level:l.level,seconds:span,activity:l.activity??"march"}],{trace:true});
  b.core=path.state;b.core.fieldPct=old;
  let peak=0, unavailable=false,reason="magic";
  for(const v of path.points){
    const z=assessPoint(b,v);
    if(z.load>=peak){peak=z.load;reason=z.reason;}
    b.crest=Math.max(b.crest,Math.round(v.poison*1e6));
    if(fails(z,role))unavailable=true;
    if(a.mode==="fatal" && z.magic>=1.65)b.dead=true;
  }
  activate(b);
  const end=assessPoint(b,path.end);
  if(fails(end,role))unavailable=true;
  if(a.mode==="fatal" && end.magic>=1.65)b.dead=true;
  return {state:b,peak:Math.max(peak,end.load),failed:b.dead||(!preview&&unavailable),unavailable,reason:b.dead?"death":reason,
    spent:b.core.time-t,gross:path.gross,relief:path.relief};
}
// Execute one actual occupancy. If unsupported, stop on the first second
// that violates an ability. No time, healing or loot on the omitted tail.
function advance(a,l,role,preview){
  let s=a,n=l.seconds,peak=0,gross=0,relief=0,reason="magic",unavailable=false;
  // A role already impossible at the origin cannot cross a boundary or
  // consume the first second of the next leg. Switching to camp or a
  // supported role is an explicit new action.
  if(n){
    const z=assessPoint(a,V1.status(a.core));
    unavailable=fails(z,role);
    if(unavailable && !preview)return {state:a,stopped:true,reason:z.reason,
      remaining:n,peak:z.load,gross,relief,unavailable};
  }
  while(n){
    const c=s.core;
    let span=Math.min(n,birthday(s)-c.time);
    if(s.waveAt)span=Math.min(span,s.waveAt-c.time);
    if(l.level>=6 && c.wardS && c.wardPct)span=Math.min(span,c.wardS);
    let r=sample(s,l,span,role,preview);
    if(r.failed && span>1){
      let lo=1, hi=span;
      while(lo<hi){
        const m=Math.floor((lo+hi)/2);
        if(sample(s,l,m,role,preview).failed)hi=m;else lo=m+1;
      }
      r=sample(s,l,hi,role,preview);
    }
    s=r.state;n-=r.spent;
    if(r.peak>=peak || r.failed){peak=Math.max(peak,r.peak);reason=r.reason;}
    gross+=r.gross;relief+=r.relief;unavailable||=r.unavailable;
    if(r.failed)return {state:s,stopped:true,reason,remaining:n,peak,gross,relief,unavailable};
  }
  return {state:s,stopped:false,peak,reason,remaining:0,gross,relief,unavailable};
}
export function travel(a,legs,{arrive=false,preview=false,log=false}={}){
  live(a);
  need(Array.isArray(legs) && typeof arrive==="boolean" && typeof preview==="boolean","route");
  for(const l of legs)legCheck(l);
  let s=copy(a), stopped=false,index=0,peak=0,reason=null,gross=0,relief=0,remaining=[];
  const points=[];
  let firstUnavailable=null;
  for(const l of legs){
    const role=l.role??(l.activity==="camp"?"camp":l.activity==="work"?"mine":"walk");
    const r=advance(s,l,role,preview);s=r.state;
    if(r.unavailable && firstUnavailable===null)firstUnavailable={index,role,level:l.level};
    if(r.peak>=peak || r.stopped){peak=Math.max(r.peak,peak);reason=r.reason;}
    gross+=r.gross;relief+=r.relief;
    if(log)points.push(inspect(s));
    if(r.stopped){
      remaining=[...(r.remaining?[{...l,seconds:r.remaining}]:[]),...legs.slice(index+1)];
      stopped=true;break;
    }
    index++;
  }
  if(arrive && !stopped && s.core.level){
    need(s.core.level===1,"surface requires level 1");
    land(s);
    const v=inspect(s);
    if(v.load>peak){peak=v.load;reason=v.reason;}
    if(log)points.push(v);
  }
  return {state:s,stopped,index,remaining,peak,reason,gross,relief,points,firstUnavailable,
    elapsedS:s.core.time-a.core.time,wardUsedS:a.core.wardS-s.core.wardS};
}

// A helper and a patient spend the same two hours. One field kit, no instant cure.
export function firstAid(helper,patient,hours=2){
  need(helper.id!==patient.id && helper.core.time===patient.core.time &&
    helper.core.level===patient.core.level && helper.core.level>0,"colocation");
  need(helper.stock.kits && patient.core.woundS && !patient.splint && inspect(helper).work>0,"first aid");
  const seconds=count(hours,8,2)*H;
  const camp={level:helper.core.level,seconds,activity:"camp"};
  const a=travel(helper,[camp]).state,b=travel(patient,[camp]).state;
  need(!a.dead && !b.dead && a.core.time===b.core.time,"treatment interrupted");
  a.stock.kits--;b.splint=true;
  return [a,b];
}
export const standard=Object.freeze({bed:"room",food:"normal",family:false,work:"none",care:"none"});
function homeRules(options){
  fields(options,Object.keys(standard));
  const o={...standard,...options};
  need(["room","house","bunk"].includes(o.bed) && ["poor","normal","rich"].includes(o.food)
    && typeof o.family==="boolean" && ["none","light","heavy"].includes(o.work) &&
    ["none","temple","healer","medicine","elixir"].includes(o.care),"surface conditions");
  return o;
}
function drainCore(c,q){
  for(let j=15;j>0 && q>0;j--){
    const amount=Math.min(c.loose[j],q);c.loose[j]-=amount;q-=amount;
  }
  c.bound=Math.max(0,c.bound-q);
}
function channelRates(s,o){
  const bed={room:0,house:500,bunk:-1500}[o.bed], food={poor:-1800,normal:0,rich:650}[o.food];
  const family=o.family?450:0;
  const loss=Math.max(0,ageAt(s,s.core.time)-40)*50+350*s.mark;
  const work={none:0,light:1900,heavy:5400}[o.work];
  const normal=Math.max(1800,Q+bed+food+family-work-loss);
  const c=s.core, x=s.stock;
  const reserve=c.manaS>0;
  const spell=s.p.folk==="orc"?.25:1+(s.p.talent-50)/200;
  const care=o.care;
  const key=({healer:"aidS",temple:"aidS",medicine:"medicineS",elixir:"elixirS"})[care];
  const needsMana=care==="elixir" || care==="healer";
  const needDose=!!c.bound || c.loose.some(n=>n>0);
  const useful=(needDose && care!=="medicine") || (c.woundS && care!=="elixir");
  const active=useful && key && x[key]>0 && (!needsMana || reserve);
  const plus=!active?0:Math.round(({temple:1000,healer:3000*spell,medicine:0,elixir:1900*spell})[care]);
  const woundBonus=active?({temple:900,healer:Math.round(2300*spell),medicine:2200,elixir:0})[care]:0;
  return {poison:normal+plus,tired:Math.max(800,normal+bed-work/2),
    wound:Math.max(1000,normal+woundBonus),after:Math.max(1200,normal+family),
    key:active?key:null,mana:!!(active && needsMana),replenish:!needsMana};
}
// Healing rates are integer units per second. Fractional wound progress
// lives on the v2 wrapper and survives changes of service and saves.
export function home(a,seconds,options={}){
  live(a);count(seconds);need(!a.core.level,"not at home");
  const o=homeRules(options),s=copy(a), c=s.core;
  count(c.time+seconds);
  let left=seconds;
  while(left){
    const rates=channelRates(s,o);
    let span=Math.min(left,birthday(s)-c.time);
    if(s.waveAt)span=Math.min(span,s.waveAt-c.time);
    if(rates.key){
      const poison=c.bound+c.loose.reduce((n,x)=>n+x,0);
      const cost=Math.max(o.care==="medicine"?0:Math.ceil(poison/rates.poison),
        o.care==="elixir"?0:Math.ceil((c.woundS*Q-s.progress)/rates.wound));
      span=Math.min(span,s.stock[rates.key],cost);
    }
    if(rates.mana)span=Math.min(span,c.manaS);
    if(rates.key)s.stock[rates.key]-=span;
    drainCore(c,span*rates.poison);
    c.fatigue=Math.max(0,c.fatigue-span*rates.tired);
    const woundQ=Math.max(0,c.woundS*Q-s.progress-span*rates.wound);
    c.woundS=Math.ceil(woundQ/Q);s.progress=c.woundS*Q-woundQ;
    if(!c.woundS)s.splint=false;
    s.afterQ=Math.max(0,s.afterQ-span*rates.after);
    s.lastingS=Math.max(0,s.lastingS-span);
    c.habit=Math.max(0,c.habit-20*span);
    c.adapt=Math.max(0,c.adapt-span);
    c.wear=Math.max(0,c.wear-2000*span);
    c.manaS=clamp(c.manaS+span*(rates.mana?-1:rates.replenish?1:0),0,4*D);
    c.time+=span;left-=span;
    activate(s);
  }
  return s;
}
export function ready(a,options={},within=180){
  live(a);count(within,720);need(!a.core.level,"surface check");
  // A queued wave can make a previously quiet day worse. "clear" and
  // "possible" explicitly require the pending wave to have resolved.
  function find(key){
    if(inspect(a)[key])return 0;
    let hi=within*D,lo=1;
    if(!inspect(home(a,hi,options))[key])return null;
    while(lo<hi){
      const m=Math.floor((lo+hi)/2);
      if(inspect(home(a,m,options))[key])hi=m;else lo=m+1;
    }
    return hi;
  }
  return {possibleS:find("possible"),clearS:find("clear")};
}

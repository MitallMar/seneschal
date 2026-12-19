// Observations from Economy05. Transform only an in-memory copy, then check exact parity.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
import {base,plan,seeds,variants} from './design.mjs';
import {run} from './sim.mjs';
const source=readFileSync(new URL('./sim.mjs',import.meta.url),'utf8').replaceAll('\r\n','\n');
function once(src,a,b){
  assert.equal(src.split(a).length,2,a);
  return src.replace(a,()=>b);
}
async function instrument(changes=[]){
  let s=source;
  for(const [a,b] of [
    ['const monthly = [];','const monthly = [], audit=[];'],
    ['let serviceFactor = 0;', 'let signal=null, empty=0, streak=0, serviceFactor=0; const startCap=biz.map(b=>b.capacity);'],
    ['if (attractiveness > 0','signal=attractiveness; if (attractiveness > 0'],
    ['frozenCash += t.cash;', 'if(t.cash<0) empty++; else streak++; frozenCash += t.cash;'],
    ['let forgeCapLeft =', 'let lost=0, inputsUsed=0; let forgeCapLeft ='],
    ['// Tavern: town meals',`for(let j=0;j<4;j++)for(const inp of RECIPES[j].inputs) inputsUsed+=recipeActual[j]*inp.per;
    lost=inputsMonth-inputsUsed;
    // Tavern: town meals`],
    ['monthly.push({',`audit.push({signal,empty,streak,serviceFactor,net:historyNet.at(-1),food:historyRation.at(-1),
     limit:CONVOY_CAPACITY,convoy:exportsMonth, people:totalPeopleNow,local:localCashMonth,external:exportCashMonth,fees:feesMonth,expense:expenseMonth,
     mining:harvestedMonth,unused:lost,inputs:inputsUsed+lost,
     rawMiss:(desiredRawLotsShop-actualRawLotsShop)*SHOP_UNITS_PER_LOT,
     craftMiss:desiredFinishedUnitsShop-actualFinishedUnitsShop,alchMiss:(desiredAlchOrders-actualAlchOrders)*SHOP_UNITS_PER_ORDER,
     service:[shopI,alchI].map(i=>({cap:startCap[i],want:sWant[i],served:sServed[i],profit:sProfit[i],premium:biz[i].premium,need:biz[i].needStreak,sites:biz[i].sites,open:biz[i].openCount,close:biz[i].closeCount}))});
    monthly.push({`],
    ['return { metrics, monthly, snapshots, story };','return { metrics, monthly, snapshots, story, audit };'],
    ...changes
  ])s=once(s,a,b);
  return (await import('data:text/javascript;base64,'+Buffer.from(s).toString('base64'))).run;
}
const study=await instrument();
const baseline=new Map();
const sum=(a,f)=>a.reduce((n,x)=>n+f(x),0);
const avg=(a,f)=>sum(a,f)/a.length;
const round=n=>Number.isFinite(n)?+n.toFixed(3):null;
function stats(rows){
 const a=rows.flatMap(r=>r.audit),people=sum(a,m=>m.people);
 const perPerson=k=>round(sum(a,m=>m[k])/people);
 const signals=a.filter(m=>m.signal!==null);
 const teamCounts=rows.map(r=>r.monthly.at(-1).teams);
 const service=[0,1].map(i=>{
   const t=a.map(m=>m.service[i]);
   return {demand:round(avg(t,z=>z.want)),sold:round(avg(t,z=>z.served)),capacity:round(avg(t,z=>z.cap)),
     refused:round(100*(1-sum(t,z=>z.served)/sum(t,z=>z.want))),load:round(100*sum(t,z=>z.served)/sum(t,z=>z.cap)),
     months80:t.filter(z=>z.served>=.8*z.cap).length,streak:Math.max(...t.map(z=>z.need)),
     changes:['open','close'].map(k=>sum(rows,r=>r.audit.at(-1).service[i][k])),profit:round(avg(t,z=>z.profit)),prem:round(avg(rows,r=>r.audit.at(-1).service[i].premium))};
 });
 const missing=sum(a,m=>m.rawMiss+m.craftMiss);
 return {teams:avg(teamCounts,n=>n),range:[Math.min(...teamCounts),Math.max(...teamCounts)],
  joined:sum(rows,r=>sum(r.monthly,m=>m.entered)),left:sum(rows,r=>sum(r.monthly,m=>m.exited)),
  empty:sum(a,m=>m.empty),streak:sum(a,m=>m.streak),
  signal:[signals.filter(m=>m.signal>0).length,signals.length],
  money:['local','external','fees','expense'].map(perPerson),net:round(sum(a,m=>m.net*m.people)/people),food:round(sum(a,m=>m.food*m.people)/people),
  convoyFull:a.filter(m=>m.convoy>=m.limit-1e-8).length,convoy:round(avg(a,m=>m.convoy)),
  qty:round(avg(a,m=>m.mining)),unused:round(100*sum(a,m=>m.unused)/sum(a,m=>m.inputs)),
  missByKind:[m=>m.rawMiss,m=>m.alchMiss,m=>m.craftMiss-m.alchMiss].map(f=>round(100*sum(a,f)/missing)),service};
}
function experiment(tag,fn=study,modify=()=>{}){
 const rows=seeds.map(seed=>{
   const o={...base,...variants[tag],tag,seed},p=plan(o); modify(p,o);
   const {audit,...rest}=fn(o,p);
   if(tag==='main'){
     assert.deepEqual(rest,run(o,p));
     baseline.set(seed,{history:rest.monthly,sales:audit.map(m=>m.service.map(z=>z.served))});
   }
   if(['widerShop','widerAlchemy','thirdShop'].includes(tag)){
     assert.deepEqual(rest.monthly,baseline.get(seed).history);
     assert.deepEqual(audit.map(m=>m.service.map(z=>z.served)),baseline.get(seed).sales);
   }
   if(tag==='completeSets')assert.ok(audit.every(m=>Math.abs(m.unused)<1e-7));
   for(const k of ['cashError','stockError','businessError']) assert.ok(rest.metrics[k]<1e-4);
   assert.ok(audit.every(m=>Math.abs(m.service[0].want-m.service[0].served-m.rawMiss-m.craftMiss)<1e-7));
   return {...rest,audit};
 });
 const x=stats(rows);
 if(tag==='main'){
   console.log(tag,JSON.stringify(x));
   for(const [i,j] of [[0,12],[12,240],[228,240]]) console.log(i+1,j,JSON.stringify(stats(rows.map(r=>({audit:r.audit.slice(i,j),monthly:r.monthly.slice(i,j)})))));
 }
 console.log(tag,x.teams,x.range,x.joined,x.left,x.convoy,x.convoyFull,x.qty,x.service.map(z=>[z.refused,z.profit]),x.unused);
}
console.log('tag, mean teams, range, total joined, total left, mean export, full convoy months, mean mined, [refused %, monthly profit] shop/alchemy, unmatched input %');
for(const t of ['main','noExport','strong','fixed','fastEntry','rich','fullSub','noCraft'])experiment(t);
experiment('widerShop',study,p=>p.caps[3]*=2);
experiment('widerAlchemy',study,p=>p.caps[7]*=2);
experiment('thirdShop',study,p=>p.sites[3]++);
experiment('secondAlchemist',study,p=>p.sites[7]++);
experiment('doubleConvoy',await instrument([['const CONVOY_CAPACITY = 12;','const CONVOY_CAPACITY = 24;']]));
experiment('doubleRegen',study,(p,o)=>Object.assign(p,plan({...o,growth:2})));
experiment('noServicePenalty',await instrument([['competition * serviceFactor','competition * 1']]));
experiment('richConvoy',await instrument([['const CONVOY_CAPACITY = 12;','const CONVOY_CAPACITY = 24;']]),(p,o)=>o.yieldScale=1.4);
// Test interpretation: replacement limited once relative to original order.
// Each recipe uses distinct ingredient families. Reserve complete sets before paying.
experiment('completeSets',await instrument([
 ['const need = q * inp.per;\n        const avail = rawAvail(inp.good, inp.family, need, sub);',
  'const need = Math.min(recipePlanQty[ri],capLeft/rec.units)*inp.per;\n        const avail = rawAvail(inp.good, inp.family, need, sub);'],
 ['takeRaw(inp.good, inp.family, need, sub, need)','takeRaw(inp.good, inp.family, need, 1, need)']
]));
// Same eight candidate veins. Simple price chase versus a capped bonus for each absent recipe input.
// This checks a selection rule only, not the physical logistics in cargo.mjs.
experiment('postedPrice',await instrument([['const score = Math.min(v.stock, request);',
 'const score = Math.min(v.stock, request) * goodPrice(v.good);']]));
experiment('recipeHint',await instrument([['const score = Math.min(v.stock, request);',
 `const qCandidate=Math.min(v.stock,request);
 const missing=RECIPES.some(r=>r.inputs.some(i=>i.good===v.good))
   ? Math.max(0,1-lots.reduce((a,l)=>a+(l.good===v.good?l.qty:0),0)) : 0;
 const score=qCandidate+0.5*Math.min(qCandidate,missing);`]]));

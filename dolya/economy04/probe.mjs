import assert from 'node:assert/strict';
import {base,plan,cases,seeds} from './design.mjs';
import {run} from './sim.mjs';
import {test} from './test.mjs';
const tests=test(plan,base);
assert(Array.isArray(tests)&&new Set(tests).size>=18&&tests.every(t=>typeof t==='string'&&t.trim()&&t.length<350),'Expected 18 unique test names');
const fields='alive broke changed personalExit youngAlive regularAlive deepAlive teamMonths activeMonths profitable rawCash inputCash exportCash finalCash fees travel hard leisure gear remit cut rent care aidCash bribes interest principal borrowed start end harvested raw inputs exported wasted inventory surplus agedSold stockError cashError'.split(' ');
const flows='broke changed rawCash inputCash finalCash exportCash exported surplus travel hard fees'.split(' ');
const sum=a=>a.reduce((x,y)=>x+y,0),avg=a=>sum(a)/a.length;
const gross=r=>r.rawCash+r.inputCash+r.exportCash;
const net=r=>gross(r)-sum('fees travel hard leisure gear remit rent care aidCash bribes interest'.split(' ').map(k=>r[k]));
const fmt=x=>+x.toFixed(2);
const rows=[],history=[],stories=[],eps=.0001;
for(const o of cases()){
 const id=JSON.stringify(o),ok=(v,k)=>assert(v,k+' '+id),eq=(a,b,k)=>ok(Math.abs(a-b)<eps,k+' '+a+' vs '+b);
 const p=plan(o),result=run({...o},plan(o)),{metrics:r,monthly:m,story}=result;
 if(o.tag==='closed'||(o.tag==='grid'&&o.seed===1847&&o.teams===50&&o.budget===80000&&o.exportRate))
   assert.deepEqual(run({...o},p),result,'nonrepeatable '+id);
 for(const k of fields)ok(Number.isFinite(r[k])&&(k==='end'||r[k]>=-eps),'invalid '+k+' '+r[k]);
 ok(m.length===o.months,'monthly length');
 let alive=o.teams,tm=0;
 for(const [i,x] of m.entries()){
  tm+=alive;
  for(const k of ['alive','inventory',...flows])ok(Number.isFinite(x[k])&&x[k]>=-eps,'monthly '+i+' '+k);
  ok([x.alive,x.broke,x.changed].every(Number.isInteger),'counts');
  alive-=x.broke+x.changed;
  eq(x.alive,alive,'exit');
  eq(x.fees,gross(x)*o.fee,'monthly tax');
  ok(x.rawCash<=o.budget*(o.shop===1?.7:1)+eps&&x.finalCash<=o.budget*(o.shop ? .3 : 0)+eps&&x.inputCash<=x.finalCash+eps,'shop budget');
  if(!o.store)eq(x.inventory,0,'storage');
  if(!o.exportRate||i<o.lag)eq(x.exportCash+x.exported,0,'early export');
  ok(x.exported<=x.surplus+eps,'surplus');
  eq(x.exportCash,x.exported*2000*o.discount,'export price');
  if(i>=o.lag)ok(x.exported<=o.exportRate*m[i-o.lag].surplus+eps,'lagged export cap');
 }
 for(const k of flows)eq(sum(m.map(x=>x[k])),r[k],k);
 eq(alive,r.alive,'alive');eq(tm,r.teamMonths,'months');eq(m.at(-1).inventory,r.inventory,'inventory');
 if(!o.exit)eq(alive,o.teams,'fixed');
 if(!o.store)eq(r.agedSold+r.rent,0,'no store');
 if(!o.shop)eq(r.inputs+r.inputCash+r.finalCash,0,'no production');
 if(o.tag==='closed')eq(r.alive,0,'closed market');
 if(!o.bribe)eq(r.bribes,0,'bribes');
 if(!o.aid)eq(r.aidCash,0,'aid');
 if(!o.injury)eq(r.care,0,'medical');
 for(const k of ['gear','remit','leisure'])if(!o[k])eq(r[k],0,k);
 eq(r.start,sum(p.roster.map(t=>{const a=p.accounts[t];return a.deposit+a.expedition+o.reserve*sum(a.idle.map(x=>x.hard))})),'start');
 eq(r.borrowed,200*o.loan*o.teams,'loan');
 ok(r.principal<=r.borrowed+eps&&r.interest<=11*o.loan*o.teams+eps,'repayments');
 eq(r.youngAlive+r.regularAlive+r.deepAlive,r.alive,'composition');
 for(const t of ['young','regular','deep'])ok(r[t+'Alive']<=p.roster.filter(x=>x===t).length,'type cap');
 ok(r.personalExit<=o.teams-alive&&r.profitable<=alive&&r.activeMonths<=tm&&r.agedSold<=r.raw+r.inputs+r.exported+eps,'counts');
 eq(r.harvested,r.raw+r.inputs+r.exported+r.wasted+r.inventory,'mass');
 eq(r.end,r.start+r.borrowed-r.principal+net(r),'cash');eq(r.stockError+r.cashError,0,'errors');
 const row={...o,gearFactor:o.gear,leisureFactor:o.leisure,remitFactor:o.remit,...Object.fromEntries(fields.map(k=>[k,r[k]])),net:net(r),receipts:gross(r),late:sum(m.slice(-12).map(gross)),firstExit:m.findIndex(x=>x.alive<o.teams)+1};
 for(const n of [1,3,6,12,36,60,120])row['a'+n]=m[n-1].alive;
 rows.push(row);
 history.push(m.map(x=>Object.fromEntries(['alive','inventory',...flows].map(k=>[k,x[k]]))));
 if(o.seed===1847&&o.tag==='grid'&&o.teams===50&&o.budget===80000&&o.exportRate){
  ok(typeof story==='string'&&story.length>50&&story.length<=1600,'captain story');
  stories.push('split '+o.split+' '+story);
 }
}
assert.equal(rows.length,465);
for(const k of ['rawCash','inputCash','exportCash','agedSold','wasted','interest','aidCash','care','bribes'])assert(rows.some(r=>r[k]>0),'Inactive '+k);
const variants=Object.keys(base),option=(r,k)=>r[k+'Factor']??r[k],key=r=>variants.map(k=>option(r,k)).join('|');
const groups=new Map();
for(const r of rows){
 const id=key(r);
 if(!groups.has(id))groups.set(id,[]);
 groups.get(id).push(r);
}
const get=x=>groups.get(key({...base,...x}));
const mean=(rs,keys)=>keys.split(' ').map(k=>fmt(avg(rs.map(r=>r[k])))).join(' ');
const lines=['Teams split exportRate alive1 alive3 alive6 alive12 alive36 alive60 alive120 broke changed profitable'];
for(const teams of [25,50,100])for(const split of [0,1])for(const exportRate of [0,.6])
 lines.push([teams,split,exportRate,mean(get({teams,split,exportRate}),'a1 a3 a6 a12 a36 a60 a120 broke changed profitable')].join(' '));
const label=r=>variants.filter(k=>option(r,k)!==base[k]).map(k=>k+'='+option(r,k)).join(',')||'base';
const core='alive youngAlive regularAlive deepAlive profitable broke changed personalExit teamMonths activeMonths net cut receipts exportCash late';
lines.push('Mean totals per world. Deviations from base, then '+core+' (late=receipts last 12 months)');
for(const rs of groups.values()){
 assert.equal(rs.length,5);
 lines.push(label(rs[0])+' '+mean(rs,core));
}
const detail='rawCash inputCash finalCash fees travel hard leisure gear remit rent care aidCash bribes interest principal borrowed start end harvested exported surplus agedSold wasted';
lines.push('Flows 50 mixed teams 80000. '+detail);
for(const rs of groups.values())if(rs[0].teams===50&&rs[0].budget===80000&&rs[0].composition==='mixed')
 lines.push(label(rs[0])+' '+mean(rs,detail));
lines.push('Paired base minus variant. For alive then total net: mean min max winsOf5');
for(const rs of groups.values()){
 if(rs[0].teams!==50||rs[0].months!==120||rs[0].composition!=='mixed')continue;
 const numbers=['alive','net'].flatMap(k=>{
  const ds=seeds.map(s=>get({}).find(r=>r.seed===s)[k]-rs.find(r=>r.seed===s)[k]);
  return [avg(ds),Math.min(...ds),Math.max(...ds),ds.filter(x=>x>eps).length].map(fmt);
 });
 lines.push(label(rs[0])+' '+numbers.join(' '));
}
lines.push(...stories);
process.stdout.write(JSON.stringify({tests,rows,history,summary:lines.join('\n'),node:process.version}));

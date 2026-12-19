import {strict as assert} from 'node:assert';
import {layout,cases,kinds,base} from './design.mjs';
import {run} from './sim.mjs';
import {test} from './test.mjs';
const tests=test(layout,base);
assert(Array.isArray(tests)&&new Set(tests).size>=12&&tests.every(t=>typeof t==='string'&&t.trim()&&t.length<350),'Expected 12 unique test names');
const fields='trips short unsold failed deep switches familySwitches scouts requested extracted lost sold discarded orders localOrders localSold profit costs revenue stockError cashError minStock active viable topShare captainProfit captainTrips captainDeep captainScouts captainSwitches captainLate lateProfit'.split(' ');
const rows=[], controls=new Map(),eps=1e-5;
const sum=a=>a.reduce((x,y)=>x+y,0);
function check(o){
 const w=layout(o),id=JSON.stringify(o),ok=(v,k)=>assert(v,k+' '+id),eq=(a,b,k)=>ok(Math.abs(a-b)<eps,k+' '+a+' vs '+b);
 eq(sum(w.orders),24*o.demand,'order plan');eq(sum(w.sites.map(s=>s.growth)),24*o.growth,'growth plan');
 eq(sum(w.sites.map(s=>s.cap)),345.92,'capacity');
 const a=run({...o},w);
 for(const k of fields)ok(Number.isFinite(a[k])&&(k.match(/profit|Late/i)||a[k]>=-eps),'invalid '+k+' '+a[k]);
 const r=Object.fromEntries(fields.map(k=>[k,a[k]]));
 for(const k of 'trips short unsold failed deep switches familySwitches scouts active viable captainTrips captainScouts captainSwitches captainDeep'.split(' '))ok(Number.isInteger(r[k]),k+' not integer');
 for(const k of ['short','unsold','failed','deep','switches','captainTrips'])ok(r[k]<=r.trips,k);
 ok(r.trips<=o.teams*24*o.years&&r.active<=o.teams&&r.viable<=r.active&&r.topShare<=1&&r.familySwitches<=r.switches,'counts');
 ok(r.captainTrips<=24*o.years&&r.captainDeep<=Math.min(r.deep,r.captainTrips)&&r.captainSwitches<=r.captainTrips&&r.captainScouts<=r.scouts,'captain');
 if(['repeat','upper'].includes(o.policy))eq(r.captainDeep,0,'upper');
 if(o.policy==='repeat')eq(r.captainSwitches,0,'repeat');
 if(o.policy==='noScout')eq(r.captainScouts,0,'noScout');
 eq(r.profit,r.revenue-r.costs,'cash');eq(r.stockError,0,'stockError');eq(r.cashError,0,'cashError');
 eq(r.extracted,r.lost+r.sold+r.discarded,'goods');eq(r.orders-r.localOrders,24*o.demand*24*o.years,'city');
 if(!o.local)eq(r.localOrders,0,'local');
 ok(r.extracted<=r.requested+eps&&r.extracted<=345.92+24*o.growth*24*o.years+eps&&r.sold<=r.orders+eps&&r.localSold<=Math.min(r.sold,r.localOrders)+eps&&r.sold-r.localSold<=r.orders-r.localOrders+eps,'feasibility');
 ok((r.short>0)===(r.requested-r.extracted>eps)&&(r.unsold>0)===(r.discarded>eps),'short or unsold inconsistent');
 if(o.sub===1){
  if(controls.has(o.seed))for(const k of fields)eq(r[k],controls.get(o.seed)[k],'full substitution '+k);
  else controls.set(o.seed,r);
 }
 return {...o,...r};
}
for(const o of cases()){
 const r=check(o);
 if(o.series==='grid'&&o.seed===1847&&o.teams===50)assert.deepEqual(check(o),r);
 rows.push(r);
}
assert.equal(rows.length,775);
assert(rows.some(r=>r.short)&&rows.some(r=>r.unsold)&&rows.some(r=>r.deep)&&rows.some(r=>r.localSold)&&rows.some(r=>r.scouts),'inactive mechanisms');
const mean=x=>sum(x)/x.length,fmt=x=>+x.toFixed(2);
const lines=['Grid k teams trips shortPct unsoldPct unmetPct deepPct switchPct viablePct netPerTeamYear'];
const pct=(rs,k)=>mean(rs.map(r=>100*r[k]/(r.trips||1)));
const net=r=>r.profit/r.teams/r.years;
for(const k of kinds)for(const t of [10,25,50,100,200]){
 const rs=rows.filter(r=>r.series==='grid'&&r.k===k&&r.teams===t);
 lines.push([k,t,mean(rs.map(r=>r.trips)),pct(rs,'short'),pct(rs,'unsold'),mean(rs.map(r=>100*(1-r.sold/r.orders))),pct(rs,'deep'),pct(rs,'switches'),mean(rs.map(r=>100*r.viable/t)),mean(rs.map(net))].map(fmt).join(' '));
}
lines.push('Free minus restricted captain net per year paired. k teams policy mean min max winsOf5 lateAnnualMean');
for(const k of kinds)for(const t of [25,50,100])for(const pol of ['repeat','upper','family','noScout']){
 const pair=rows.filter(r=>r.k===k&&r.teams===t&&r.policy===pol).map(r=>[rows.find(x=>x.series==='grid'&&x.k===k&&x.teams===t&&x.seed===r.seed),r]);
 assert.equal(pair.length,5);
 const dif=pair.map(([a,b])=>(a.captainProfit-b.captainProfit)/10);
 lines.push([k,t,pol,...[mean(dif),Math.min(...dif),Math.max(...dif),dif.filter(x=>x>eps).length,mean(pair.map(([a,b])=>(a.captainLate-b.captainLate)/5))].map(fmt)].join(' '));
}
lines.push('50 teams mean net per team year by k 5 10 20 40 80');
const groups=new Map();
for(const r of rows.filter(r=>r.teams===50&&r.policy==='free')){
 const tag=[r.series,r.growth,r.demand,r.sub,r.copies,r.local,r.skill,r.years].join('/');
 if(!groups.has(tag))groups.set(tag,[]);
 groups.get(tag).push(r);
}
lines.push('series/growth/demand/sub/copies/local/skill/years');
for(const [tag,rs] of groups)lines.push(tag+' '+kinds.map(k=>fmt(mean(rs.filter(r=>r.k===k).map(net)))).join(' '));
lines.push('Adjacent paired net per team year. teams fromK toK mean min max winsOf5');
for(const t of [10,25,50,100,200])for(const k of kinds.slice(1)){
 const dif=rows.filter(r=>r.series==='grid'&&r.teams===t&&r.k===k).map(r=>net(r)-net(rows.find(x=>x.series==='grid'&&x.teams===t&&x.k===k/2&&x.seed===r.seed)));
 lines.push([t,k/2,k,mean(dif),Math.min(...dif),Math.max(...dif),dif.filter(x=>x>eps).length].map(fmt).join(' '));
}
process.stdout.write(JSON.stringify({tests,rows,summary:lines.join('\n'),node:process.version}));

import assert from 'node:assert/strict';
import {base,layout,cases,seeds} from './design.mjs';
import {run} from './sim.mjs';
import {test} from './test.mjs';
const tests=test(layout,base);
assert(Array.isArray(tests)&&new Set(tests).size>=16&&tests.every(t=>typeof t==='string'&&t.trim()&&t.length<350),'Expected 16 unique tests');
const fields='alive broke changed teamMonths trips switches harvested raw inputs goods exported wasted inventory agedSold surplus rawCash inputCash exportCash finalCash merchantNet travel upkeep rent balance stockError cashError profitable'.split(' ');
const flows='broke changed rawCash inputCash finalCash exportCash exported surplus travel upkeep rent'.split(' ');
const sum=a=>a.reduce((x,y)=>x+y,0),avg=a=>sum(a)/a.length;
const net=r=>r.rawCash+r.inputCash+r.exportCash-r.travel-r.upkeep-r.rent;
const fmt=x=>+x.toFixed(3);
const rows=[],history=[],stories=[],controls=new Map();
const eps=.0001;
for(const o of cases()){
 const id=JSON.stringify(o),ok=(v,k)=>assert(v,k+' '+id),eq=(a,b,k)=>ok(Math.abs(a-b)<eps,k+' '+a+' vs '+b);
 const result=run({...o},layout(o));
 const {metrics:r,monthly:m,story}=result;
 if(o.tag==='closed'||(o.tag==='grid'&&o.seed===1847&&o.teams===50&&o.shop&&o.store&&o.sub&&o.exportRate))
   assert.deepEqual(run({...o},layout(o)),result,'nonrepeatable '+id);
 for(const k of fields)ok(Number.isFinite(r[k])&&(k==='balance'||k==='merchantNet'||r[k]>=-eps),'invalid '+k+' '+r[k]);
 ok(m.length===o.months,'monthly length');
 let alive=o.teams,tm=0;
 const cap=o.shop===2?1.3:1;
 for(const [i,x] of m.entries()){
  tm+=alive;
  for(const k of ['alive','inventory',...flows])ok(Number.isFinite(x[k])&&x[k]>=-eps,'monthly '+i+' '+k);
  ok([x.alive,x.broke,x.changed].every(Number.isInteger),'counts');
  eq(x.upkeep,alive*o.living,'living');
  alive-=x.broke+x.changed;
  eq(x.alive,alive,'exit');
  ok(x.rawCash<=o.budget*(o.shop===1?.7:1)+eps&&x.finalCash<=o.budget*(o.shop ? .3 : 0)+eps&&x.inputCash<=x.finalCash+eps,'shop budget');
  ok(x.rawCash+x.finalCash<=o.budget*cap+eps,'city');
  if(!o.store)eq(x.inventory,0,'storage');
  if(!o.exportRate||i<o.lag)eq(x.exportCash+x.exported,0,'early export');
  ok(x.exported<=x.surplus+eps,'surplus');
  if(i>=o.lag)ok(x.exported<=o.exportRate*m[i-o.lag].surplus+eps,'lagged export cap');
 }
 for(const k of flows)eq(sum(m.map(x=>x[k])),r[k],k);
 eq(alive,r.alive,'alive');eq(tm,r.teamMonths,'months');eq(m.at(-1).inventory,r.inventory,'inventory');
 if(!o.exit)eq(alive,o.teams,'fixed');
 if(!o.store)eq(r.agedSold+r.rent,0,'no store');
 if(!o.shop)eq(r.inputs+r.goods+r.inputCash+r.finalCash,0,'no production');
 if(o.tag==='closed')eq(r.alive,0,'closed market');
 ok(r.profitable<=alive&&r.switches<=r.trips&&r.trips<=tm&&r.agedSold<=r.raw+r.inputs+r.exported+eps,'counts');
 eq(r.harvested,r.raw+r.inputs+r.exported+r.wasted+r.inventory,'mass');
 eq(r.balance,o.teams*(o.reserve*o.living+30)+net(r),'cash');eq(r.stockError+r.cashError,0,'errors');
 if(o.sub===1){
  const key=o.teams+'-'+o.seed;
  if(!controls.has(key))controls.set(key,r);
  else for(const k of fields)eq(r[k],controls.get(key)[k],'sub=1 '+k);
 }
 const row={...o,...Object.fromEntries(fields.map(k=>[k,r[k]])),net:net(r),late:sum(m.slice(-12).map(net))};
 for(const n of [1,3,6,12,36,60,120])row['a'+n]=m[n-1].alive;
 rows.push(row);
 history.push(m.map(x=>Object.fromEntries(['alive','inventory',...flows].map(k=>[k,x[k]]))));
 if(o.seed===1847&&o.tag==='grid'&&o.teams===50&&o.sub&&o.store&&o.shop){
  ok(typeof story==='string'&&story.length>50&&story.length<=1400,'captain story');
  stories.push('exportRate '+o.exportRate+' '+story);
 }
}
assert.equal(rows.length,550);
for(const k of ['rawCash','inputCash','exportCash','agedSold','wasted'])assert(rows.some(r=>r[k]>0),'Inactive '+k);
const variants=Object.keys(base),key=r=>variants.map(k=>r[k]).join('|');
const groups=new Map();
for(const r of rows){
 const id=key(r);
 if(!groups.has(id))groups.set(id,[]);
 groups.get(id).push(r);
}
const get=x=>groups.get(key({...base,...x}));
const mean=(rs,keys)=>keys.split(' ').map(k=>fmt(avg(rs.map(r=>r[k])))).join(' ');
const lines=['Teams exportRate alive1 alive3 alive6 alive12 alive36 alive60 alive120 broke changed profitable'];
for(const teams of [25,50,100])for(const exportRate of [0,.6])
 lines.push([teams,exportRate,mean(get({teams,exportRate}),'a1 a3 a6 a12 a36 a60 a120 broke changed profitable')].join(' '));
lines.push('Mean totals per world. Deviations from base, then alive broke changed profitable teamMonths net late12Net rawCash inputCash finalCash exportCash travel upkeep rent wasted agedSold exported surplus merchantNet trips switches harvested goods');
for(const rs of groups.values()){
 assert.equal(rs.length,5);
 const label=variants.filter(k=>rs[0][k]!==base[k]).map(k=>k+'='+rs[0][k]).join(',')||'base';
 lines.push(label+' '+mean(rs,'alive broke changed profitable teamMonths net late rawCash inputCash finalCash exportCash travel upkeep rent wasted agedSold exported surplus merchantNet trips switches harvested goods'));
}
lines.push('Paired base minus variant. For alive then total net: mean min max winsOf5');
for(const rs of groups.values()){
 if(rs[0].teams!==50||rs[0].months!==120||!rs[0].exit||!rs[0].adaptive)continue;
 const label=variants.filter(k=>rs[0][k]!==base[k]).map(k=>k+'='+rs[0][k]).join(',')||'base';
 const numbers=['alive','net'].flatMap(k=>{
  const ds=seeds.map(s=>get({}).find(r=>r.seed===s)[k]-rs.find(r=>r.seed===s)[k]);
  return [avg(ds),Math.min(...ds),Math.max(...ds),ds.filter(x=>x>eps).length].map(fmt);
 });
 lines.push(label+' '+numbers.join(' '));
}
lines.push(...stories);
process.stdout.write(JSON.stringify({tests,rows,history,summary:lines.join('\n'),node:process.version}));

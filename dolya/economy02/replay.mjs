import assert from 'node:assert/strict';
import {cases, layout} from './design.mjs';
import {run, matchExact, matchFamily} from './sim.mjs';

// Each observed catch is sold twice, without feeding replay prices back into decisions.
// Local transactions cancel across the fleet. Only city purchases add net revenue.
const sum = xs => xs.reduce((a,b) => a+b,0);
function replay(o,k,steps) {
  const {sites,orders} = layout({...o,k});
  const exact = orders.map(n => n*(1-o.sub));
  const shared = layout({...o,k:5}).orders.map(n => n*o.sub);
  return sum(steps.map(batch => {
    const lots = batch.map(({site,offered}) => ({...sites[site],qty:offered}));
    matchExact(lots,exact,false);
    matchFamily(lots,shared,false);
    return sum(lots.map(l => l.revCity || 0));
  }));
}
const rows=[];
for(const o of cases()){
  if(o.series!=='grid'||o.teams!==50||![5,80].includes(o.k)) continue;
  const steps=[];
  const r=run(o,layout(o),(_,lots)=>steps.push(lots));
  const local=sum(steps.flat().map(l=>l.revLocal));
  const y=o.teams*o.years;
  const expense=(r.costs-local)/y;
  const profit=k=>replay(o,k,steps)/y-expense;
  assert(Math.abs(profit(o.k)-r.profit/y)<1e-7);
  const together=sum(steps.map(ls=>{
    const counts=new Map();
    for(const l of ls) counts.set(l.site,(counts.get(l.site)||0)+1);
    return ls.filter(l=>counts.get(l.site)>1).length;
  }));
  rows.push({k:o.k,seed:o.seed,sell5:profit(5),sell80:profit(80),
    expense,extracted:r.extracted/y,offered:(r.extracted-r.lost)/y,
    citySold:(r.sold-r.localSold)/y,sharedPct:100*together/r.trips});
}
for(const k of [5,80]){
  const rs=rows.filter(r=>r.k===k);
  assert.equal(rs.length,5);
  console.log(k,Object.fromEntries(Object.keys(rs[0]).slice(2).map(key=>[key,sum(rs.map(r=>r[key]))/rs.length])));
}
for(const a of rows.filter(r=>r.k===5)){
  const b=rows.find(r=>r.seed===a.seed&&r.k===80);
  console.log(a.seed,'sales first',a.sell80-a.sell5,'then decisions',b.sell80-a.sell80,
    'decisions first',b.sell5-a.sell5,'then sales',b.sell80-b.sell5);
}

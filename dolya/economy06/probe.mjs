import assert from 'node:assert/strict';
import {cases,plan,services,variants,goods} from './design.mjs';
import {run} from './sim.mjs';
import {test} from './test.mjs';
const sum=(a,f)=>a.reduce((s,x)=>s+f(x),0);
const total=(a,k)=>sum(a,x=>x[k]);
const avg=(a,k)=>total(a,k)/a.length;
const fmt=x=>+x.toFixed(3);
const keys=s=>s.split(' ');
function read(x,names,signed=[]){
 const y={};
 for(const k of names){
  assert(Number.isFinite(x[k])&&(signed.includes(k)||x[k]>=-1e-6),'Invalid '+k+'='+x[k]);
  y[k]=x[k];
 }
 return y;
}
function eq(a,b,k){assert(Math.abs(a-b)<1e-4,k+' '+a+' != '+b)}
const flows=keys('teams seekers residents guests entered exited trips deep blocked kg litres local external cost fees convoys');
const fields=keys('count premium capacity want served missing busy quality profit');
const lk=keys('start entrant end tripCost food delivery porter charm merchantProfit cashError stockError businessError overweight earlySales partialKits capHits');
const ik=keys('delivered raw inputs exported waste stock localCash exportCash');
const times=[1,3,6,12,36,60,72,84,120,240];
const rows=[],history=[],snapshots=[],items=[],examples=[];
const tests=test();
assert(Array.isArray(tests)&&new Set(tests).size>=22&&tests.every(t=>typeof t==='string'&&t.trim()&&t.length<=180),'22 named tests');
function execute(o){
 const p=plan(o),before=JSON.stringify([o,p]);
 const r=run(o,p);
 assert.equal(JSON.stringify([o,p]),before,'mutated inputs');
 assert.equal(r.monthly.length,240);
 const l=read(r.ledger,lk,['end','merchantProfit']);
 for(const k of keys('cashError stockError businessError overweight earlySales partialKits'))eq(l[k],0,k);
 assert(l.food+l.delivery+l.porter+l.charm<=l.tripCost+1e-5,'trip costs');
 if(!o.cache)eq(l.delivery,0,'cache');if(!o.porters)eq(l.porter,0,'porter');if(!o.magic)eq(l.charm,0,'charm');
 let prev=10;
 const data=r.monthly.map((m,i)=>{
   const z=read(m,flows);
   for(const k of keys('teams seekers entered exited trips deep'))assert(Number.isInteger(z[k]),k);
   eq(z.teams,prev+z.entered-z.exited,'teams month '+(i+1));prev=z.teams;
   assert(z.teams<=160&&z.seekers>=z.teams*5&&z.seekers<=z.teams*10,'party sizes');
   assert(z.deep<=z.trips,'deep');if(!z.trips)eq(z.kg+z.litres,0,'no delivery');
   if(o.exportMode==='off'||o.shock&&i>=60&&i<72)eq(z.external,0,'road');
   if(!o.migration)eq(z.residents,42,'migration');
   if(!o.guests)eq(z.guests,0,'guests');
   assert.equal(m.services.length,9);
   z.services=m.services.map((v,j)=>{
     const w=read(v,fields,['profit']);
     assert(Number.isInteger(w.count)&&Number.isInteger(w.premium)&&w.premium<=w.count,'site counts');
     eq(w.served+w.missing+w.busy+w.quality,w.want,services[j]+' loss');
     if(!o.build)eq(w.count,p.sites[j],'fixed');
     if(!o.quality)eq(w.premium,0,'quality');
     return w;
   });
   return z;
 });
 const row={tag:o.tag,seed:o.seed,...l};
 for(const k of keys('entered exited trips deep blocked kg litres local external cost fees convoys'))row[k]=total(data,k);
 row.net=row.local+row.external-row.cost-row.fees;
 eq(row.fees,(row.local+row.external)*.30,'fees');
 eq(l.start+l.entrant+row.net,l.end,'team cash');
 assert(l.tripCost<=row.cost+1e-5,'expense');
 for(const t of times)row['t'+t]=data[t-1].teams;
 Object.assign(row,{residents:data.at(-1).residents,seekers:data.at(-1).seekers,sites:total(data.at(-1).services,'count')});
 const bins=times.map(t=>services.map((_,j)=>{
   const a=data.slice(Math.max(0,t-12),t).map(z=>z.services[j]);
   return Object.fromEntries(fields.map(k=>[k,['count','premium'].includes(k)?a.at(-1)[k]:total(a,k)]));
 }));
 assert.equal(r.items.length,20);
 const a=r.items.map((x,j)=>{
   const y=read(x,ik);
   eq(y.delivered,y.raw+y.inputs+y.exported+y.waste+y.stock,goods[j].id+' mass');
   for(const k of ik.slice(0,6))assert(Number.isInteger(y[k]),'whole '+k);
   if(!o.craft)eq(y.inputs,0,'craft');
   if(!o.store)eq(y.stock,0,'store');
   return y;
 });
 for(const [k,v] of [['g','kg'],['ml','litres']])eq(a.reduce((s,x,j)=>s+x.delivered*goods[j][k]/1000,0),row[v],v);
 eq(total(a,'localCash'),row.local,'local');eq(total(a,'exportCash'),row.external,'external');
 if(o.tag==='main'){
   assert(Array.isArray(r.examples)&&r.examples.length>0&&r.examples.every(x=>typeof x==='string'),'examples');
   examples.push(r.examples.slice(0,3).map(x=>x.slice(0,600)));
 }
 rows.push(row);items.push(a);snapshots.push(bins);history.push(data.map(({services,...x})=>x));
}
for(const o of cases()){
 try{execute(o)}catch(e){throw Error(o.tag+'/'+o.seed+': '+e.message+' '+e.stack.slice(0,950))}
}
const ids=tag=>rows.map((r,i)=>r.tag===tag?i:-1).filter(i=>i>=0);
const mean=(a,f)=>sum(a,f)/a.length;
const range=a=>Math.min(...a)+'-'+Math.max(...a);
const ratio=(x,y)=>y?fmt(100*x/y):'-';
const lines=['Month teams seekers residents guests trips deep kg local external sites inn tavern forge shop depot healer mage alchemy supply'];
const ix=ids('main');
for(let h=0;h<times.length;h++){
 const t=times[h],mc=ix.map(i=>history[i][t-1]);
 lines.push([t,...keys('teams seekers residents guests trips deep kg local external').map(k=>fmt(avg(mc,k))),
 fmt(mean(ix,i=>total(snapshots[i][h],'count'))),...services.map((_,j)=>fmt(mean(ix,i=>snapshots[i][h][j].count)))].join(' '));
}
lines.push('All variants. Means across 8 seeds. Money and flows total per world over 240 months. Paired difference final teams vs main.');
const stats=keys('t12 t36 t60 t120 t240 residents sites entered exited trips deep blocked kg litres local external fees cost net tripCost food delivery porter charm merchantProfit capHits');
lines.push('tag '+stats.join(' ')+' finalRange pairedMean pairedRange better equal worse');
for(const tag of Object.keys(variants)){
 const a=ids(tag).map(i=>rows[i]),b=a.map(x=>x.t240-rows.find(y=>y.seed===x.seed&&y.tag==='main').t240);
 lines.push([tag,...stats.map(k=>fmt(avg(a,k))),range(a.map(x=>x.t240)),fmt(mean(b,x=>x)),range(b),b.filter(x=>x>0).length,b.filter(x=>!x).length,b.filter(x=>x<0).length].join(' '));
}
lines.push('Services trailing up to 12mo. mean count range premium totalCapacity want served unmet% missing busy quality profit');
for(const tag of ['main','noOrders','noTrade','moreBuyers','fixedSites','lively','thirdShop','twoAlchemists','plain']){
 for(const t of tag==='main'?[1,12,36,60,120,240]:[240])for(let j=0;j<9;j++){
   const a=ids(tag).map(i=>snapshots[i][times.indexOf(t)][j]),v=k=>fmt(avg(a,k));
   lines.push([tag,t,services[j],v('count'),range(a.map(x=>x.count)),v('premium'),v('capacity'),v('want'),v('served'),
    ratio(total(a,'want')-total(a,'served'),total(a,'want')),v('missing'),v('busy'),v('quality'),v('profit')].join(' '));
 }
}
lines.push('Goods mean per world '+ik.join(' '));
for(const tag of ['main','noOrders','thirdRope','noCache','posted'])for(let j=0;j<20;j++){
 const a=ids(tag).map(i=>items[i][j]);
 lines.push([tag,goods[j].id,...ik.map(k=>fmt(avg(a,k)))].join(' '));
}
lines.push('Road shock: month teams external convoys, main then road');
for(const t of [60,61,66,72,73,75,78,84,96,120])lines.push([t,...['main','road'].flatMap(tag=>['teams','external','convoys'].map(k=>fmt(mean(ids(tag),i=>history[i][t-1][k]))))].join(' '));
lines.push('Examples',...examples.slice(0,3).flat());
process.stdout.write(JSON.stringify({tests,rows,history,snapshots,times,services,goodNames:goods.map(g=>g.id),items,examples,summary:lines.join('\n'),node:process.version}));

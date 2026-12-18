// Node 26, run from resource-lab with --permission --allow-fs-read=.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {test} from './snapshot/test.mjs';
import * as original from './snapshot/sim.mjs';
const read=p=>fs.readFileSync(p,'utf8').replace(/^\uFEFF/,'');
const map=JSON.parse(read(process.argv[2]));
const src=read('snapshot/sim.mjs').replaceAll('\r\n','\n');
const ref=original.run(map,'full',1847);
if(process.argv[3])assert.deepEqual(ref.rows,JSON.parse(read(process.argv[3])).result.rows);
const geom=original.getGeometry(map);
console.log(test(map).length,ref.histories,ref.trips,geom.routeMetres,geom.roadPool.length,geom.farPool.length);
const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
const strategies=original.MODEL.strategies;
function show(name,rows){
 const groups=Object.groupBy(rows,r=>[r.density,r.regen,r.rivals,r.relocation]);
 console.log(name,strategies.map(k=>{
 const a=rows.filter(r=>r.strategy===k);
 return [Math.round(mean(a.map(r=>r.rate))),+mean(a.map(r=>r.squadKg)).toFixed(2),+mean(a.map(r=>r.empty)).toFixed(3),
 Object.values(groups).filter(b=>b.reduce((x,y)=>x.rate>y.rate?x:y).strategy===k).length];
 }));
}
show('original',ref.rows);
const unique=r=>r.regen || r.relocation==='inplace';
show('unique',ref.rows.filter(unique));
const equal=[["if (strategy === 'road') return 0;",'return 120;']];
const stay=[['if (tripsToday > 0 &&','if (!plan.target) break; if (']];
const roads=[[' || dep.route !== ctx.fixedRoute','']];
const common=[['hashString(scenarioKey)','12345']];
async function variant(edits){
 let s=src;
 for(const [a,b] of edits){assert.equal(s.split(a).length,2,a);s=s.replace(a,b)}
 return import('data:text/javascript;base64,'+Buffer.from(s).toString('base64'));
}
for(const [name,edits] of Object.entries({equal,stay,roads,combined:[...equal,...stay,...roads,...common]})){
 const m=await variant(edits);
 const rows=m.run(map,'full',1847).rows;
 show(name,rows);show(name+' unique',rows.filter(unique));
}

// Paired comparison on 20,000 new starting layouts, one descent per pair.
const paired = [
 ...stay,...common,
 ["strategy === 'road' ? chooseRoadRoute","true ? chooseRoadRoute"],
 ['if (!dep.active) continue;', 'if (!dep.active || dep.route!==ctx.fixedRoute) continue;'],
 ['function estimateWork(dep) {','function estimateWork(dep) { if(!dep.visited) return 12;'],
 ['const denom = Math.max(1, travelSec + overhead','const denom = Math.max(1, travelSec + (dep.corridorRoad ? 0 : SIDE)'],
 ['const overhead = overheadFor(strategy);\n  if (!target)', 'const overhead = target && !target.corridorRoad ? SIDE : 0;\n  if (!target)'],
 ['applyRegen(ctx, day);', 'const before=totalStock(deps);applyRegen(ctx, day);added+=totalStock(deps)-before;'],
 ['const half =','let added=0; const half ='],
 ['const timeHours =','if(Math.abs(initialStockG+added-finalStockG-ctx.squadGrams-ctx.rivalGrams)>1e-5 || ctx.maxTripGrams>4800 || deps.some(d=>d.stockG<0 || d.stockG>d.maxStockG+1e-6))throw Error("ledger"); const timeHours =']
];
const modes=await Promise.all([0,720].map(t=>variant([...paired,['const BASE_SITES', 'const SIDE='+t+'; const BASE_SITES']])));
const agg=new Map();
for(let h=0;h<20000;h++){
 const base=original.makeBaseHistory(geom,9847,h);
 for(const regen of [0,0.05,0.2]) for(const rivals of [0,2]){
 const results=modes.flatMap((m,i)=>(i?['switch']:['road','switch']).map(strategy=>
 m.simulateHistory(geom,base,{strategy,density:1,regen,rivals,relocation:'inplace'},9847,h).metrics));
 results.forEach((v,i)=>{
 const k=[regen,rivals,i].join('/');
 const a=agg.get(k)??[0,0,0,0,0];
 const diff=(v.squadGrams-results[0].squadGrams)/1000;
 a[0]+=v.squadGrams;a[1]+=v.timeSec;a[2]+=diff;a[3]+=diff*diff;a[4]+=diff>0;
 agg.set(k,a);
 });
 }
}
for(const [k,[g,t,d,d2,w]] of agg){
 const n=20000;
 console.log(k,Math.round(3600*g/t),+(g/n/1000).toFixed(2),+(d/n).toFixed(2),+(1.96*Math.sqrt((d2-d*d/n)/(n-1)/n)).toFixed(2),w/n);
}

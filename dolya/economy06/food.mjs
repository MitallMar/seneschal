// Paired runs. Keep 06 and its single-change control separate from the new price assumptions.
import assert from 'node:assert/strict';
import {base,plan,seeds} from './design.mjs';
import {run} from './sim.mjs';
import {stepTown,createTown,dining} from './town.mjs';
const sum=(a,f)=>a.reduce((n,x)=>n+f(x),0);
const avg=(a,f)=>sum(a,f)/a.length;
const near=(x,y)=>assert.ok(Math.abs(x-y)<1e-5,[x,y].join(' != '));
const people=dining(42,21,6);
assert.equal(sum(Object.values(people),x=>x.people),48);
assert.equal(people.traders.meals,30);
assert.equal(people.travellers.meals,6);
const o={...base,quality:0,guests:1},p=plan(o);
function month(groups=[],guests=0,skins=0,surfacePortions=undefined){
 const goods=p.goods.map(x=>x.id==='skin'?skins:0);
 return stepTown(o,p,createTown(o,p),{groups,guests,goods,surfacePortions});
}
const ordinary=month();
const noHarvest={...o,local:0};
const onlyResidents=stepTown(noHarvest,p,createTown(noHarvest,p),{groups:[],guests:0,goods:p.goods.map(()=>0)});
assert.equal(onlyResidents.servicesByType.tavern.served,460);
const supplied={...o,surfacePortions:100};
assert.equal(stepTown(supplied,p,createTown(supplied,p),{guests:0}).servicesByType.tavern.served,100);
const meals=ordinary.servicesByType.tavern;
assert.equal(meals.want,460);
assert.equal(meals.served,460);
assert.deepEqual(month([],0,2000).servicesByType.tavern,meals);
assert.equal(month([],6).servicesByType.tavern.served,496);
assert.equal(month([{size:5,surfaceDays:0}]).servicesByType.tavern.want,460);
const g=[{size:5,surfaceDays:10}];
const fed=month(g),short=month(g,0,0,0),mixed=month(g,0,0,280);
assert.equal(fed.servicesByType.tavern.served,560);
assert.equal(short.servicesByType.tavern.served,0);
near(fed.teamCosts.tavern,150);near(fed.teamCosts.staples,0);
near(short.teamCosts.staples,100);near(short.teamCosts.tavern,0);
near(mixed.teamCosts.staples,50);near(mixed.teamCosts.tavern,75);
for(const foodMode of ['legacy06','supplyOnly','surface']){
 const worlds=seeds.map(seed=>{
   const opts={...base,seed,tag:'main',foodMode};
   const {monthly,ledger}=run(opts,plan(opts));
   for(const k of ['cashError','businessError','stockError','overweight','earlySales','partialKits'])near(ledger[k],0);
   return monthly;
 });
 const start=worlds.map(h=>h[0].services[1]);
 const x=Object.fromEntries(Object.keys(start[0]).map(k=>[k,avg(start,y=>y[k])]));
 console.log(foodMode,x);
 if(foodMode==='legacy06'){near(x.served,31);near(x.want,1936.5);near(x.profit,-1322.5);}
 else {near(x.served,1200);near(x.missing,0);}
 if(foodMode==='supplyOnly'){near(x.want,1936.5);near(x.profit,1600);}
 if(foodMode==='surface'){
   near(x.want,1857.25);near(x.profit,-800);
   for(const a of worlds)near(a[23].teams,0);
 }
 for(const t of [1,6,12,24,240]){
   const a=worlds.map(h=>h[t-1]);
   console.log(t,...['teams','residents'].map(k=>avg(a,z=>z[k])),avg(a,z=>z.services[1].count),avg(a,z=>z.services[1].served));
 }
}

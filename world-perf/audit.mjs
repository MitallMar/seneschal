// Run from the isolated job root with Node 26 --permission --allow-fs-read=.
import fs from 'node:fs';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
async function load(path,change=x=>x){
 const text=fs.readFileSync(path,'utf8');
 console.log(path,createHash('sha256').update(text).digest('hex'));
 return import('data:text/javascript;base64,'+Buffer.from(change(text)).toString('base64'));
}
const original=await load('result/sim.mjs'),updated=await load('exposure/sim.mjs');
const zero=await load('exposure/sim.mjs',s=>s.replace('return EXPOSURE_TUNING.topRate +','return 0; //'));
const local=await load('exposure/sim.mjs',s=>s.replace('return EXPOSURE_TUNING.topRate +','return 0; //')
 .replace('function wakeSurface(world, team, time) {','function wakeSurface(world, team, time) { return wakeTeam(world,team,time);'));
function run(m,n,seed=1847){
 const cfg={teams:n,seed,levels:25,members:10,sites:n*100,creatures:n*50};
 const a=m.create(cfg,'tick'),b=m.create(cfg,'event');
 m.advance(a,365);
 let max=0, below2=0, deep=0, surface=0, occupied=0;
 for(let i=1;i<=365;i++){
   m.advance(b,1);
   if(i<=180)continue;
   for(const t of b.teams){
     if(t.state==='surface'){surface++;continue}
     const l=b.sites[t.site<0?t.toSite:t.site].level+1;
     max=Math.max(l,max);below2+=l>2;deep+=l>=8;occupied++;
   }
 }
 const snap=m.snapshot(a);
 assert.deepEqual(m.snapshot(b),snap);
 const sum=(arr,k)=>arr.reduce((s,x)=>s+x[k],0);
 assert.equal(sum(snap.memberStates,'carry'),snap.cargo);
 assert.equal(sum(snap.siteStates,'stock'),snap.stock);
 assert.equal(snap.stock+snap.cargo+snap.delivered,snap.initial+snap.grown);
 if(m===zero||m===local)assert.equal(snap.exposureTotal,0);
 console.log({version:[original,updated,zero,local].indexOf(m),n,seed,moves:snap.moves,goods:snap.delivered,max,below2,deep,surface,occupied});
}
for(const n of [50,100])for(const m of [original,updated,zero,local])run(m,n);
for(const seed of [25,1729,2026])run(updated,50,seed);
const down=[1,1,1,2,2,2,2].map((x,i)=>({level:i+1,hours:24*x}));
const work=[...down,{level:8,hours:120}];
const trip=[...work,...Array.from({length:7},(_,i)=>({level:7-i,hours:48}))];
for(const r of [down,work,trip])console.log(updated.exposure(r,'none','base'));
